# IOLITE controlled execution — deployment handoff

Status: executable continuation boundary verified in synthetic regression; hosted runtime NOT DEPLOYED. No account-wide interception.

Reuse the existing Agnostic source at commit 47230c25a18a7dbd17f42abfbdab0aa55379f67e. Do not rebuild the guard or replace project-specific controllers.

Evidence: https://github.com/IoliticObsidian/Agnostic/actions/runs/49447806763/job/152213402475 — 17 resume-guard tests and 12 host-boundary tests passed, including 61 unresolved synthetic records, forbidden agent-supplied receipts, scope drift, conflicting observations, and successful authorized dispatch. This is not a live ChatGPT integration test.

## Supported deployment route

Open ChatGPT on the web or desktop app. Select Sites (or Work if required by the available UI). Build one private Site with an MCP server; use the existing guard and host boundary as the behavioral reference. See https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites and https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites. Sites publication provisions its canonical plugin; do not create a duplicate archive plugin. Account eligibility and usage limits apply.

## Implementation requirements

- Keep the Site private (Just me); authenticate every request and isolate task state by owner and project. No private records, task receipts, secrets, or access tokens in this public repository.
- Use existing canonical project state as authority. The Site may store revision IDs, opaque task and work-unit IDs, state digests, validation receipts and minimal private execution checkpoints. Do not migrate or duplicate underlying project records unnecessarily.
- Expose read-only status/resume selection, bounded reconciliation of observations, and protected operation dispatch. Lock scope and current contract digest before dispatch. Use durable transactions and compare-and-swap revisions, stable operation IDs, conflict preservation and idempotent writes. A model may propose evidence; only a separately authenticated verifier or deterministic host check can mint trusted receipts. Evidence-reference existence is insufficient. Do not grant an agent a write endpoint for trusted receipt status.
- Port the existing guard to the supported Site runtime if direct Python execution is unavailable. Prove behavioral parity with all 29 existing regression cases. Do not silently loosen the rules to make the port pass.
- For release, require the existing domain-specific controller's actual acceptance and canonical readback, not merely a restart permission or green host test. Maintain work-unit progress across sessions; no blind restart or unrelated paid discovery.
- No model API keys, paid providers, autonomous external submissions or schedules without separate approval. Retain existing project policies.

## Deployment acceptance (not yet tested)

1. Site tool discovery and authenticated ownership.
2. Create synthetic task with 61 pending IDs; close/reopen across two separate chats; recover exact same IDs without duplicates.
3. Reject restart with missing dispositions, fabricated or stale receipts, changed scope, wrong task, conflicts, or unauthorized identities; verify zero underlying action invocations.
4. Preserve both conflicting observations; reject stale concurrent state writes.
5. Verify legitimate completion and restart exactly once, including repeat request and restart/reconnect persistence.
6. Verify project-specific release gate and readback before reporting completed work.
7. Test actual plugin selection and tool execution in the user's intended ChatGPT surface. Record failures, corrections and retest results.
8. No global-chat claim: ordinary conversations can omit plugin calls. Hard enforcement applies only inside controlled operations; custom instructions and project instructions are advisory routing layers. For mandatory interception of every routed message, an execution host must own the entire conversation and release path. Do not claim native support where absent.

No additional frameworks required for this handoff. Do not substitute a skills-only plugin for server deployment or enable another paid service merely to remove this blocker.
