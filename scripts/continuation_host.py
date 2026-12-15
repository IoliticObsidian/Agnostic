#!/usr/bin/env python3
"""Host boundary for the existing continuation guard.

Only a trusted execution host may supply canonical state, verified receipts and
the operation callback. An agent supplies a requested action and incoming
observations, never the trusted state or a verification register.
"""
from scripts.resume_guard import authorize_restart, digest, reconcile

def dispatch(*, state, receipts, request, operation):
    """Dispatch only through this boundary; do not expose the callback directly.

    The caller owns durable storage, authentication, semantic verification and
    atomic side-effect execution. This adapter neither creates receipts nor
    attests to their origin.
    """
    if not isinstance(state, dict) or not isinstance(state.get("contract"), dict):
        raise ValueError("missing canonical host state")
    task_id = state.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("missing canonical task identity")
    contract_sha = digest(state["contract"])
    if state.get("contract_sha256") != contract_sha:
        raise ValueError("canonical contract mismatch")
    if not isinstance(state.get("pending"), list):
        raise ValueError("missing pending queue")
    if not isinstance(request, dict) or request.get("task_id") != task_id:
        raise ValueError("wrong task")
    if request.get("contract_sha256") != contract_sha:
        raise ValueError("scope change or stale contract")
    if set(request) - {"task_id", "contract_sha256", "action", "incoming", "dispositions"}:
        raise ValueError("unexpected request field")
    action = request.get("action")
    if action == "resume":
        if "dispositions" in request:
            raise ValueError("resume does not authorize disposition changes")
        return {"action": "resume", **reconcile(state["pending"], request.get("incoming", []))}
    if action != "restart":
        raise ValueError("unsupported action")
    if request.get("incoming"):
        raise ValueError("reconcile new observations before restart")
    if state.get("unresolved_conflicts"):
        raise ValueError("unresolved observation conflicts")
    authorize_restart(state["pending"], request.get("dispositions", {}),
                      task_id=task_id, contract_sha256=contract_sha,
                      verified_receipts=receipts)
    return operation(task_id=task_id, contract_sha256=contract_sha)
