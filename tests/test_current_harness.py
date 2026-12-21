import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from ai_org import current
from ai_org.core import HarnessError

class CurrentHarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"hq"
        current.init(self.root)

    def edit(self,path,fn):
        p=self.root/path
        d=json.loads(p.read_text(encoding="utf-8"))
        fn(d)
        p.write_text(json.dumps(d,ensure_ascii=False),encoding="utf-8")

    def write(self,path,data):
        (self.root/path).write_text(data,encoding="utf-8")

    def test_reference_layout(self):
        r=current.audit(self.root)
        self.assertTrue(r["ok"]);self.assertEqual(r["department_count"],10)
        self.assertEqual(r["checked_paths"],32)

    def test_init_refuses_existing(self):
        with self.assertRaises(HarnessError):current.init(self.root)

    def test_current_project_registry(self):
        _,_,_,p=current.read_state(self.root)
        self.assertEqual(p["EXAMPLE-PRODUCT"]["alias"],"example-product")
        self.assertEqual(p["EXAMPLE-PRODUCT"]["department"],"DEV")

    def test_first_match_not_broad(self):
        r=current.check_write(self.root,"AI-EXEC",[current.ORG])
        self.assertFalse(r["allowed"]);self.assertEqual(r["paths"][0]["owner"],"HUMAN-OWNER")

    def test_owner_authorized(self):
        self.assertTrue(current.check_write(self.root,"HUMAN-OWNER",[current.ORG])["allowed"])

    def test_department_write(self):
        self.assertTrue(current.check_write(self.root,"AI-DEV",["40_開発部/new.md"])["allowed"])

    def test_cross_department_denied(self):
        self.assertFalse(current.check_write(self.root,"AI-DEV",["20_経理部/new.md"])["allowed"])

    def test_case_insensitive_matching(self):
        self.assertTrue(current.check_write(self.root,"AI-EXEC",["00_社長室/README.MD"])["allowed"])

    def test_unclassified_file(self):
        self.write("unknown.md","example")
        r=current.audit(self.root);self.assertFalse(r["ok"])
        self.assertIn("No write rule: unknown.md",r["issues"])

    def test_role_reference(self):
        self.write("40_開発部/note.md","AI-UNKNOWN")
        self.assertFalse(current.audit(self.root)["ok"])

    def test_decision_reference(self):
        self.write("40_開発部/note.md","DEC-20260101-001")
        self.assertFalse(current.audit(self.root)["ok"])
        self.write(current.DECISIONS,"# Decisions\n\n## DEC-20260101-001\nSynthetic test only.\n")
        self.assertTrue(current.audit(self.root)["ok"])

    def test_status_project_cross_check(self):
        self.write("50_事業部/サンプル事業/状況.yaml","product_id: MISSING\n")
        self.assertFalse(current.audit(self.root)["ok"])

    def test_portfolio_business_id(self):
        self.write(current.BUSINESS_LIST,"# Business list\n")
        self.assertFalse(current.audit(self.root)["ok"])

    def test_portfolio_project_id(self):
        p=self.root/current.PORTFOLIO
        p.write_text(p.read_text().replace("EXAMPLE-PRODUCT","MISSING"),encoding="utf-8")
        self.assertFalse(current.audit(self.root)["ok"])

    def test_portfolio_not_generic_yaml(self):
        self.write(current.PORTFOLIO,"unexpected: true\n")
        with self.assertRaises(HarnessError):current.audit(self.root)

    def test_portfolio_duplicate_project(self):
        raw="businesses:\n  - id: X\n    project_ids:\n      - P\n      - P\n    management_record: 'x'\n"
        with self.assertRaises(HarnessError):current.simple_portfolio(raw)

    def test_owner_must_be_writer(self):
        self.edit(current.ORG,lambda d:d["writeRules"][0].update(writers=["AI-EXEC"]))
        with self.assertRaises(HarnessError):current.audit(self.root)

    def test_unknown_department(self):
        self.edit(current.ORG,lambda d:d["writeRules"][0].update(department="MISSING"))
        with self.assertRaises(HarnessError):current.audit(self.root)

    def test_duplicate_project_id(self):
        self.edit(current.PROJECTS,lambda d:d["projects"].append(d["projects"][0]))
        with self.assertRaises(HarnessError):current.audit(self.root)

    def test_duplicate_role_id(self):
        p=self.root/current.ROLES
        p.write_text(p.read_text()+"\n| AI-EXEC | duplicate |\n",encoding="utf-8")
        with self.assertRaises(HarnessError):current.audit(self.root)

    def test_missing_department_readme(self):
        (self.root/"20_経理部/README.md").unlink()
        with self.assertRaises(HarnessError):current.audit(self.root)

    def test_stale_warning_not_violation(self):
        self.write(current.DASHBOARD,"# Dashboard\n\n最終更新: 2000-01-01\n")
        r=current.audit(self.root);self.assertTrue(r["ok"]);self.assertTrue(any("30 days" in w for w in r["warnings"]))

    def test_require_clean_when_no_git(self):
        self.assertFalse(current.audit(self.root,True)["ok"])

    def test_symlink_rejected(self):
        link=self.root/"40_開発部/link.md"
        try:link.symlink_to(self.root/"README.md")
        except OSError:self.skipTest("symlink unavailable")
        self.assertFalse(current.audit(self.root)["ok"])

    @unittest.skipUnless(shutil.which("git"),"git not found")
    def test_git_same_change_dashboard(self):
        def run(*args):
            return subprocess.run(["git","-C",str(self.root),*args],check=True,capture_output=True,text=True)
        run("init");run("add",".")
        run("-c","user.name=Synthetic","-c","user.email=synthetic@example.invalid","commit","-m","Synthetic")
        base=run("rev-parse","HEAD").stdout.strip()
        r=current.audit(self.root,True)
        self.assertTrue(r["ok"]);self.assertFalse(r["git"]["remote_readback_verified"])
        self.edit(current.PROJECTS,lambda d:d.update(policy="Synthetic revised policy"))
        self.assertFalse(current.audit(self.root)["ok"])
        p=self.root/current.DASHBOARD
        p.write_text(p.read_text()+"\nRevised example portfolio status.\n",encoding="utf-8")
        self.assertTrue(current.audit(self.root)["ok"])
        run("add",".")
        run("-c","user.name=Synthetic","-c","user.email=synthetic@example.invalid","commit","-m","Synthetic update")
        self.assertTrue(current.audit(self.root,True,base)["ok"])

if __name__=="__main__":unittest.main()
