"""A local, replayable task ledger. No subprocesses, network or agent execution."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

MAX_LEDGER = 32 * 1024 * 1024
MAX_ARTIFACT = 32 * 1024 * 1024
MAX_EVENTS = 10000
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
HEX_RE = re.compile(r"[0-9a-f]{64}\Z")
GENESIS = "0" * 64
ACTIVE = {"in_progress", "blocked", "review"}
ROLES = {"coordinator", "worker", "reviewer", "human_owner"}
DEFAULT_POLICY = {
    "schema_version": 1,
    "actors": {
        "coordinator": "coordinator",
        "builder": "worker",
        "builder2": "worker",
        "reviewer": "reviewer",
        "owner": "human_owner",
    },
}

class HarnessError(ValueError):
    """Invalid ledger, policy, request, or artifact."""

def require(condition, message):
    if not condition:
        raise HarnessError(message)

def fields(value, names):
    require(isinstance(value, dict) and set(value) == set(names),
            "Unexpected or missing object fields")
    return value

def ident(value):
    require(isinstance(value, str) and ID_RE.fullmatch(value), "Invalid identifier")
    return value

def note(value):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 4000
            and len(value) <= 4000, "Expected nonempty text up to 4000 characters")
    return value

def digest(value):
    require(isinstance(value, str) and HEX_RE.fullmatch(value), "Invalid SHA-256")
    return value

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def hashed(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def unique_object(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "Duplicate JSON key")
        result[k] = v
    return result

def no_constant(value):
    raise HarnessError("Nonfinite JSON number")

def read_json(path):
    require(path.is_file() and not path.is_symlink(), "Missing or unsafe ledger/policy file")
    with path.open("rb") as f:
        raw = f.read(MAX_LEDGER + 1)
    require(len(raw) <= MAX_LEDGER, "JSON file too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=no_constant)

def relative_path(value):
    require(isinstance(value, str) and 0 < len(value) <= 512 and
            "\\" not in value and ":" not in value and
            not any(ord(c) < 32 or c in '<>|?*"' for c in value),
            "Expected a portable project-relative path")
    parts = value.split("/")
    require(all(p not in {"", ".", ".."} and not p.endswith((" ", ".")) for p in parts),
            "Unsafe path component")
    require(not any(p.casefold() in {".git", ".ai-org"} or
                    p.casefold().startswith(".env") or
                    p.casefold().split(".")[0] in {"con", "prn", "aux", "nul", *("com"+str(i) for i in range(1,10)), *("lpt"+str(i) for i in range(1,10))}
                    for p in parts), "Reserved or sensitive path")
    return value

def same_or_child(path, scope):
    # Portable conservative comparison (case-insensitive to prevent Windows collisions).
    p = path.casefold()
    s = scope.casefold()
    return p == s or p.startswith(s + "/")

def overlaps(left, right):
    return same_or_child(left, right) or same_or_child(right, left)

def within(path, scope):
    # Scope enforcement uses exact spelling on all platforms; collision detection is
    # deliberately more conservative for case-insensitive filesystems.
    return path == scope or path.startswith(scope + "/")

def list_of(values, validator, label, max_count=100):
    require(isinstance(values, list) and len(values) <= max_count, f"Invalid {label} list")
    out = [validator(x) for x in values]
    require(len(out) == len(set(out)), f"Duplicate {label}")
    return out

def policy_check(policy):
    fields(policy, {"schema_version", "actors"})
    require(type(policy["schema_version"]) is int and policy["schema_version"] == 1, "Unsupported policy schema")
    actors = policy["actors"]
    require(isinstance(actors, dict) and 1 <= len(actors) <= 100, "Invalid actor registry")
    for actor, role in actors.items():
        ident(actor)
        require(isinstance(role, str) and role in ROLES, "Invalid role")
    require(set(actors.values()) == ROLES, "Each of the four roles is required")
    return actors

def artifact_sha(root, rel):
    rel = relative_path(rel)
    path = root
    for part in PurePosixPath(rel).parts:
        path = path / part
        require(not path.is_symlink(), "Symbolic-link evidence is not allowed")
    require(path.is_file() and path.resolve().is_relative_to(root), "Evidence must be a project file")
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as f:
        while block := f.read(1024 * 1024):
            total += len(block)
            require(total <= MAX_ARTIFACT, "Evidence exceeds 32 MiB")
            h.update(block)
    return h.hexdigest()

def evidence_records(values, scopes):
    require(isinstance(values, list) and 1 <= len(values) <= 100, "At least one evidence file is required")
    paths = []
    for item in values:
        fields(item, {"path", "sha256"})
        path = relative_path(item["path"])
        digest(item["sha256"])
        require(any(within(path, s) for s in scopes), "Evidence is outside task scope")
        paths.append(path.casefold())
    require(len(paths) == len(set(paths)), "Duplicate evidence path")
    return values

def apply_event(tasks, actors, event):
    action, actor, task_id, data = (event[k] for k in ("action","actor","task","data"))
    ident(actor); ident(task_id)
    require(actor in actors, "Unknown actor")
    role = actors[actor]
    if action == "create":
        fields(data, {"title", "owner", "scopes", "risk", "depends_on"})
        require(role == "coordinator", "Only coordinators create tasks")
        require(task_id not in tasks, "Task already exists")
        note(data["title"]); ident(data["owner"])
        require(actors.get(data["owner"]) == "worker", "Task owner must be a worker")
        scopes = list_of(data["scopes"], relative_path, "scope")
        require(scopes and len({s.casefold() for s in scopes}) == len(scopes), "Nonempty unique scope required")
        require(not any(overlaps(a,b) for i,a in enumerate(scopes) for b in scopes[i+1:]), "Redundant overlapping task scopes")
        risk = data["risk"]
        require(isinstance(risk, str) and risk in {"local", "external"}, "Invalid risk")
        deps = list_of(data["depends_on"], ident, "dependency")
        require(all(d in tasks for d in deps), "Dependencies must be existing tasks")
        tasks[task_id] = {"id":task_id, **data, "status":"ready" if risk=="local" else "approval_required",
                          "approval":None, "evidence":[], "verification":None, "review":None}
        return
    require(task_id in tasks, "Unknown task")
    t = tasks[task_id]
    state = t["status"]
    if action == "approve":
        fields(data, {"note"})
        require(role == "human_owner" and state == "approval_required", "Human-owner approval required")
        t.update(approval={"actor":actor,"note":note(data["note"])}, status="ready")
    elif action == "claim":
        fields(data, set())
        require(role=="worker" and actor==t["owner"] and state=="ready", "Only assigned worker can claim a ready task")
        require(t["risk"]=="local" or t["approval"] is not None, "Missing approval")
        require(all(tasks[d]["status"]=="done" for d in t["depends_on"]), "Dependencies are incomplete")
        for other in tasks.values():
            if other["id"]!=task_id and other["status"] in ACTIVE:
                require(not any(overlaps(a,b) for a in t["scopes"] for b in other["scopes"]),
                        f"Scope overlaps active task {other['id']}")
        t["status"]="in_progress"
    elif action == "block":
        fields(data, {"note"})
        require(role=="worker" and actor==t["owner"] and state=="in_progress", "Only active worker can block")
        note(data["note"]); t["status"]="blocked"
    elif action == "resume":
        fields(data, {"note"})
        require(role=="worker" and actor==t["owner"] and state=="blocked", "Only blocked worker can resume")
        note(data["note"]); t["status"]="in_progress"
    elif action == "handoff":
        fields(data, {"to", "note"})
        require(role=="worker" and t["owner"]==actor and state in {"in_progress","blocked"}, "Only active worker can hand off")
        ident(data["to"]); note(data["note"])
        require(data["to"] != actor and actors.get(data["to"])=="worker", "Handoff must target another worker")
        t.update(owner=data["to"], status="ready" if t["risk"]=="local" else "approval_required",
                 approval=None, evidence=[], verification=None, review=None)
    elif action == "submit":
        fields(data, {"evidence", "verification"})
        require(role=="worker" and actor==t["owner"] and state=="in_progress", "Only active worker can submit")
        evidence_records(data["evidence"], t["scopes"]); note(data["verification"])
        t.update(status="review", evidence=data["evidence"], verification=data["verification"], review=None)
    elif action == "review":
        fields(data, {"decision","note"})
        require(role=="reviewer" and actor!=t["owner"] and state=="review", "Independent reviewer required")
        require(data["decision"] in ("accept","reject"), "Invalid review decision")
        t["review"]={"actor":actor,"decision":data["decision"],"note":note(data["note"])}
        t["status"]="done" if data["decision"]=="accept" else "in_progress"
        if data["decision"]=="reject":
            t.update(evidence=[], verification=None)
    else:
        raise HarnessError("Unknown event action")

def replay(ledger, policy):
    actors = policy_check(policy)
    fields(ledger, {"schema_version","policy_sha256","events"})
    require(type(ledger["schema_version"]) is int and ledger["schema_version"]==1, "Unsupported ledger schema")
    require(ledger["policy_sha256"]==hashed(policy), "Policy has changed since initialization")
    events = ledger["events"]
    require(isinstance(events,list) and len(events)<=MAX_EVENTS, "Invalid event list")
    tasks={}
    prev=GENESIS
    for n,event in enumerate(events,1):
        fields(event, {"seq","prev","action","actor","task","data","sha256"})
        require(type(event["seq"]) is int and event["seq"]==n and event["prev"]==prev, "Broken event sequence")
        digest(event["sha256"])
        body={k:v for k,v in event.items() if k!="sha256"}
        require(hashed(body)==event["sha256"], "Event hash mismatch")
        require(isinstance(event["action"],str), "Invalid action")
        apply_event(tasks,actors,event)
        prev=event["sha256"]
    return tasks

class Workspace:
    def __init__(self, root):
        self.root=Path(root).resolve(strict=True)
        require(self.root.is_dir(),"Project root must be a directory")
        self.directory=self.root/".ai-org"
        self.policy_path=self.directory/"policy.json"
        self.ledger_path=self.directory/"ledger.json"
        self.lock_path=self.directory/".write-lock"

    def initialize(self, policy=None):
        policy = DEFAULT_POLICY if policy is None else policy
        policy_check(policy)
        self.directory.mkdir()  # fail rather than overwrite an existing directory
        try:
            self._write(self.policy_path,policy)
            self._write(self.ledger_path,{"schema_version":1,"policy_sha256":hashed(policy),"events":[]})
        except BaseException:
            # Leave incomplete initialization visible; no auto-deletion.
            raise

    def _check_dir(self):
        require(self.directory.is_dir() and not self.directory.is_symlink(),
                "Workspace is missing or unsafe; initialize first")

    @contextmanager
    def _lock(self):
        self._check_dir()
        try:
            self.lock_path.mkdir()
        except FileExistsError as exc:
            raise HarnessError("Workspace write lock exists; inspect the active writer before recovery") from exc
        try:
            yield
        finally:
            self.lock_path.rmdir()

    def _write(self,path,value):
        payload=json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
        raw=payload.encode("utf-8")
        require(len(raw)<=MAX_LEDGER, "Ledger capacity exceeded")
        fd,tmp=tempfile.mkstemp(prefix=".tmp-",dir=self.directory)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw); f.flush(); os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def read(self):
        self._check_dir()
        policy=read_json(self.policy_path)
        ledger=read_json(self.ledger_path)
        tasks=replay(ledger,policy)
        return policy,ledger,tasks

    def _verify(self,records):
        for item in records:
            require(artifact_sha(self.root,item["path"])==item["sha256"],
                    f"Evidence changed: {item['path']}")

    def append(self,action,actor,task,data):
        with self._lock():
            policy,ledger,tasks=self.read()
            # Submission captures bytes, not a supplied digest.
            if action=="submit":
                fields(data, {"paths","verification"})
                paths=list_of(data["paths"],relative_path,"evidence path")
                require(task in tasks,"Unknown task")
                require(policy["actors"].get(actor)=="worker" and tasks[task]["owner"]==actor
                        and tasks[task]["status"]=="in_progress", "Only active worker can submit")
                note(data["verification"])
                require(all(any(within(p,s) for s in tasks[task]["scopes"]) for p in paths),
                        "Evidence is outside task scope")
                data={"evidence":[{"path":p,"sha256":artifact_sha(self.root,p)} for p in paths],
                      "verification":data["verification"]}
            if action=="review" and data.get("decision")=="accept":
                require(task in tasks,"Unknown task")
                require(policy["actors"].get(actor)=="reviewer" and tasks[task]["status"]=="review",
                        "Independent reviewer required")
                self._verify(tasks[task]["evidence"])
            events=ledger["events"]
            require(len(events)<MAX_EVENTS,"Event capacity exceeded")
            body={"seq":len(events)+1,"prev":events[-1]["sha256"] if events else GENESIS,
                  "action":action,"actor":actor,"task":task,"data":data}
            event={**body,"sha256":hashed(body)}
            apply_event(tasks,policy["actors"],event)
            events.append(event)
            self._write(self.ledger_path,ledger)
            return tasks[task]

    def status(self):
        _,ledger,tasks=self.read()
        counts={}
        for t in tasks.values():
            counts[t["status"]]=counts.get(t["status"],0)+1
        return {"events":len(ledger["events"]),"task_counts":counts,"tasks":list(tasks.values())}

    def show(self,task):
        _,ledger,tasks=self.read()
        require(task in tasks,"Unknown task")
        return {"task":tasks[task],"history":[e for e in ledger["events"] if e["task"]==task]}

    def check_scope(self,task,actor,paths):
        policy,_,tasks=self.read()
        require(task in tasks,"Unknown task")
        t=tasks[task]
        require(policy["actors"].get(actor)=="worker" and t["owner"]==actor
                and t["status"]=="in_progress","Only active worker can check write scope")
        paths=list_of(paths,relative_path,"candidate path")
        require(paths,"At least one path is required")
        outside=[p for p in paths if not any(within(p,s) for s in t["scopes"])]
        return {"task":task,"actor":actor,"allowed":not outside,
                "checked":paths,"outside_scope":outside}

    def audit(self):
        _,ledger,tasks=self.read()
        drift=[]
        for t in tasks.values():
            if t["status"] in {"review","done"}:
                for item in t["evidence"]:
                    try:
                        self._verify([item])
                    except (OSError,HarnessError) as exc:
                        drift.append({"task":t["id"],"path":item["path"],"reason":str(exc)})
        return {"chain_valid":True,"events":len(ledger["events"]),"tasks":len(tasks),
                "evidence_drift":drift,"ok":not drift}
