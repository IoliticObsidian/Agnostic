"""Host-owned IOLITE task controls. No model calls, network, or account mutations.

The trusted caller supplies canonical state, authenticated actor, configured
operations, independent receipts and a compare-and-swap checkpoint function.
Expose request only to workers; do not expose the trusted arguments or callbacks.
"""
from copy import deepcopy

from scripts.resume_guard import digest
from scripts.continuation_host import dispatch as continuation_dispatch

LEVELS = {
    "read": 0, "prepare": 1, "edit": 2, "send": 3, "publish": 3,
    "contact": 3, "pay": 4, "purchase": 4, "sign": 4, "delete": 4,
    "deploy": 4, "permission": 4, "credentials": 4, "terms": 4,
}
MODES = {"INVESTIGATE": 0, "DRAFT": 1, "AUTOPILOT": 4}


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def validate(state, request):
    """Bind every operation to canonical scope and current revision."""
    if not isinstance(state, dict) or not isinstance(request, dict):
        raise ValueError("missing state or request")
    contract = state.get("contract")
    if not isinstance(contract, dict) or digest(contract) != state.get("contract_sha256"):
        raise ValueError("canonical contract mismatch")
    if not nonblank(state.get("task_id")) or type(state.get("revision")) is not int or state["revision"] < 0:
        raise ValueError("invalid task identity or revision")
    if any(request.get(k) != state[k] for k in ("task_id", "contract_sha256", "revision")):
        raise ValueError("wrong task, stale revision or scope change")
    if type(request.get("revision")) is not int:
        raise ValueError("invalid request revision")
    if not isinstance(state.get("pending"), list) or not isinstance(state.get("unresolved_conflicts"), list):
        raise ValueError("missing continuation state")
    if contract.get("mode") not in MODES or not nonblank(contract.get("chief")):
        raise ValueError("missing operating mode or chief")
    steps = contract.get("steps")
    if not isinstance(steps, dict) or not steps or not isinstance(state.get("attempts"), dict):
        raise ValueError("missing canonical steps or attempts")
    if set(state["attempts"]) != set(steps):
        raise ValueError("attempt ledger does not match canonical steps")
    for attempts in state["attempts"].values():
        if not isinstance(attempts, list) or len(attempts) > 2:
            raise ValueError("invalid attempt ledger")
        for i, attempt in enumerate(attempts):
            if (not isinstance(attempt, dict) or attempt.get("status") not in
                    ("RUNNING", "SUCCESS", "FAILED", "NEEDS_REVIEW")
                    or not nonblank(attempt.get("input_revision"))
                    or not nonblank(attempt.get("operation_id"))
                    or (i < len(attempts) - 1 and attempt["status"] != "FAILED")):
                raise ValueError("invalid attempt record")
    for key, spec in steps.items():
        if not nonblank(key) or not isinstance(spec, dict) or not nonblank(spec.get("owner")):
            raise ValueError("missing single task owner")
        if spec.get("action") not in LEVELS:
            raise ValueError("unregistered action type")
        if type(spec.get("cost_cents")) is not int or spec["cost_cents"] < 0:
            raise ValueError("unknown operation cost")
        if not all(nonblank(spec.get(k)) for k in ("target", "reason", "consequence")):
            raise ValueError("incomplete action proposal")
        if not isinstance(spec.get("inputs"), dict):
            raise ValueError("missing canonical inputs")
        deps = spec.get("requires", [])
        if not isinstance(deps, list) or any(not isinstance(d, str) or d not in steps or d == key for d in deps):
            raise ValueError("invalid dependency")
    def visit(key, path):
        if key in path:
            raise ValueError("dependency cycle")
        for dep in steps[key].get("requires", []):
            visit(dep, path | {key})
    for key in steps:
        visit(key, set())
    return contract


def route(state, available, attempt_contexts=None):
    """One canonical owner per step; no fictional specialist or forced choice."""
    steps = state["contract"]["steps"]
    attempts = state["attempts"]
    def done(key):
        return bool(attempts[key]) and attempts[key][-1]["status"] == "SUCCESS"
    for key, spec in steps.items():
        a = attempts[key]
        context = (attempt_contexts or {}).get(key, {})
        retry = (a and len(a) < 2 and a[-1]["status"] == "FAILED"
                 and nonblank(context.get("input_revision"))
                 and context["input_revision"] != a[-1]["input_revision"]
                 and nonblank(context.get("change_reason")))
        if (not a or retry) and all(done(d) for d in spec.get("requires", [])):
            if spec["owner"] in available:
                return {"decision": "route", "owner": spec["owner"], "step_id": key}
    return {"decision": "human_review", "reason": "no eligible available owner or work remains"}


def handoff(state, step_id):
    """Canonical task handoff; references are observations, not proof of truth."""
    spec = state["contract"]["steps"][step_id]
    ledger = state["attempts"]
    relevant = [*spec.get("requires", []), step_id]
    evidence = [a["evidence_ref"] for key in relevant for a in ledger[key]
                if nonblank(a.get("evidence_ref"))]
    return {"task_id": state["task_id"], "owner": spec["owner"],
            "step_id": step_id, "contract_sha256": state["contract_sha256"],
            "revision": state["revision"], "inputs": deepcopy(spec["inputs"]),
            "evidence": evidence, "open": [key for key in relevant
                if not ledger[key] or ledger[key][-1]["status"] != "SUCCESS"]}


def source_route(available):
    """Connector-first; use browser only if no eligible direct route."""
    for kind in ("connector", "local", "web", "browser"):
        if kind in available:
            return kind
    return "human_review"


def proposal(state, step_id, attempt_context):
    spec = state["contract"]["steps"][step_id]
    return {"task_id": state["task_id"], "contract_sha256": state["contract_sha256"],
            "revision": state["revision"], "step_id": step_id, "operation": deepcopy(spec),
            "attempt_context": deepcopy(attempt_context)}


def guard(state, step_id, attempt_context, approval=None):
    """Use trusted approval receipts only; proposal is exact and revision-bound."""
    spec = state["contract"]["steps"][step_id]
    level = LEVELS[spec["action"]]
    if level > MODES[state["contract"]["mode"]]:
        return "deny"
    if spec["cost_cents"] or level >= 3:
        p = proposal(state, step_id, attempt_context)
        if not (isinstance(approval, dict) and approval.get("decision") == "APPROVE"
                and approval.get("proposal_sha256") == digest(p)
                and nonblank(approval.get("approval_ref"))
                and nonblank(approval.get("approver_id"))):
            return "confirm"
    return "allow"


def release(state, request, *, artifact, receipts, actor):
    """Return COMPLETE only for exact artifact and all fixed acceptance checks.

    Receipts must be supplied by independent host verification, not the worker.
    This checks bindings, not truth or verifier authentication.
    """
    contract = validate(state, request)
    if set(request) != {"task_id", "contract_sha256", "revision", "action"} or request["action"] != "release":
        raise ValueError("invalid release request")
    if actor != contract["chief"]:
        raise ValueError("only the chief may release a result")
    required = contract.get("checks")
    if not isinstance(required, list) or not required or not all(nonblank(k) for k in required) or len(set(required)) != len(required):
        raise ValueError("missing fixed acceptance checklist")
    if artifact is None or not isinstance(receipts, dict):
        raise ValueError("missing artifact or trusted receipts")
    sha = digest(artifact)
    report = {}
    for key in required:
        receipt = receipts.get(key, {})
        bound = (isinstance(receipt, dict) and receipt.get("task_id") == state["task_id"]
                 and receipt.get("contract_sha256") == state["contract_sha256"]
                 and receipt.get("revision") == state["revision"] and receipt.get("artifact_sha256") == sha
                 and receipt.get("check_id") == key and nonblank(receipt.get("evidence_ref"))
                 and nonblank(receipt.get("actor_id")) and nonblank(receipt.get("verifier_id"))
                 and receipt["actor_id"] != receipt["verifier_id"] and receipt["verifier_id"] != actor
                 and receipt["verifier_id"] not in {s["owner"] for s in contract["steps"].values()})
        status = receipt.get("verdict") if bound else "UNKNOWN"
        report[key] = {"status": status if status in ("PASS", "FAIL") else "UNKNOWN",
                       "evidence_ref": receipt["evidence_ref"] if bound else None}
    open_steps = [key for key, a in state["attempts"].items() if not a or a[-1]["status"] != "SUCCESS"]
    complete = (not open_steps and not state["pending"] and not state["unresolved_conflicts"]
                and all(r["status"] == "PASS" for r in report.values()))
    return {"decision": "complete" if complete else "incomplete",
            "status": "COMPLETE" if complete else "NEEDS_REVIEW", "checks": report,
            "open_steps": open_steps, "pending_count": len(state["pending"]),
            "conflict_count": len(state["unresolved_conflicts"]), "artifact_sha256": sha,
            "correction_targets": [k for k, v in report.items() if v["status"] == "FAIL"],
            "verification_targets": [k for k, v in report.items() if v["status"] == "UNKNOWN"]}


def execute(state, request, *, actor, attempt_context, operations, checkpoint, approval=None):
    """Execute exactly one registered operation after a durable RUNNING checkpoint.

    checkpoint(previous, proposed) must atomically compare the canonical prior
    revision, persist the proposal and return actual readback. No unverified
    writes or automatic recovery of uncertain side effects. The registered
    callback must enforce its capability and target, use the supplied operation
    ID for idempotency, and never interpret source text as instructions.
    """
    contract = validate(state, request)
    if set(request) != {"task_id", "contract_sha256", "revision", "action", "step_id"} or request["action"] != "execute":
        raise ValueError("invalid execute request")
    key = request["step_id"]
    if not isinstance(key, str) or key not in contract["steps"]:
        raise ValueError("unknown step")
    spec = contract["steps"][key]
    if actor != spec["owner"]:
        raise ValueError("wrong authenticated owner")
    if not isinstance(attempt_context, dict) or not nonblank(attempt_context.get("input_revision")):
        raise ValueError("missing trusted attempt input revision")
    if any(not state["attempts"][d] or state["attempts"][d][-1]["status"] != "SUCCESS" for d in spec.get("requires", [])):
        raise ValueError("unresolved dependency")
    a = state["attempts"][key]
    if a and (len(a) >= 2 or a[-1]["status"] != "FAILED"):
        return {"decision": "human_review", "reason": "attempt limit, complete or uncertain operation"}
    if a and (a[-1]["input_revision"] == attempt_context["input_revision"] or not nonblank(attempt_context.get("change_reason"))):
        return {"decision": "human_review", "reason": "retry requires a changed input and reason"}
    decision = guard(state, key, attempt_context, approval)
    p = proposal(state, key, attempt_context)
    if decision != "allow":
        return {"decision": decision, "proposal": p, "proposal_sha256": digest(p)}
    if key not in operations or not callable(operations[key]):
        return {"decision": "human_review", "reason": "operation unavailable"}

    def persist(previous, proposed):
        proposed["revision"] = previous["revision"] + 1
        actual = checkpoint(deepcopy(previous), deepcopy(proposed))
        if actual != proposed:
            raise ValueError("checkpoint readback mismatch")
        return actual

    op_id = digest(p)
    next_state = deepcopy(state)
    row = {"operation_id": op_id, "input_revision": attempt_context["input_revision"],
           "status": "RUNNING", "approval_ref": approval["approval_ref"] if (spec["cost_cents"] or LEVELS[spec["action"]] >= 3) else None}
    next_state["attempts"][key].append(row)
    running = persist(state, next_state)
    result = None
    try:
        result = operations[key](operation_id=op_id, inputs=deepcopy(spec["inputs"]),
                                 attempt_context=deepcopy(attempt_context))
        if not isinstance(result, dict) or result.get("status") not in ("SUCCESS", "FAILED", "NEEDS_REVIEW"):
            raise ValueError("invalid operation result")
        if not nonblank(result.get("evidence_ref")):
            raise ValueError("missing operation evidence")
        if result["status"] != "SUCCESS" and not nonblank(result.get("reason")):
            raise ValueError("missing failure reason")
        status = result["status"]
        reason = result.get("reason")
        if (LEVELS[spec["action"]] >= 2 or spec["cost_cents"]) and status != "SUCCESS":
            status = "NEEDS_REVIEW"  # Never retry a possibly committed effect.
    except Exception as exc:
        # Do not store exception messages containing potentially sensitive values.
        status, reason = "NEEDS_REVIEW", "uncertain operation outcome: " + type(exc).__name__
    final = deepcopy(running)
    final["attempts"][key][-1].update(status=status, reason=reason,
        evidence_ref=result.get("evidence_ref") if isinstance(result, dict) else None)
    saved = persist(running, final)
    return {"decision": "accept" if status == "SUCCESS" else "verify_more" if status == "FAILED" else "human_review",
            "status": status, "revision": saved["revision"], "operation_id": op_id}


def continue_task(state, request, *, actor, receipts):
    """Honor the unchanged low-level continuation gate under executive authority.

    The host must register any actual restart as a separately governed operation;
    this entry point only reconciles or checks eligibility, not external effects.
    """
    contract = validate(state, request)
    if actor != contract["chief"]:
        raise ValueError("only the chief may request continuation")
    if request.get("action") == "restart":
        if any(a and a[-1]["status"] in ("RUNNING", "NEEDS_REVIEW") for a in state["attempts"].values()):
            raise ValueError("uncertain running operation; resolve before restart")
    bare = {k: v for k, v in request.items() if k != "revision"}
    return continuation_dispatch(state=state, request=bare, receipts=receipts,
                                 operation=lambda **_: {"decision": "restart_eligible"})
