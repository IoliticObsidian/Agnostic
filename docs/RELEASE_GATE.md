# Production release gate

State: BLOCKED. All five source pins must match actual checkouts. Separate runtime environments are mandatory; the Python Playwright constraints differ.

Acceptance requires:
1. Successful source checkout, install, runtime and smoke results for every capability. No skipped tests reported as passed.
2. Lock all transitive dependencies and audit vulnerability and license status; pin build dependencies and CI action revisions. Review alpha runtime and published-package/source equivalence.
3. Exercise real retrieval, browser verification, monitor baseline/change/restart persistence, optional domain adapter and actual consumer evaluation with approved public sources. Fail closed on access errors, stale evidence, malformed data and absent identities. Synthetic tests alone are insufficient.
4. Validate bounded retries/timeouts, independent source checks, evidence provenance, no paid API usage, no private data leakage and no unauthorized side effects.
5. Confirm host configuration, durable state, least-privilege access, rollback, resource and cost bounds. A monitor must bind locally, use authentication when exposed, and preserve state; no public service is deployed by this repository.
6. Record test artifacts and independent challenge/correction/retest results. A consumer project owns its policy and release. Shared tooling never authorizes decisions or replaces canonical project storage.

No scheduled deployment or cost-bearing API configured. The current workflow only exercises synthetic fixtures; changedetection.io currently has a CLI version smoke check, not a functional monitor test. Runtime success remains unverified until actual CI evidence is read.
