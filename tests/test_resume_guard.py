import unittest
from scripts.resume_guard import reconcile,authorize_restart,digest

def rows(*ids):return [{"record_id":i} for i in ids]
class ResumeTests(unittest.TestCase):
    def test_loss(self):
        r=reconcile(rows("a","b","c"),rows("a","b"))
        self.assertEqual(r["retained_missing"],["c"])
        self.assertEqual(len(r["pending"]),3)
    def test_union(self):
        r=reconcile(rows("a","b"),rows("b","c"))
        self.assertEqual([x["record_id"] for x in r["pending"]],["a","b","c"])
    def test_idempotent(self):
        r=reconcile(rows("a","b"),rows("a"))
        self.assertEqual(reconcile(r["pending"],rows("a"))["pending"],r["pending"])
    def test_empty_incoming(self):
        self.assertEqual(reconcile(rows("a"),[])["pending"],rows("a"))
    def test_duplicate(self):
        with self.assertRaises(ValueError):reconcile(rows("a","a"),[])
    def test_conflict_preserved(self):
        old=[{"record_id":"a","status":"OPEN"}];new=[{"record_id":"a","status":"DONE"}]
        r=reconcile(old,new)
        self.assertEqual(r["pending"],old)
        self.assertEqual(r["conflicts"],[{"record_id":"a","previous":old[0],"incoming":new[0]}])
    def setUp(self):
        self.task="synthetic-task";self.contract=digest({"goal":"synthetic"})
        self.pending=rows("a")
        self.dispositions={"a":{"decision":"COMPLETED","reason":"fixture","evidence_ref":"fixture:1"}}
        self.receipts={"a":{"verdict":"PASS","task_id":self.task,"contract_sha256":self.contract,
            "record_sha256":digest(self.pending[0]),"disposition_sha256":digest(self.dispositions["a"]),
            "evidence_ref":"fixture:1","actor_id":"worker","verifier_id":"reviewer"}}
    def check(self,pending=None,dispositions=None,receipts=None,task=None,contract=None):
        return authorize_restart(self.pending if pending is None else pending,
            self.dispositions if dispositions is None else dispositions,
            task_id=self.task if task is None else task,
            contract_sha256=self.contract if contract is None else contract,
            verified_receipts=self.receipts if receipts is None else receipts)
    def test_restart_blocked(self):
        with self.assertRaises(ValueError):self.check(pending=rows("a","b"))
    def test_hold_blocked(self):
        self.dispositions["a"]["decision"]="HOLD"
        with self.assertRaises(ValueError):self.check()
    def test_no_evidence(self):
        del self.dispositions["a"]["evidence_ref"]
        with self.assertRaises(ValueError):self.check()
    def test_unsupported_reference(self):
        with self.assertRaises(ValueError):self.check(receipts={})
    def test_legacy_call_fail_closed(self):
        with self.assertRaises(ValueError):authorize_restart(self.pending,self.dispositions)
    def test_self_certification(self):
        self.receipts["a"]["verifier_id"]="worker"
        with self.assertRaises(ValueError):self.check()
    def test_wrong_task(self):
        with self.assertRaises(ValueError):self.check(task="different")
    def test_changed_contract(self):
        with self.assertRaises(ValueError):self.check(contract=digest({"goal":"different"}))
    def test_modified_record(self):
        with self.assertRaises(ValueError):self.check(pending=[{"record_id":"a","changed":True}])
    def test_modified_disposition(self):
        self.dispositions["a"]["reason"]="different"
        with self.assertRaises(ValueError):self.check()
    def test_complete(self):
        self.assertTrue(self.check())
if __name__=="__main__":unittest.main()
