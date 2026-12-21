"""Reproduce a synthetic workflow in a temporary directory; no external services."""
import json
import tempfile
from pathlib import Path
from .core import Workspace, HarnessError

def main():
    with tempfile.TemporaryDirectory(prefix="ai-org-demo-") as tmp:
        root=Path(tmp)
        ws=Workspace(root)
        ws.initialize()
        ws.append("create","coordinator","T1",{
            "title":"Create a sample release note","owner":"builder",
            "scopes":["docs"],"risk":"local","depends_on":[]})
        ws.append("claim","builder","T1",{})
        assert ws.check_scope("T1","builder",["docs/release.txt"])["allowed"]
        assert not ws.check_scope("T1","builder",["outside.txt"])["allowed"]
        (root/"docs").mkdir()
        (root/"docs"/"release.txt").write_text("Synthetic release note\n",encoding="utf-8")
        ws.append("submit","builder","T1",{"paths":["docs/release.txt"],
                  "verification":"Demo: file generated; no external release performed"})
        ws.append("review","reviewer","T1",{"decision":"accept","note":"Synthetic reviewer scenario"})
        ws.append("create","coordinator","T2",{
            "title":"Plan a hypothetical external publication","owner":"builder2",
            "scopes":["plan"],"risk":"external","depends_on":["T1"]})
        try:
            ws.append("claim","builder2","T2",{})
        except HarnessError:
            blocked=True
        else:
            raise AssertionError("Approval gate failed")
        # A simulated local approval event, not permission for any real action.
        ws.append("approve","owner","T2",{"note":"Simulated decision for planning only"})
        ws.append("claim","builder2","T2",{})
        ws.append("block","builder2","T2",{"note":"No external action performed"})
        audit=ws.audit()
        assert audit["ok"] and blocked
        print(json.dumps({"synthetic":True,"unapproved_claim_blocked":blocked,
                          "task_counts":ws.status()["task_counts"],"audit":audit,
                          "external_operation_performed":False},indent=2))

if __name__=="__main__": main()
