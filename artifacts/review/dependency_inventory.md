# Dependency and license inventory (administrative review)

**Method:** Inspect `pyproject.toml`, historical freezes, and pip-audit of declared runtime pins.  
**Tool:** pip-audit 2.10.0 against declared pins (pettingzoo 1.28.0, mpe2 1.2.0, numpy 2.5.5, gymnasium 1.4.0).  
**Result:** No known vulnerabilities found for that declared set.  
**Limitation:** Does not inventory transitive trees of optional evolve/verify extras or host venvs unless separately frozen.

| Package | Version (declared/pinned) | Purpose | Class | License (declared/upstream) | Necessary? |
|---------|---------------------------|---------|-------|-----------------------------|------------|
| pettingzoo | 1.28.0 | Multi-agent env API | runtime | MIT (upstream) | Yes (frozen stack) |
| mpe2 | 1.2.0 | `simple_tag` benchmark | runtime | MIT (upstream) | Yes |
| numpy | >=2,<3 (freeze 2.5.5) | Arrays | runtime | BSD | Yes |
| gymnasium | >=1.0 (freeze 1.4.0) | Env API peer | runtime | MIT | Yes |
| open-spiel | 2.0.2 optional | Verification only | optional | Apache-2.0 | Optional |
| magent2 | 0.3.5 optional | Deferred scale | optional | MIT | Deferred |
| openevolve | 0.4.1 optional | Evolution engine | optional | Apache-2.0 | Provisional |
| pytest | >=8 optional | Tests | development | MIT | Optional locally |
| ruff | 0.14.7 (review venv) | Lint | development | MIT | Review-only |
| bandit | 1.9.2 (review venv) | Sec lint | development | Apache-2.0 | Review-only |
| pip-audit | 2.10.0 (review venv) | Vuln scan | development | Apache-2.0 | Review-only |

**pyproject license field:** `Proprietary — internal development` (project packaging metadata). Open-source dependencies remain under their upstream licenses.

**Hosted services:** GitHub Actions is optional; administrative unittest suites run locally with CPython 3.12/3.13. No proprietary SaaS required for local verification.

**Unnecessary new frameworks:** None introduced. Audit helpers remain stdlib.
