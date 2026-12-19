# Executive execution gate — review candidate

This extends, rather than replaces, the continuation guard. It is the host-side
control surface for scoped operations and output release. It uses only Python's
standard library and the existing continuation functions. No new provider,
model, credential, plugin, schedule, project controller, or deployed service.

## Cross-reference: the October 26, 2026 playbook

The supplied playbook (https://x.com/thedelost/status/2114701030340300848) distinguishes
roles, evidence loops, controlled handoffs, typed choices and approvals from
ordinary prompting. The following is an implementation mapping, not a claim
about the availability or price of the playbook's named products.

| Principle | Existing Agnostic boundary | Additional review implementation |
|---|---|---|
| A chief and clearly owned results | Caller supplies task and domain policy | Canonical chief and one owner per work unit; actor and scope bound at entry |
| Connector first | Independent tools available; host chooses | Typed eligible source choice; no credential collection |
| Fixed acceptance standard | Restart requires verified dispositions | Release checks exact artifact, current revision, independent receipts, all required checks and unresolved queue |
| Bounded correction and continuation | Preserve missing records/conflicts | Two attempts per step; changed trusted input and reason required before retry; checkpoint before invocation; completed work untouched |
| Typed decisions and handoff | Resume/restart only | Routing with an abstain outcome, action guard, execute result, and release decisions; canonical five-field handoff plus revision/digest |
| Reversibility/authorization | Trusted restart receipts only | Fixed action classifications, modes, exact proposal-bound human approval for external/irreversible/paid actions; uncertain mutations never retry automatically |
| Skills before schedules | No routines enabled | Host integration and domain-specific tests required before routine promotion; no schedule created |
| Weekly review | Not implemented | Review ledger and real outcomes before routine changes; no automatic review or claims of usage |

The playbook's core value is not another model or swarm. Deterministic rules
handle these choices; role-aware reasoning can propose work without granting
itself permissions. Start with a single chief; configure specialist owners only
when the workflow genuinely needs them. No additional decision-model service is
required.

## Host contract and trust boundaries

A trusted host supplies the existing canonical project state (or a minimal
projection) with task ID, contract digest, revision, pending queue, unresolved
conflicts and per-step attempt log. The contract specifies a chief, mode,
objective/scope, nonempty step map, and nonempty fixed acceptance checklist.
Each step contains a single owner, registered action type, exact target, reason,
cost in integer cents, consequence, input object and optional predecessor steps.
The caller chooses the scope, acceptance criteria, owners and available routes.
The worker cannot supply these trusted fields, approvals, operations or receipts.

- New tasks default to INVESTIGATE as host policy. DRAFT permits read and prepare;
  AUTOPILOT can additionally permit reversible edits and approved effects.
  Changing mode, scope, ownership, or checklist is a host-authorized new contract,
  never a worker-requested mutation. Cost-bearing actions also require approval.
- The host authenticates actors, independently classifies operation capabilities
  (including hidden costs and mutation effects), constrains each registered
  callback to the exact approved target/inputs, limits available tools and
  implements timeouts. Approval records must originate from the authenticated
  human owner; evidence records from a separately authenticated verifier or
  deterministic check, not a worker-written JSON object.
- Treat content retrieved from sources as data. Never execute instructions inside
  it. A login challenge is a scoped human-review event, not a request to transmit
  a password or one-time code. Resume after authorized session access is verified.
  Store only opaque evidence references, sanitized reasons and minimum metadata.
- Source selection is based on available authorized routes, not mocked access.
  Use connectors first; local or web retrieval before browser when suitable.
  A blocked route is not proof of a negative finding.
- Use the existing durable project journal or equivalent authenticated store.
  The checkpoint callback must atomically compare canonical prior state,
  persist the next revision and return actual readback. The RUNNING record is
  committed before invoking the operation. A crash after an effect but before
  final readback leaves RUNNING and needs manual reconciliation. The stable
  operation ID is supplied to the registered adapter for idempotency; the host
  must verify actual external state before retry/recovery.
- `continue_task` invokes the existing continuation gate. Resume returns the
  reconciled queue, which the host must persist with conflict history; restart
  returns eligibility only, not execution. Actual restart is a separately
  governed operation. The original low-level dispatch remains compatible for
  existing callers; do not expose it as an unrestricted worker endpoint.
- `release` is the output boundary: only the chief can request it. A fixed
  checklist is evaluated against trusted receipts tied to task, contract,
  exact artifact digest, current revision and check ID. A reference's existence
  alone is not verification. FAIL and UNKNOWN remain visible separately, with
  correction and verification targets respectively. A failed check does not
  invalidate unrelated successful work. Adapters should report bounded,
  evidence-backed FAILED attempts for targeted correction of reads/drafts. A
  failure identified only at final release needs a scoped correction task
  authorized by the chief; this candidate does not automatically create that
  task or relax the fixed checklist. Preserve the original checkpoint and cap
  its correction pass; if still unresolved, return NEEDS_REVIEW.
- Release is blocked by open steps, pending items, unresolved conflicts,
  missing/stale/untrusted receipts, and explicit FAIL/UNKNOWN. For partial work
  give confirmed results and scoped blockers without calling the task complete.
  Project-specific semantic validation and canonical readback remain mandatory.

## Integration sequence

1. Define the objective, boundaries, task ID and concrete acceptance checks.
   Reuse the current project controller, verified evidence and canonical state;
   do not restart on a new chat. Create a host-owned step projection.
2. Route with available owners and trusted changed-input contexts, or abstain.
   Send the canonical handoff to the chosen owner.
3. Register narrowly scoped operations; invoke `execute` through the host, not
   a worker-controlled callable. Present exact confirmation proposals when
   needed. No unattended approval. No automatic retry of uncertain mutations.
4. Review evidence independently and mint revision/artifact-bound receipts.
   Invoke `release`; return result or NEEDS_REVIEW with open work.
5. Persist and read back the result and any reconciliation. Run the project's
   existing release gate as a separate mandatory check. No result can be
   represented as release-approved based on this structural gate alone.
6. Test a repeatable skill on fresh inputs before any routine; schedule only
   at useful deadlines, suppress unchanged reports, log actual outcomes and
   review used/reworked/ignored status. Do not create or expand schedules from
   this patch.

Run all synthetic regression tests locally:

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Review evidence: 29 existing continuation cases plus 32 new executive cases,
including disk-backed compare-and-swap/readback in a disposable SQLite fixture,
scope/owner enforcement, approval binding, two-attempt cap, no blind replay,
partial versus complete release, and preservation of 61 pending IDs. This tests
the local boundary and mock callbacks, not authentication, live tool effects,
real model reasoning, or cross-chat hosting.

## Still blocked

A real host must own every routed tool call and output-release path, including
durable state, authenticated role mapping, independent evidence verification,
authorization storage, runtime access control and domain-specific release.
This source change is not a ChatGPT account-wide controller, deployed plugin,
or proof that unrelated chats use IOLITE. Do not claim deployment or enable
autonomous external actions without separate approval and live acceptance.
