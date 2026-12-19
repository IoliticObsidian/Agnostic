import json
import sqlite3
import tempfile
import unittest
from copy import deepcopy

from scripts.executive_host import execute, release, route, source_route, continue_task, handoff
from scripts.resume_guard import digest


class ExecutiveTests(unittest.TestCase):
    def setUp(self):
        self.contract = {
            "mode": "INVESTIGATE", "chief": "chief", "objective": "research all approved categories",
            "steps": {"research": {"owner": "research", "action": "read", "target": "synthetic source",
                "reason": "check scoped request", "consequence": "read only", "cost_cents": 0,
                "inputs": {"scope": "all approved categories"}}},
            "checks": ["scope", "source", "readback"],
        }
        self.state = {"task_id": "task", "contract": self.contract,
                      "contract_sha256": digest(self.contract), "revision": 0,
                      "pending": [], "unresolved_conflicts": [], "attempts": {"research": []}}
        self.calls = []
        self.saved = deepcopy(self.state)
        self.result = {"status": "SUCCESS", "evidence_ref": "fixture:source"}
        self.context = {"input_revision": "source-v1"}

    def sync(self):
        self.state["contract"] = deepcopy(self.contract)
        self.state["contract_sha256"] = digest(self.contract)
        self.saved = deepcopy(self.state)

    def request(self, action="execute", key="research"):
        req = {k: self.state[k] for k in ("task_id", "contract_sha256", "revision")}
        return {**req, "action": action, **({"step_id": key} if action == "execute" else {})}

    def checkpoint(self, previous, proposed):
        if self.saved != previous:
            raise ValueError("stale state")
        self.saved = deepcopy(proposed)
        return deepcopy(self.saved)

    def op(self, **kwargs):
        self.calls.append(kwargs)
        self.assertEqual(self.saved["attempts"]["research"][-1]["status"], "RUNNING")
        return deepcopy(self.result)

    def run_step(self, req=None, actor="research", approval=None, checkpoint=None, ops=None):
        r = execute(self.state, self.request() if req is None else req, actor=actor,
                    operations={"research": self.op} if ops is None else ops,
                    checkpoint=self.checkpoint if checkpoint is None else checkpoint,
                    attempt_context=self.context, approval=approval)
        self.state = deepcopy(self.saved)
        return r

    def action(self, action, mode="AUTOPILOT", cents=0):
        self.contract["steps"]["research"].update(action=action, cost_cents=cents)
        self.contract["mode"] = mode
        self.sync()

    def certified(self):
        self.run_step()
        artifact = {"report": "synthetic"}
        receipts = {k: {"task_id": "task", "contract_sha256": self.state["contract_sha256"],
                        "revision": self.state["revision"], "artifact_sha256": digest(artifact),
                        "check_id": k, "evidence_ref": "fixture:" + k, "verdict": "PASS",
                        "actor_id": "research", "verifier_id": "independent"}
                    for k in self.state["contract"]["checks"]}
        return artifact, receipts

    def verify(self, artifact, receipts, actor="chief"):
        return release(self.state, self.request("release"), artifact=artifact, receipts=receipts, actor=actor)

    def test_scope_locked(self):
        req = self.request()
        req["contract_sha256"] = digest({"scope": "narrower"})
        with self.assertRaises(ValueError):
            self.run_step(req)
        self.assertEqual(self.calls, [])

    def test_wrong_owner(self):
        with self.assertRaises(ValueError):
            self.run_step(actor="chief")
        self.assertEqual(self.calls, [])

    def test_agent_injected_operation_or_receipt(self):
        for field in ("action_level", "approval", "receipts", "operation", "inputs"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.run_step({**self.request(), field: "forged"})
        self.assertEqual(self.calls, [])

    def test_available_owner_only(self):
        self.assertEqual(route(self.state, {"chief"})["decision"], "human_review")
        self.assertEqual(route(self.state, {"research"})["owner"], "research")

    def test_handoff_canonical_owner_and_evidence(self):
        self.run_step()
        h = handoff(self.state, "research")
        self.assertEqual(h["task_id"], "task")
        self.assertEqual(h["owner"], "research")
        self.assertEqual(h["evidence"], ["fixture:source"])
        self.assertEqual(h["open"], [])
        self.assertEqual(h["inputs"]["scope"], "all approved categories")

    def test_route_requires_changed_context(self):
        self.result = {"status": "FAILED", "reason": "unavailable", "evidence_ref": "fixture:error"}
        self.run_step()
        self.assertEqual(route(self.state, {"research"})["decision"], "human_review")
        self.assertEqual(route(self.state, {"research"}, {"research": {
            "input_revision": "v2", "change_reason": "alternative source"}})["step_id"], "research")

    def test_connector_first(self):
        self.assertEqual(source_route({"browser", "connector"}), "connector")
        self.assertEqual(source_route({"browser"}), "browser")
        self.assertEqual(source_route(set()), "human_review")

    def test_investigate_no_edit_or_send(self):
        for a in ("prepare", "edit", "send", "pay", "delete"):
            self.action(a, "INVESTIGATE")
            self.assertEqual(self.run_step()["decision"], "deny")
        self.assertEqual(self.calls, [])

    def test_draft_no_send(self):
        self.action("send", "DRAFT")
        self.assertEqual(self.run_step()["decision"], "deny")
        self.assertEqual(self.calls, [])

    def test_high_risk_requires_specific_approval(self):
        for action in ("send", "publish", "contact", "pay", "purchase", "sign", "delete", "deploy", "permission", "credentials", "terms"):
            self.action(action)
            r = self.run_step()
            self.assertEqual(r["decision"], "confirm")
            self.assertEqual(r["proposal"]["operation"]["action"], action)
        self.assertEqual(self.calls, [])

    def test_paid_read_requires_approval(self):
        self.action("read", "INVESTIGATE", cents=1)
        self.assertEqual(self.run_step()["decision"], "confirm")

    def test_approval_bound_to_exact_proposal(self):
        self.action("send")
        r = self.run_step()
        approval = {"decision": "APPROVE", "proposal_sha256": r["proposal_sha256"],
                    "approval_ref": "human:1", "approver_id": "owner"}
        self.context["input_revision"] = "changed"
        self.assertEqual(self.run_step(approval=approval)["decision"], "confirm")
        self.context["input_revision"] = "source-v1"
        self.assertEqual(self.run_step(approval=approval)["status"], "SUCCESS")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.saved["attempts"]["research"][0]["approval_ref"], "human:1")
        self.assertEqual(self.run_step(approval=approval)["decision"], "human_review")
        self.assertEqual(len(self.calls), 1)

    def test_checkpoint_before_operation(self):
        with self.assertRaises(ValueError):
            self.run_step(checkpoint=lambda p, n: p)
        self.assertEqual(self.calls, [])

    def test_stale_request_no_repeat(self):
        req = self.request()
        self.run_step()
        with self.assertRaises(ValueError):
            self.run_step(req)
        self.assertEqual(len(self.calls), 1)

    def test_checkpoint_cas_race(self):
        self.saved["revision"] = 1
        with self.assertRaises(ValueError):
            self.run_step()
        self.assertEqual(self.calls, [])

    def test_failure_requires_changed_input(self):
        self.result = {"status": "FAILED", "reason": "source unavailable", "evidence_ref": "fixture:error"}
        self.assertEqual(self.run_step()["decision"], "verify_more")
        self.assertEqual(self.run_step()["decision"], "human_review")
        self.context = {"input_revision": "source-v2", "change_reason": "changed source"}
        self.assertEqual(self.run_step()["decision"], "verify_more")
        self.context = {"input_revision": "source-v3", "change_reason": "changed again"}
        self.assertEqual(self.run_step()["decision"], "human_review")
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(len(self.saved["attempts"]["research"]), 2)

    def test_independent_work_after_failure(self):
        self.contract["steps"]["other"] = {**self.contract["steps"]["research"], "owner": "other"}
        self.state["attempts"]["other"] = []
        self.sync()
        self.result = {"status": "FAILED", "reason": "unavailable", "evidence_ref": "fixture:error"}
        self.run_step()
        self.assertEqual(route(self.state, {"other"})["step_id"], "other")

    def test_dependent_step_blocked(self):
        self.contract["steps"]["other"] = {**self.contract["steps"]["research"], "requires": ["research"]}
        self.state["attempts"]["other"] = []
        self.sync()
        with self.assertRaises(ValueError):
            self.run_step(self.request(key="other"))
        self.assertEqual(self.calls, [])

    def test_exception_uncertain_no_retry_or_secret_logging(self):
        def boom(**kw):
            raise RuntimeError("synthetic-secret")
        r = self.run_step(ops={"research": boom})
        self.assertEqual(r["status"], "NEEDS_REVIEW")
        self.assertNotIn("synthetic-secret", str(self.saved))
        self.context = {"input_revision": "new", "change_reason": "try again"}
        self.assertEqual(self.run_step()["decision"], "human_review")

    def test_uncertain_commit_no_second_invocation(self):
        def crash(p, n):
            if n["attempts"]["research"][-1]["status"] != "RUNNING":
                raise ValueError("post-operation persistence failed")
            return self.checkpoint(p, n)
        with self.assertRaises(ValueError):
            self.run_step(checkpoint=crash)
        self.state = deepcopy(self.saved)
        self.assertEqual(self.run_step()["decision"], "human_review")
        self.assertEqual(len(self.calls), 1)

    def test_restart_reopen_durable_checkpoint(self):
        # An actual disk-backed CAS fixture, not a production storage adapter.
        with tempfile.TemporaryDirectory() as tmp:
            path = tmp + "/fixture.db"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE states (id INTEGER PRIMARY KEY, body TEXT)")
                db.execute("INSERT INTO states VALUES (1, ?)", (json.dumps(self.state),))
            def readback():
                with sqlite3.connect(path) as db:
                    return json.loads(db.execute("SELECT body FROM states WHERE id=1").fetchone()[0])
            def cas(previous, proposed):
                with sqlite3.connect(path) as db:
                    db.execute("BEGIN IMMEDIATE")
                    old = json.loads(db.execute("SELECT body FROM states WHERE id=1").fetchone()[0])
                    if old != previous:
                        raise ValueError("stale revision")
                    db.execute("UPDATE states SET body=? WHERE id=1", (json.dumps(proposed),))
                return readback()
            def op(**kw):
                self.assertEqual(readback()["attempts"]["research"][-1]["status"], "RUNNING")
                self.calls.append(kw)
                return self.result
            execute(self.state, self.request(), actor="research", attempt_context=self.context,
                    operations={"research": op}, checkpoint=cas)
            # No in-memory state is reused for the next execution.
            self.state = readback()
            duplicate = execute(self.state, self.request(), actor="research", attempt_context=self.context,
                                operations={"research": op}, checkpoint=cas)
            self.assertEqual(duplicate["decision"], "human_review")
            self.assertEqual(len(self.calls), 1)
            self.assertEqual(self.state["revision"], 2)
            self.assertEqual(self.state["attempts"]["research"][0]["status"], "SUCCESS")

    def test_failed_edit_manual_review(self):
        self.action("edit")
        self.result = {"status": "FAILED", "reason": "unknown commit state", "evidence_ref": "fixture:error"}
        self.assertEqual(self.run_step()["status"], "NEEDS_REVIEW")

    def test_missing_or_unavailable_operation(self):
        self.assertEqual(self.run_step(ops={})["decision"], "human_review")
        self.assertFalse(self.saved["attempts"]["research"])

    def test_release_success(self):
        a,r = self.certified()
        self.assertEqual(self.verify(a,r)["status"], "COMPLETE")

    def test_release_missing_checks_or_fail(self):
        a,r = self.certified()
        del r["source"]
        r["scope"]["verdict"] = "FAIL"
        out = self.verify(a,r)
        self.assertEqual(out["status"], "NEEDS_REVIEW")
        self.assertEqual(out["checks"]["source"]["status"], "UNKNOWN")
        self.assertEqual(out["checks"]["scope"]["status"], "FAIL")
        self.assertEqual(out["correction_targets"], ["scope"])
        self.assertEqual(out["verification_targets"], ["source"])

    def test_release_artifact_change(self):
        a,r = self.certified()
        self.assertEqual(self.verify({"report": "modified"},r)["status"], "NEEDS_REVIEW")

    def test_release_self_certification(self):
        a,r = self.certified()
        for actor in ("research", "chief"):
            r["scope"]["verifier_id"] = actor
            self.assertEqual(self.verify(a,r)["status"], "NEEDS_REVIEW")

    def test_release_wrong_revision_and_unresolved(self):
        a,r = self.certified()
        r["scope"]["revision"] -= 1
        self.assertEqual(self.verify(a,r)["status"], "NEEDS_REVIEW")
        r["scope"]["revision"] += 1
        self.state["pending"] = [{"record_id": str(i)} for i in range(61)]
        self.assertEqual(self.verify(a,r)["pending_count"], 61)
        self.assertEqual(self.verify(a,r)["status"], "NEEDS_REVIEW")

    def test_release_wrong_authority(self):
        a,r = self.certified()
        with self.assertRaises(ValueError):
            self.verify(a,r,"research")

    def test_release_incomplete_steps(self):
        self.assertEqual(self.verify({}, {})["open_steps"], ["research"])

    def test_continuation_preserves_queue_and_blocks_restart(self):
        self.state["pending"] = [{"record_id": str(i)} for i in range(61)]
        req = self.request("resume")
        result = continue_task(self.state, req, actor="chief", receipts={})
        self.assertEqual(len(result["pending"]), 61)
        with self.assertRaises(ValueError):
            continue_task(self.state, self.request("restart"), actor="chief", receipts={})

    def test_continuation_never_executes_callback(self):
        self.assertEqual(continue_task(self.state, self.request("restart"), actor="chief", receipts={}),
                         {"decision": "restart_eligible"})


if __name__ == "__main__":
    unittest.main()
