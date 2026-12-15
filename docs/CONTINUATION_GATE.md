# Continuation and evidence contract

Use the existing resume guard before replacing a pending queue. Conflicting records remain pending; the incoming observation is retained separately for review. The guard does not automatically close, supersede or approve work.

`authorize_restart(pending, dispositions, task_id=..., contract_sha256=..., verified_receipts=...)` rejects missing, stale, wrong-task, wrong-contract, modified-record and modified-disposition receipts. The host supplies the canonical task, contract digest and independently maintained receipt register. Each receipt must be bound to the exact record and disposition and its evidence reference. It must be produced only after checking the underlying evidence. Different actor/verifier labels are not authentication; the host must enforce real separation and access control. Never trust a model-generated receipt as independent validation.

This is a breaking security change to the previous two-argument restart API: callers without a trusted receipt register now fail closed. Existing reconcile callers retain their pending queue but must process the new conflicts field. No private task data belongs in this public repository.

## Chat boundary

A normal chat cannot be forced to call this function by installing a plugin or adding a repository. Global custom instructions can direct recovery and continuation; external execution hosts must actually call this gate and own state transitions. Project-specific controllers remain authoritative for their domain. This gate does not independently prove compliance with every phase of a workflow, claim provenance, scope, or account-wide installation.

## Release

The regression workflow tests synthetic inputs, not real user chats. Runtime acceptance, host integration, real evidence verification, and live cross-chat acceptance are separate gates.
