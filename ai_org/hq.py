"""Portable headquarters entry, registry/routing, ownership and audit checks.

The actual private organization is not copied. This is a reusable public
profile of its operating pattern with synthetic data.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
from pathlib import Path
import shutil
import subprocess
import sys

from .core import HarnessError, require, fields, ident, relative_path, read_json

TEMPLATE = Path(__file__).resolve().parent.parent / "headquarters_template"
REGISTRY = "headquarters/organization.json"
REQUIRED = (
    "AGENTS.md", ".gitignore", REGISTRY, "headquarters/README.md",
    "headquarters/operating-rules.md", "headquarters/projects.json",
    "headquarters/skills.json", "headquarters/plans.md",
    "headquarters/decisions.md", "headquarters/handoffs.md",
    "headquarters/dashboard.md",
)
ROLES={"human_owner","headquarters","department","product"}

def local_file(root, rel):
    relative_path(rel)
    p=root
    for segment in rel.split("/"):
        p=p/segment
        require(not p.is_symlink(),"Symlink is outside the portable HQ profile")
    require(p.is_file() and p.resolve().is_relative_to(root),"Required file missing or outside root: "+rel)
    return p

def unique_records(items,label):
    require(isinstance(items,list),label+" must be a list")
    result={}
    for item in items:
        require(isinstance(item,dict),label+" contains invalid record")
        key=ident(item.get("id"))
        require(key not in result,"Duplicate "+label+" ID")
        result[key]=item
    return result

def load_registry(root):
    org=read_json(local_file(root,REGISTRY))
    fields(org,{"schemaVersion","actors","departments","projectRegistry","skillRegistry","writeRules"})
    require(type(org["schemaVersion"]) is int and org["schemaVersion"]==1,"Invalid organization schema")
    actors=org["actors"]
    require(isinstance(actors,dict) and actors,"Missing actors")
    for actor,role in actors.items():
        ident(actor); require(isinstance(role,str) and role in ROLES,"Unknown actor role")
    require(set(actors.values())==ROLES,"All four actor categories must be represented")
    deps=unique_records(org["departments"],"department")
    for dep in deps.values():
        fields(dep,{"id","path"}); relative_path(dep["path"])
        local_file(root,dep["path"]+"/README.md")
    rules=org["writeRules"]
    require(isinstance(rules,list) and rules,"Missing write rules")
    for rule in rules:
        fields(rule,{"pattern","department","owner","writers"})
        pat=rule["pattern"]
        require(isinstance(pat,str) and pat and not pat.startswith("/") and ".." not in pat.split("/") and "\\" not in pat and "[" not in pat and "]" not in pat and ":" not in pat,"Invalid pattern")
        require(rule["department"] in deps and rule["owner"] in actors,"Unknown rule owner or department")
        writers=rule["writers"]
        require(isinstance(writers,list) and all(isinstance(w,str) and w in actors for w in writers) and rule["owner"] in writers,"Invalid writers")
    projects=read_json(local_file(root,org["projectRegistry"]))
    fields(projects,{"schemaVersion","projects"})
    require(type(projects["schemaVersion"]) is int and projects["schemaVersion"]==1,"Invalid project schema")
    pmap=unique_records(projects["projects"],"project")
    for p in pmap.values():
        fields(p,{"id","name","department","owner","repository","canonicalBranch","workspace","example"})
        require(p["department"] in deps and actors.get(p["owner"])=="product","Invalid project owner or department")
        require(all(isinstance(p[k],str) and p[k].strip() for k in ("name","repository","canonicalBranch","workspace")) and type(p["example"]) is bool,"Missing project reference")
    skills=read_json(local_file(root,org["skillRegistry"]))
    fields(skills,{"schemaVersion","skills"})
    require(type(skills["schemaVersion"]) is int and skills["schemaVersion"]==1,"Invalid skill schema")
    for skill in unique_records(skills["skills"],"skill").values():
        fields(skill,{"id","path"});local_file(root,skill["path"])
    return org,pmap

def rule_for(org,path):
    relative_path(path)
    return next((r for r in org["writeRules"] if fnmatch.fnmatchcase(path,r["pattern"])),None)

def check_write(root,actor,paths):
    org,_=load_registry(root)
    require(actor in org["actors"],"Unknown actor")
    results=[]
    for path in paths:
        r=rule_for(org,path)
        results.append({"path":path,"allowed":bool(r and actor in r["writers"]),"owner":r["owner"] if r else None})
    return {"allowed":all(r["allowed"] for r in results),"paths":results}

def git(root,*args,allowed=(0,)):
    try:
        result=subprocess.run(["git","-C",str(root),*args],capture_output=True,text=True,
                              encoding="utf-8",errors="replace",timeout=15,check=False)
    except (OSError,subprocess.TimeoutExpired) as e:
        raise HarnessError("Git unavailable or timed out") from e
    require(result.returncode in allowed,"Git command failed: "+args[0])
    return result

def git_info(root):
    top=git(root,"rev-parse","--show-toplevel").stdout.strip()
    require(Path(top).resolve()==root,"Root is not the headquarters Git root")
    branch=git(root,"branch","--show-current").stdout.strip()
    head=git(root,"rev-parse","HEAD",allowed=(0,128))
    up=git(root,"rev-parse","--abbrev-ref","--symbolic-full-name","@{u}",allowed=(0,128))
    upstream=up.stdout.strip() if up.returncode==0 else None
    diff=None
    if upstream and head.returncode==0:
        ahead,behind=git(root,"rev-list","--left-right","--count","HEAD...@{u}").stdout.split()
        diff={"ahead":int(ahead),"behind":int(behind)}
    status=git(root,"status","--porcelain=v1","-z","--untracked-files=all").stdout
    return {"branch":branch or None,"head":head.stdout.strip() if head.returncode==0 else None,
            "local_upstream":upstream,"local_upstream_divergence":diff,"clean":not status,
            "remote_readback_verified":False}

def audit(root,require_clean=False):
    org,pmap=load_registry(root)
    for file in REQUIRED:
        local_file(root,file)
    if (root/".git").exists():
        info=git_info(root)
        names=git(root,"ls-files","--cached","--others","--exclude-standard","-z").stdout.split("\0")
        paths=sorted(set(p for p in names if p))
    else:
        require(not require_clean,"Cannot require clean Git outside a Git repository")
        info=None
        paths=[p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    missing_rules=[p for p in paths if rule_for(org,p) is None]
    issues=["No first-match write rule: "+p for p in missing_rules]
    if require_clean and not info["clean"]:
        issues.append("Git worktree is not clean")
    return {"ok":not issues,"issues":issues,"projects":len(pmap),"checked_paths":len(paths),
            "git":info,"boundary":"Portable HQ structure and local Git checks only; no live remote verification or authorization."}

def init(destination):
    require(not destination.exists(),"Destination already exists")
    require(destination.parent.is_dir(),"Destination parent doesn't exist")
    shutil.copytree(TEMPLATE,destination)
    return {"initialized":str(destination),"next":"Replace synthetic project and actor references; create your private Git repository."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=".")
    sub=p.add_subparsers(dest="command",required=True)
    i=sub.add_parser("init");i.add_argument("destination")
    a=sub.add_parser("audit");a.add_argument("--require-clean",action="store_true")
    sub.add_parser("git-status")
    r=sub.add_parser("route");r.add_argument("project")
    w=sub.add_parser("check-write");w.add_argument("--actor",required=True);w.add_argument("--path",action="append",required=True)
    args=p.parse_args(argv)
    try:
        if args.command=="init":
            result=init(Path(args.destination).absolute())
        else:
            root=Path(args.root).resolve(strict=True)
            if args.command=="audit":
                result=audit(root,args.require_clean)
            elif args.command=="git-status":
                result=git_info(root)
            elif args.command=="route":
                _,projects=load_registry(root)
                require(args.project in projects,"Unknown project; consult the registry")
                result={"role":"product AI","project":projects[args.project],"next":"Confirm actual repository and read product AGENTS.md; example references are not live."}
            else:
                result=check_write(root,args.actor,args.path)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if result.get("ok") is False or result.get("allowed") is False else 0
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        print(f"Headquarters check rejected: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":raise SystemExit(main())
