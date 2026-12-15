import unittest
from scripts.resume_guard import reconcile,authorize_restart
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
    def test_restart_blocked(self):
        with self.assertRaises(ValueError):authorize_restart(rows("a","b"),{"a":{"decision":"REJECT","reason":"scope","evidence_ref":"source"}})
    def test_hold_blocked(self):
        with self.assertRaises(ValueError):authorize_restart(rows("a"),{"a":{"decision":"HOLD","reason":"missing","evidence_ref":"source"}})
    def test_no_evidence(self):
        with self.assertRaises(ValueError):authorize_restart(rows("a"),{"a":{"decision":"REJECT","reason":"scope"}})
    def test_complete(self):
        self.assertTrue(authorize_restart(rows("a"),{"a":{"decision":"REJECT","reason":"scope","evidence_ref":"source"}}))
if __name__=="__main__":unittest.main()
