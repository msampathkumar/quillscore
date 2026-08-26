# Security Policy

## Reporting a vulnerability

Please report security vulnerabilities **privately** — do not open a public issue
for a security problem.

Use GitHub's **[Private Vulnerability Reporting](https://github.com/msampathkumar/quillscore/security/advisories/new)**
(the "Report a vulnerability" button under the repository's **Security** tab).
This creates a private advisory visible only to the maintainers.

We aim to acknowledge a report within a few days and will keep you updated as we
investigate and fix.

## Supported versions

quillscore is pre-1.0; security fixes are made against the latest released
version. Please upgrade to the latest version before reporting.

## Security posture

quillscore is designed to be safe to run on your own content:

- The **deterministic core is offline** — it makes no network calls and sends no
  telemetry. This is enforced by a test (`tests/test_offline_no_egress.py`).
- The base install is **pure-Python** with a small dependency set.
- quillscore **does not execute** the content it analyzes, and never edits your
  files unless you explicitly opt in.
- **No secrets** are read from or written to config; optional model credentials
  (for future AI features) come only from your environment.

Optional features that reach the network (planned single-URL input and AI passes)
are opt-in extras and are never part of the offline core.
