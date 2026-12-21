import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ai_org.core import DEFAULT_POLICY, HarnessError, Workspace, hashed, relative_path, replay

class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.ws=Workspace(self.root)
        self.ws.initialize()
        (self.root/"src").mkdir()
        (self.root/"src"/"result.txt").write_text("synthetic output",encoding="utf-8")
        self.artifact="src/result.txt"

    def append(self, action, actor="builder", task="T1", **data):
        return self.ws.append(action,actor,task,data)

    def create(self, task="T1", owner="builder", scopes=None, risk="local", deps=None, actor="coordinator"):
        return self.append("create",actor,task,title="Synthetic task",owner=owner,
                           scopes=scopes or ["src"],risk=risk,depends_on=deps or [])

    def active(self):
        self.create()
        self.append("claim")

    def submit(self):
        self.append("submit",paths=[self.artifact],verification="Observed synthetic check")

    def done(self):
        self.active(); self.submit()
        self.append("review","reviewer",decision="accept",note="Inspected")

    def assert_reject(self, fn, *args, **kw):
        before=self.ws.ledger_path.read_bytes()
        with self.assertRaises((HarnessError,OSError,ValueError)):
            fn(*args,**kw)
        self.assertEqual(before,self.ws.ledger_path.read_bytes())

    def test_init_non_overwrite(self):
        self.assert_reject(self.ws.initialize)

    def test_empty_status(self):
        self.assertEqual(self.ws.status()["events"],0)

    def test_lifecycle(self):
        self.done()
        self.assertEqual(self.ws.status()["task_counts"],{"done":1})
        self.assertTrue(self.ws.audit()["ok"])

    def test_create_role(self):
        self.assert_reject(self.create,actor="builder")

    def test_unknown_owner(self):
        self.assert_reject(self.create,owner="ghost")

    def test_wrong_assignee(self):
        self.create(); self.assert_reject(self.append,"claim","builder2")

    def test_duplicate_task(self):
        self.create(); self.assert_reject(self.create)

    def test_dependency_requires_done(self):
        self.create()
        self.create("T2",owner="builder2",scopes=["docs"],deps=["T1"])
        self.assert_reject(self.append,"claim","builder2","T2")

    def test_dependency_invalid(self):
        self.assert_reject(self.create,deps=["missing"])

    def test_dependency_after_done(self):
        self.done()
        self.create("T2",owner="builder2",scopes=["docs"],deps=["T1"])
        self.append("claim","builder2","T2")

    def test_overlap(self):
        self.active()
        self.create("T2",owner="builder2",scopes=["src/sub"])
        self.assert_reject(self.append,"claim","builder2","T2")

    def test_case_overlap(self):
        self.active()
        self.create("T2",owner="builder2",scopes=["SRC/Sub"])
        self.assert_reject(self.append,"claim","builder2","T2")

    def test_nonoverlap(self):
        self.active()
        self.create("T2",owner="builder2",scopes=["src2"])
        self.append("claim","builder2","T2")
        self.assertEqual(self.ws.status()["task_counts"],{"in_progress":2})

    def test_scope_release_done(self):
        self.done(); self.create("T2",owner="builder2")
        self.append("claim","builder2","T2")

    def test_scope_release_handoff(self):
        self.active()
        self.append("handoff",to="builder2",note="Needs another worker")
        self.assertEqual(self.ws.status()["tasks"][0]["owner"],"builder2")
        self.append("claim","builder2")

    def test_handoff_wrong_role(self):
        self.active(); self.assert_reject(self.append,"handoff",to="reviewer",note="wrong")

    def test_block_and_resume(self):
        self.active(); self.append("block",note="Awaiting file")
        self.assertEqual(self.ws.status()["task_counts"],{"blocked":1})
        self.append("resume",note="Resolved")
        self.submit()

    def test_block_keeps_scope(self):
        self.active(); self.append("block",note="Waiting")
        self.create("T2",owner="builder2")
        self.assert_reject(self.append,"claim","builder2","T2")

    def test_external_requires_approval(self):
        self.create(risk="external"); self.assert_reject(self.append,"claim")
        self.assert_reject(self.append,"approve","coordinator",note="no")
        self.append("approve","owner",note="Owner decision recorded")
        self.append("claim")

    def test_external_handoff_requires_new_approval(self):
        self.create(risk="external")
        self.append("approve","owner",note="Reviewed scope")
        self.append("claim")
        self.append("handoff",to="builder2",note="Reassign")
        self.assert_reject(self.append,"claim","builder2")
        self.append("approve","owner",note="New handoff reviewed")
        self.append("claim","builder2")

    def test_self_review(self):
        self.active(); self.submit()
        self.assert_reject(self.append,"review","builder",decision="accept",note="no")

    def test_reject_rework(self):
        self.active(); self.submit()
        self.append("review","reviewer",decision="reject",note="Revise output")
        self.assertEqual(self.ws.status()["task_counts"],{"in_progress":1})
        self.submit()
        self.append("review","reviewer",decision="accept",note="Fixed")
        self.assertTrue(self.ws.audit()["ok"])

    def test_submit_requires_evidence(self):
        self.active(); self.assert_reject(self.append,"submit",paths=[],verification="no file")

    def test_reference_out_of_scope(self):
        self.active()
        (self.root/"outside.txt").write_text("not in scope")
        self.assert_reject(self.append,"submit",paths=["outside.txt"],verification="check")

    def test_reference_wrong_case(self):
        self.create(scopes=["SRC"]); self.append("claim")
        self.assert_reject(self.submit)

    def test_duplicate_evidence(self):
        self.active(); self.assert_reject(self.append,"submit",paths=[self.artifact,self.artifact],verification="check")

    def test_missing_artifact(self):
        self.active(); self.assert_reject(self.append,"submit",paths=["src/missing"],verification="check")

    def test_symlink_artifact(self):
        self.active()
        target=self.root/"src"/"link"
        try:
            target.symlink_to(self.root/"src"/"result.txt")
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assert_reject(self.append,"submit",paths=["src/link"],verification="check")

    def test_path_restrictions(self):
        for x in ["/tmp/x","../x","src/../x","src//x","C:/x","a\\b",".git/config",
                  "src/.env","src/.ai-org/a","src/CON","src/a?b","src/"]:
            with self.subTest(path=x),self.assertRaises(HarnessError):
                relative_path(x)

    def test_review_blocks_changed_artifact(self):
        self.active(); self.submit()
        (self.root/self.artifact).write_text("changed")
        self.assert_reject(self.append,"review","reviewer",decision="accept",note="check")

    def test_audit_detects_drift(self):
        self.done(); (self.root/self.artifact).unlink()
        a=self.ws.audit()
        self.assertFalse(a["ok"]); self.assertEqual(len(a["evidence_drift"]),1)

    def test_audit_detects_tampered_event(self):
        self.done(); p,l,_=self.ws.read()
        l["events"][0]["data"]["title"]="tamper"
        with self.assertRaises(HarnessError): replay(l,p)

    def test_replay_rejects_invalid_transition_even_rehashed(self):
        self.active()
        p,l,_=self.ws.read()
        event=l["events"][1]
        event["actor"]="reviewer"
        event["sha256"]=hashed({k:v for k,v in event.items() if k!="sha256"})
        with self.assertRaises(HarnessError): replay(l,p)

    def test_policy_drift(self):
        p,l,_=self.ws.read()
        p["actors"]["other"]="worker"
        with self.assertRaises(HarnessError): replay(l,p)

    def test_duplicate_json_keys(self):
        self.ws.ledger_path.write_text('{"events":[],"events":[]}',encoding="utf-8")
        with self.assertRaises(HarnessError): self.ws.status()

    def test_write_lock(self):
        self.ws.lock_path.mkdir()
        self.assert_reject(self.create)
        self.ws.lock_path.rmdir()

    def test_show_history(self):
        self.active(); self.append("block",note="Awaiting document")
        self.append("handoff",to="builder2",note="Resume from this note")
        r=self.ws.show("T1")
        self.assertEqual(r["history"][-1]["data"]["note"],"Resume from this note")
        self.assertEqual(r["task"]["owner"],"builder2")

    def test_check_scope_allowed(self):
        self.active()
        self.assertTrue(self.ws.check_scope("T1","builder",["src/new.txt"])["allowed"])

    def test_check_scope_denied(self):
        self.active()
        r=self.ws.check_scope("T1","builder",["src/new.txt","docs/outside"])
        self.assertFalse(r["allowed"])
        self.assertEqual(r["outside_scope"],["docs/outside"])

    def test_check_scope_wrong_actor(self):
        self.active()
        with self.assertRaises(HarnessError):
            self.ws.check_scope("T1","builder2",["src/new.txt"])

    def test_check_scope_cli_exit(self):
        self.active()
        r=subprocess.run([sys.executable,"-m","ai_org","--root",str(self.root),
                          "check-scope","T1","--actor","builder","--path","docs/file"],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,1)

    def test_cli_happy_path(self):
        cmd=[sys.executable,"-m","ai_org","--root",str(self.root)]
        output=subprocess.run(cmd+["status"],capture_output=True,text=True)
        self.assertEqual(output.returncode,0)
        self.assertEqual(json.loads(output.stdout)["events"],0)

    def test_cli_error_exit(self):
        cmd=[sys.executable,"-m","ai_org","--root",str(self.root),"claim","bad","--actor","ghost"]
        result=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(result.returncode,2)

    def test_cli_drift_exit(self):
        self.done(); (self.root/self.artifact).write_text("changed")
        result=subprocess.run([sys.executable,"-m","ai_org","--root",str(self.root),"audit"],capture_output=True,text=True)
        self.assertEqual(result.returncode,1)

if __name__=="__main__": unittest.main()
