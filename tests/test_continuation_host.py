import unittest
from scripts.continuation_host import dispatch
from scripts.resume_guard import digest

class HostTests(unittest.TestCase):
    def setUp(self):
        self.contract={"scope":["one","two"],"target":2}
        self.state={"task_id":"test-task","contract":self.contract,
                    "contract_sha256":digest(self.contract),
                    "pending":[{"record_id":"1"},{"record_id":"2"}]}
        self.req={"task_id":"test-task","contract_sha256":digest(self.contract),
                  "action":"restart","dispositions":{}}
        self.receipts={}
        self.calls=[]
    def op(self,**kwargs):
        self.calls.append(kwargs)
        return {"operation":"executed"}
    def run_request(self):
        return dispatch(state=self.state,receipts=self.receipts,
                        request=self.req,operation=self.op)
    def certify(self):
        for record in self.state["pending"]:
            key=record["record_id"]
            d={"decision":"COMPLETED","reason":"synthetic test","evidence_ref":"fixture:"+key}
            self.req["dispositions"][key]=d
            self.receipts[key]={"verdict":"PASS","task_id":self.state["task_id"],
                "contract_sha256":self.state["contract_sha256"],
                "record_sha256":digest(record),"disposition_sha256":digest(d),
                "evidence_ref":d["evidence_ref"],"actor_id":"worker","verifier_id":"reviewer"}
    def blocked(self):
        with self.assertRaises(ValueError):self.run_request()
        self.assertEqual(self.calls,[])
    def test_skip_queue(self):self.blocked()
    def test_missing_receipts(self):
        self.certify();self.receipts={};self.blocked()
    def test_wrong_task(self):
        self.certify();self.req["task_id"]="other";self.blocked()
    def test_scope_drift(self):
        self.certify();self.req["contract_sha256"]=digest({"scope":["one"]});self.blocked()
    def test_canonical_state_tamper(self):
        self.certify();self.state["contract"]={"scope":["one"]};self.blocked()
    def test_agent_supplied_receipts(self):
        self.certify();self.req["verified_receipts"]=self.receipts;self.blocked()
    def test_conflicts_blocked(self):
        self.certify();self.state["unresolved_conflicts"]=["1"];self.blocked()
    def test_missing_pending_queue(self):
        self.certify();del self.state["pending"];self.blocked()
    def test_unknown_action(self):
        self.req["action"]="release";self.blocked()
    def test_resume_without_restart(self):
        self.req.pop("dispositions");self.req["action"]="resume"
        self.req["incoming"]=[{"record_id":"3"}]
        result=self.run_request()
        self.assertEqual([r["record_id"] for r in result["pending"]],["1","2","3"])
        self.assertEqual(self.calls,[])
    def test_authorized_operation(self):
        self.certify();self.assertEqual(self.run_request(),{"operation":"executed"})
        self.assertEqual(len(self.calls),1)
    def test_61_unresolved_regression(self):
        self.state["pending"]=[{"record_id":str(i)} for i in range(61)]
        self.req["dispositions"]={}
        self.blocked()

if __name__=="__main__":unittest.main()
