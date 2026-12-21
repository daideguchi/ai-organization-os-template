import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from ai_org import hq
from ai_org.core import HarnessError

class HeadquartersTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"hq"
        hq.init(self.root)

    def edit(self, rel, fn):
        p=self.root/rel
        data=json.loads(p.read_text(encoding="utf-8"))
        fn(data)
        p.write_text(json.dumps(data),encoding="utf-8")

    def test_template_audit(self):
        self.assertTrue(hq.audit(self.root)["ok"])

    def test_init_no_overwrite(self):
        with self.assertRaises(HarnessError): hq.init(self.root)

    def test_first_match_owner(self):
        result=hq.check_write(self.root,"hq-agent",["headquarters/organization.json"])
        self.assertFalse(result["allowed"])
        self.assertEqual(result["paths"][0]["owner"],"human-owner")

    def test_correct_department(self):
        self.assertTrue(hq.check_write(self.root,"business-agent",["departments/business/new.md"])["allowed"])

    def test_wrong_department(self):
        self.assertFalse(hq.check_write(self.root,"dev-agent",["departments/business/new.md"])["allowed"])

    def test_no_matching_rule(self):
        (self.root/"unknown.md").write_text("example")
        self.assertFalse(hq.audit(self.root)["ok"])

    def test_missing_skill(self):
        (self.root/"skills/operate-headquarters/SKILL.md").unlink()
        with self.assertRaises(HarnessError): hq.audit(self.root)

    def test_duplicate_project(self):
        self.edit("headquarters/projects.json",lambda d:d["projects"].append(d["projects"][0]))
        with self.assertRaises(HarnessError): hq.audit(self.root)

    def test_project_owner_role(self):
        self.edit("headquarters/projects.json",lambda d:d["projects"][0].update(owner="hq-agent"))
        with self.assertRaises(HarnessError): hq.audit(self.root)

    def test_project_example(self):
        _,projects=hq.load_registry(self.root)
        self.assertTrue(projects["EXAMPLE-PRODUCT"]["example"])

    def test_unknown_actor(self):
        with self.assertRaises(HarnessError): hq.check_write(self.root,"nobody",["headquarters/plans.md"])

    def test_unsafe_path(self):
        with self.assertRaises(HarnessError): hq.check_write(self.root,"hq-agent",["../outside"])

    def test_clean_requires_git(self):
        with self.assertRaises(HarnessError): hq.audit(self.root,True)

    @unittest.skipUnless(shutil.which("git"),"git not found")
    def test_local_git_readback_not_remote(self):
        def run(*args):
            subprocess.run(["git","-C",str(self.root),*args],check=True,capture_output=True)
        run("init");run("add",".")
        run("-c","user.name=Synthetic","-c","user.email=synthetic@example.invalid","commit","-m","Synthetic")
        result=hq.audit(self.root,True)
        self.assertTrue(result["ok"])
        self.assertFalse(result["git"]["remote_readback_verified"])
        self.assertIsNone(result["git"]["local_upstream"])
        (self.root/"unclassified.md").write_text("example")
        self.assertFalse(hq.audit(self.root,True)["ok"])

if __name__=="__main__": unittest.main()
