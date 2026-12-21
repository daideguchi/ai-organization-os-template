"""Public export of the current headquarters layout and portable audit subset.

Derived from the organization operating documents and audit rules, not a
copy of private operational ledgers or the enterprise PowerShell script.
"""
from __future__ import annotations

import argparse
from datetime import date
import fnmatch
import json
from pathlib import Path
import re
import sys

from .core import HarnessError, require, relative_path, read_json
from .hq import git, git_info, local_file

TEMPLATE = Path(__file__).resolve().parent.parent / "current_harness_template"
ORG = "00_社長室/会社組織台帳.json"
PROJECTS = "00_社長室/20_プロジェクト入口/プロジェクト台帳.json"
ROLES = "80_人事部/00_担当台帳.md"
DECISIONS = "00_社長室/30_意思決定/意思決定台帳.md"
PORTFOLIO = "50_事業部/事業一覧.yaml"
BUSINESS_LIST = "50_事業部/00_事業一覧.md"
DASHBOARD = "00_社長室/00_社長ダッシュボード.md"
LARGE_RECORDS = (DASHBOARD, "00_社長室/01_会社組織図.md",
                 "00_社長室/02_責任分担表.md", ROLES, BUSINESS_LIST)
RULES_DIR = "00_社長室/10_AI組織運用基盤/"
REQUIRED = (
    "AGENTS.md","README.md",".gitignore",ORG,PROJECTS,ROLES,DECISIONS,PORTFOLIO,
    BUSINESS_LIST,DASHBOARD,"00_社長室/構想・計画共有ノート.md",
    "00_社長室/01_会社組織図.md","00_社長室/02_責任分担表.md",
    RULES_DIR+"README.md",RULES_DIR+"00_全社運用ルール.md",
    RULES_DIR+"10_記録ルール.md",RULES_DIR+"20_AIエージェント運用ルール.md",
    RULES_DIR+"30_スキル台帳.md",RULES_DIR+"skills/operate-ai-headquarters/SKILL.md",
    "10_総務部/90_本部管理ツール/README.md",
)
ROLE_RE = re.compile(r"(?<![A-Za-z0-9_-])(?:AI|HUMAN)-[A-Z]+(?![A-Za-z0-9_-])")
DEC_RE = re.compile(r"DEC-\d{8}-\d{3}")
PROJECT_RE = re.compile(r"[A-Z0-9][A-Z0-9_-]{0,63}\Z")
TEXT_EXT = {".md",".json",".yaml",".yml"}
MAX_TEXT=4 * 1024 * 1024

def text(root,path):
    p=local_file(root,path)
    with p.open("rb") as f:
        raw=f.read(MAX_TEXT+1)
    require(len(raw)<=MAX_TEXT,"Audit input too large: "+path)
    return raw.decode("utf-8-sig")

def mapping(items,label):
    require(isinstance(items,list),label+" must be a list")
    result={}
    for item in items:
        require(isinstance(item,dict),label+" record invalid")
        key=item.get("id")
        require(isinstance(key,str) and PROJECT_RE.fullmatch(key),label+" ID invalid")
        require(key not in result,"Duplicate "+label+" ID: "+key)
        result[key]=item
    return result

def read_state(root):
    for f in REQUIRED:
        local_file(root,f)
    org=read_json(local_file(root,ORG))
    require(isinstance(org,dict) and type(org.get("schemaVersion")) is int and org["schemaVersion"]==1,"Invalid organization schema")
    require(org.get("projectEntry")==PROJECTS and org.get("decisionRegistry")==DECISIONS and org.get("businessPortfolio")==PORTFOLIO,"Canonical registry path mismatch")
    # Same role ID convention and Markdown table as the current headquarters.
    role_rows=re.findall(r"(?m)^\|\s*((?:AI|HUMAN)-[A-Z]+)\s*\|",text(root,ROLES))
    require(bool(role_rows) and len(set(role_rows))==len(role_rows),"Missing or duplicate role IDs")
    roles=set(role_rows)
    decisions=re.findall(r"(?m)^##\s+(DEC-\d{8}-\d{3})\b",text(root,DECISIONS))
    require(len(set(decisions))==len(decisions),"Duplicate decision ID")
    departments=mapping(org.get("departments"),"department")
    for d in departments.values():
        require(isinstance(d.get("name"),str) and isinstance(d.get("path"),str),"Department fields missing")
        local_file(root,relative_path(d["path"])+"/README.md")
    rules=org.get("writeRules")
    require(isinstance(rules,list) and rules,"Organization ledger has no writeRules")
    patterns=set()
    for r in rules:
        require(isinstance(r,dict) and set(("pattern","department","owner","writers","approval","note"))<=set(r),"Incomplete write rule")
        pat=r["pattern"]
        require(isinstance(pat,str) and pat and not pat.startswith("/") and "\\" not in pat and ":" not in pat and ".." not in pat.split("/") and "[" not in pat and "]" not in pat,"Invalid write rule pattern")
        require(pat.casefold() not in patterns,"Duplicate write rule pattern")
        patterns.add(pat.casefold())
        require(r["department"] in departments,"Write rule names unknown department")
        require(isinstance(r["writers"],list) and all(isinstance(w,str) and w in roles for w in r["writers"]) and r["owner"] in roles,"Write rule names unknown role")
        require(r["owner"] in r["writers"],"Write rule owner not in writers")
    reg=read_json(local_file(root,PROJECTS))
    require(isinstance(reg,dict) and type(reg.get("schemaVersion")) is int and reg["schemaVersion"]==1,"Invalid project registry")
    projects=mapping(reg.get("projects"),"project")
    aliases=set()
    for p in projects.values():
        require(p.get("department") in departments,"Project department missing")
        require(all(isinstance(p.get(k),str) and p[k].strip() for k in ("displayName","target","alias","role")),"Incomplete project reference")
        require(type(p.get("enabled")) is bool and type(p.get("expectGit")) is bool,"Project flags must be boolean")
        require(p["alias"] not in aliases,"Duplicate project alias")
        aliases.add(p["alias"])
    return org,roles,set(decisions),projects

def rule_for(org,path):
    relative_path(path)
    # PowerShell's -like is case-insensitive by default and uses first-match.
    return next((r for r in org["writeRules"] if fnmatch.fnmatchcase(path.casefold(),r["pattern"].casefold())),None)

def check_write(root,actor,paths):
    org,roles,_,_=read_state(root)
    require(actor in roles,"Unknown actor in 80_人事部/00_担当台帳.md")
    results=[]
    for path in paths:
        r=rule_for(org,path)
        results.append({"path":path,"allowed":bool(r and actor in r["writers"]),
                        "owner":r["owner"] if r else None,"approval":r["approval"] if r else None})
    return {"allowed":all(x["allowed"] for x in results),"paths":results,
            "boundary":"Write-rule record only; no authorization or identity authentication."}

def simple_portfolio(raw):
    """The fixed YAML subset used for the public example; reject unknown syntax."""
    result=[]
    current=None
    in_projects=False
    header=False
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line=="businesses:":
            require(not header,"Duplicate portfolio header")
            header=True;continue
        require(header,"Portfolio header missing")
        m=re.fullmatch(r"  - id: ([A-Z0-9_-]+)",line)
        if m:
            current={"id":m[1],"projects":[],"record":None}
            result.append(current); in_projects=False; continue
        require(current is not None,"Invalid portfolio format")
        if line=="    project_ids:":
            in_projects=True;continue
        m=re.fullmatch(r"      - ([A-Z0-9_-]+)",line)
        if m and in_projects:
            current["projects"].append(m[1]);continue
        m=re.fullmatch(r"    management_record: '([^']+)'",line)
        if m:
            current["record"]=relative_path(m[1]);in_projects=False;continue
        raise HarnessError("Unsupported public portfolio YAML; use documented format")
    require(header and result,"Missing portfolio entries")
    require(len({r["id"] for r in result})==len(result),"Duplicate business ID")
    for r in result:
        require(r["record"] and r["projects"],"Incomplete business record")
        require(len(set(r["projects"]))==len(r["projects"]),"Duplicate business project reference")
    return result

def tracked(root):
    if (root/".git").exists():
        info=git_info(root)
        paths=sorted(set(p for p in git(root,"ls-files","--cached","--others","--exclude-standard","-z").stdout.split("\0") if p))
        return paths,info
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() or p.is_symlink()),None

def relevant(path):
    return path in (ORG,PROJECTS,PORTFOLIO) or path.endswith("状況.yaml") or path==BUSINESS_LIST

def changed_paths(root):
    # Actual changes in the working tree and staging area, not remote history.
    result=set()
    for args in (("diff","--name-only","-z"),("diff","--cached","--name-only","-z"),
                 ("ls-files","--others","--exclude-standard","-z")):
        result.update(p for p in git(root,*args).stdout.split("\0") if p)
    return result

def audit(root,require_clean=False,base=None):
    org,roles,decisions,projects=read_state(root)
    paths,info=tracked(root)
    issues=[];warnings=[];used=set()
    for path in paths:
        r=rule_for(org,path)
        if r is None:
            issues.append("No write rule: "+path)
        else:
            used.add(r["pattern"])
        try:
            local_file(root,path)
        except (HarnessError,OSError) as exc:
            issues.append(str(exc));continue
        if Path(path).suffix.lower() in TEXT_EXT:
            raw=text(root,path)
            for role in sorted(set(ROLE_RE.findall(raw))-roles):
                issues.append("Unknown role "+role+" in "+path)
            for dec in sorted(set(DEC_RE.findall(raw))-decisions):
                issues.append("Unknown decision "+dec+" in "+path)
        if path.endswith("状況.yaml"):
            raw=text(root,path)
            if len(raw.splitlines())>500:
                warnings.append("Status file exceeds 500 lines: "+path)
            for match in re.finditer(r"(?m)^(product_id|project_alias_id):\s*(\S+)\s*$",raw):
                if match[2] not in projects:
                    issues.append("Unknown project "+match[2]+" in "+path)
    for r in org["writeRules"]:
        if r["pattern"] not in used:
            warnings.append("Unused write rule: "+r["pattern"])
    business_list=text(root,BUSINESS_LIST)
    for item in simple_portfolio(text(root,PORTFOLIO)):
        if item["id"] not in business_list:
            issues.append("Business ID absent from business list: "+item["id"])
        for p in item["projects"]:
            if p not in projects:
                issues.append("Business names unknown project: "+p)
        try:
            local_file(root,item["record"])
        except (HarnessError,OSError) as exc:
            issues.append(str(exc))
    for path in LARGE_RECORDS:
        rows=text(root,path).splitlines()[:10]
        m=next((re.fullmatch(r"(?:更新日|最終更新):\s*(\d{4}-\d{2}-\d{2})\s*",row) for row in rows if re.match(r"^(?:更新日|最終更新):",row)),None)
        try:
            require(m is not None,"No update date")
            age=(date.today()-date.fromisoformat(m[1])).days
            if age>30:warnings.append("Ledger update date over 30 days old: "+path)
            if age<0:warnings.append("Ledger update date in future: "+path)
        except (HarnessError,ValueError):
            warnings.append("Missing or invalid update date: "+path)
    if require_clean and (info is None or not info["clean"]):
        issues.append("Git worktree not confirmed clean")
    if info and info["local_upstream_divergence"] and info["local_upstream_divergence"]["behind"]:
        warnings.append("Local branch behind last fetched upstream")
    if info:
        pending=changed_paths(root)
        if any(relevant(p) for p in pending) and DASHBOARD not in pending:
            issues.append("Business/project registry changes require dashboard change in same change set")
        if base is not None:
            require(isinstance(base,str) and re.fullmatch(r"[0-9a-fA-F]{7,64}",base),"--base must be a commit SHA")
            # Compare an explicit reviewed base; no remote fetch.
            committed=set(x for x in git(root,"diff","--name-only","-z",base,"HEAD","--").stdout.split("\0") if x)
            if any(relevant(p) for p in committed) and DASHBOARD not in committed:
                issues.append("Reviewed commit range changes business/project without dashboard")
    elif base is not None:
        issues.append("Cannot check commit range without Git")
    return {"ok":not issues,"issues":sorted(set(issues)),"warnings":sorted(set(warnings)),
            "checked_paths":len(paths),"department_count":len(org["departments"]),
            "project_count":len(projects),"git":info,
            "boundary":"Public portable audit subset; no live remote readback, secret vault, production data, PC paths or enterprise-only checks."}

def init(destination):
    import shutil
    require(not destination.exists(),"Destination already exists")
    require(destination.parent.is_dir(),"Destination parent missing")
    shutil.copytree(TEMPLATE,destination)
    return {"initialized":str(destination),"profile":"current public export",
            "next":"Replace synthetic records in an authorized private project; read AGENTS.md."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=".")
    sub=p.add_subparsers(dest="command",required=True)
    i=sub.add_parser("init");i.add_argument("destination")
    a=sub.add_parser("audit");a.add_argument("--require-clean",action="store_true");a.add_argument("--base")
    r=sub.add_parser("route");r.add_argument("project")
    w=sub.add_parser("check-write");w.add_argument("--actor",required=True);w.add_argument("--path",action="append",required=True)
    sub.add_parser("git-status")
    args=p.parse_args(argv)
    try:
        if args.command=="init":result=init(Path(args.destination).absolute())
        else:
            root=Path(args.root).resolve(strict=True)
            if args.command=="audit":result=audit(root,args.require_clean,args.base)
            elif args.command=="route":
                _,_,_,projects=read_state(root)
                require(args.project in projects and projects[args.project]["enabled"],"Unknown or inactive project")
                result={"role":"プロジェクトAI","project":projects[args.project],"boundary":"Confirm actual repository, access and project AGENTS.md before starting."}
            elif args.command=="check-write":result=check_write(root,args.actor,args.path)
            else:result=git_info(root)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if result.get("ok") is False or result.get("allowed") is False else 0
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        print("Current harness rejected: "+str(exc),file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
