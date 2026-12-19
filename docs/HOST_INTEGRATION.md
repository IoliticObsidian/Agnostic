# Execution host integration

The existing continuation guard is called by `scripts/continuation_host.py:dispatch`.
Use this adapter as the host-controlled entry point for resumption/restart. The model
may propose an action, but must not supply the canonical state, receipts, or executable
callback. The callback is invoked only after the exact task and contract match and the
guard verifies all pending dispositions against independently maintained receipts.
A resume action reconciles the queue without invoking the restart operation.

The caller must protect canonical state and receipt storage, serialize updates,
independently verify evidence, implement idempotent side effects, and ensure the
underlying operation cannot bypass dispatch. Domain-specific release tests remain
mandatory. This is not a general output filter or proof of semantic correctness.

Native ChatGPT ordinary chat has no documented mandatory lifecycle hook for this
adapter. A personal plugin backed by a private ChatGPT Site could expose equivalent
host-owned operations; the Site runtime, persistence, authentication, and integration
must actually be implemented and tested. A plugin call can still be omitted by ordinary
chat, so use explicit plugin invocation for governed actions and do not describe the
plugin as account-wide interception. Codex desktop supports trusted lifecycle hooks,
but is a different execution surface; installation is not assumed. An external
application that owns all entry points and output release is required for hard
enforcement across all conversations routed through it.

No private project records, account information, real receipts or credentials belong
in this public repository. Tests use synthetic inputs. No recurring schedule, paid API,
hosting deployment, native plugin install, or change to global account settings is
performed by this commit.

The [executive gate](EXECUTIVE_GATE.md) is an additional review candidate for host-owned routing, step execution, scoped approvals and final result release. New host integrations should route governed work through that boundary and keep low-level continuation dispatch inaccessible to workers. Existing continuation callers remain compatible. The new gate is not deployed.
