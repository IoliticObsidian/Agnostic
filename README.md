# Agnostic

Shared tooling, independent of application domain. The caller supplies scope, inputs and policy. Tools return evidence, not authorization or final decisions. No project-specific data, criteria, secrets or schedules belong here.

| Capability | Implementation | Runtime |
|---|---|---|
| Retrieval | Crawl4AI | isolated Python |
| Change monitoring | changedetection.io | isolated Python; dedicated durable datastore |
| Browser verification | Playwright MCP | isolated Node |
| Optional employment adapter | ATS Scrapers | isolated Python |
| Evaluation | Promptfoo | isolated Node |

## Use

On Linux with Git, Python 3.12, Node 24.15+ and npm:

```sh
git clone --recurse-submodules https://github.com/IoliticObsidian/Agnostic.git
cd Agnostic
python3 scripts/verify_sources.py
bash scripts/install.sh crawl4ai
bash scripts/smoke.sh crawl4ai
```

Repeat install and smoke for each tool name in `config/upstreams.lock.json`. Each installer creates a separate runtime. Browser dependencies may require OS packages. No paid provider credentials are required for these checks. Never pass private credentials to this public repository's CI.

## Release boundary

This is a **release candidate**, not a certified production deployment. Source commits are pinned; transitive Python dependencies and the published Promptfoo package require further lock/integrity review. Playwright MCP's pinned source depends on an alpha Playwright build; require a stable compatible release or explicit evidence-backed exception before production. The employment adapter must not turn updated timestamps into verified original posting dates. Access-denied, malformed or missing observations are unknown, never deletion or closure.

CI checks source integrity, installation and bounded synthetic smoke tests; passing those checks is not proof of live reliability, hardened deployment, or complete project integration. See [acceptance criteria](docs/RELEASE_GATE.md). No recurring checks, outbound notifications, automatic applications, paid APIs, or deployments are enabled.

For governed execution and release, see the [executive gate review candidate](docs/EXECUTIVE_GATE.md). It extends the existing continuation boundary without replacing project controllers.
