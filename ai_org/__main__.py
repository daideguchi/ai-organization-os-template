"""Command line entry point for the local AI organization harness."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from . import __version__
from .core import HarnessError, Workspace, read_json

def main(argv=None):
    p=argparse.ArgumentParser(description="Local role, scope, review and evidence ledger; no agent or shell execution.")
    p.add_argument("--root",default=".",help="Existing project directory")
    p.add_argument("--version",action="version",version=__version__)
    commands=p.add_subparsers(dest="command",required=True)
    init=commands.add_parser("init")
    init.add_argument("--policy",help="Trusted operator-owned JSON policy")
    commands.add_parser("status")
    commands.add_parser("audit")
    show=commands.add_parser("show")
    show.add_argument("task")
    def edit(name):
        s=commands.add_parser(name)
        s.add_argument("task")
        s.add_argument("--actor",required=True)
        return s
    check=edit("check-scope")
    check.add_argument("--path",action="append",required=True)
    c=edit("create")
    c.add_argument("--title",required=True)
    c.add_argument("--owner",required=True)
    c.add_argument("--scope",action="append",required=True)
    c.add_argument("--risk",choices=["local","external"],default="local")
    c.add_argument("--depends-on",action="append",default=[])
    edit("claim")
    for name in ("approve","block","resume","handoff","review"):
        e=edit(name)
        e.add_argument("--note",required=True)
        if name=="handoff":
            e.add_argument("--to",required=True)
        if name=="review":
            e.add_argument("--decision",choices=["accept","reject"],required=True)
    s=edit("submit")
    s.add_argument("--evidence",action="append",required=True)
    s.add_argument("--verification",required=True)
    args=p.parse_args(argv)
    try:
        ws=Workspace(args.root)
        cmd=args.command
        if cmd=="init":
            ws.initialize(read_json(Path(args.policy)) if args.policy else None)
            result={"initialized":True,"state":".ai-org"}
        elif cmd=="status":
            result=ws.status()
        elif cmd=="audit":
            result=ws.audit()
        elif cmd=="show":
            result=ws.show(args.task)
        elif cmd=="check-scope":
            result=ws.check_scope(args.task,args.actor,args.path)
        else:
            if cmd=="create":
                data={"title":args.title,"owner":args.owner,"scopes":args.scope,
                      "risk":args.risk,"depends_on":args.depends_on}
            elif cmd=="submit":
                data={"paths":args.evidence,"verification":args.verification}
            elif cmd=="claim":
                data={}
            else:
                data={"note":args.note}
                if cmd=="handoff":
                    data["to"]=args.to
                if cmd=="review":
                    data["decision"]=args.decision
            result=ws.append(cmd,args.actor,args.task,data)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if (cmd=="audit" and not result["ok"]) or (cmd=="check-scope" and not result["allowed"]) else 0
    except (OSError,ValueError,TypeError,RecursionError,KeyError) as exc:
        print(f"Harness rejected request: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
