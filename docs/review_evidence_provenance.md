# Open-source archival review provenance

Scope: preservation and authentication of administrative review evidence only. This does not authorize generated code execution, strategy activation, learning, deployment, or CoAgentics integration.

## Tool selection

Use Git, Python standard-library unittest and hashlib, and GnuPG. Do not implement custom cryptography or introduce a proprietary verification dependency. GitHub Actions is an optional hosted CI service, not an open-source service requirement. The two audit suites are executable locally with Python 3.12 or 3.13.

## Observed evidence at the review baseline

- Reviewed source: 31e1f2c6abbe757524e617b1174dbc7f09679c4f.
- Evidence record: 9e0c58de97baf8b772855793e8b16ecc951a0a1a.
- Both commits were reported by the GitHub commit API as unsigned (verification reason: unsigned).
- Run 47420528572 completed successfully against 9e0c58de97baf8b772855793e8b16ecc951a0a1a. All four administrative audit jobs concluded success. This observation is based on API job metadata, not test logs.
- No trusted reviewer signature has been supplied. Authentication and independent authorization remain outstanding.

## Portable local inspection

With a previously obtained trusted checkout, inspect commit identity and stored records using native Git rather than executing historical artifacts. For signed archival commits, Git provides `git verify-commit`. For unsigned historical commits, do not reinterpret content hashes as signatures and do not rewrite history.

The two existing local audit suites can be run independently of GitHub:

```sh
python -m unittest discover -s tests -p 'test_review_manifest.py' -v
python -m unittest discover -s tests -p 'test_review_registry.py' -v
```

These are administrative tests, not runtime acceptance tests.

## Independent authentication of an archival record

Prefer a detached OpenPGP signature over the exact archival review record bytes. A real reviewer must supply their own signature and independently establish the identity and fingerprint of the public key. Use GnuPG's existing detached-signature verification support; do not accept a key solely because it accompanies the evidence being reviewed. A valid signature authenticates the signed bytes relative to that key. It does not prove that observations are true, that the software is secure, or that generated execution is authorized.

Retain the original record and detached signature as separate objects; do not alter a historical record to add a signature or generate a surrogate reviewer identity. Unsigned, invalid, unknown-key, or otherwise unverified evidence remains explicitly unverified. No signature is generated or claimed in this revision. Do not place private signing keys or credentials in Git or CI.

## Local GnuPG / Git verification (this assignment)

Commands: `git verify-commit <sha>` using GnuPG 2.4.8.

Observed for `60bdfe23`, `baecd00`, `31e1f2c6`, and `9e0c58de`: **unsigned** (no signature material presented to GnuPG). Classification: `AUTHENTICATION_OUTSTANDING`. No substitute reviewer identity was generated. Private keys were not created or committed.

Raw log: `artifacts/review/tooling/git_gpg_verify.txt`.

## Disposition

Administrative CI at baseline `60bdfe23`: observed success (run 47422554760). Review evidence authenticity: not established. Full Phase 1A acceptance: withheld. Execution hold remains unchanged. No automatic recovery, deployment, or activation is permitted by this document.

References:
- Git verification documentation: https://git-scm.com/docs/git-verify-commit
- GnuPG operational commands: https://gnupg.org/documentation/manuals/gnupg/Operational-GPG-Commands.html
- GnuPG signature limitations: https://gnupg.org/faq/gnupg-faq.html
- GitHub job metadata: https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47420528572
