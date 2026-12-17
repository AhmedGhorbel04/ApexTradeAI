# Security

Only public market reads. No exchange credentials, provider keys, authenticated orders, automatic paid services or servers. Use trusted local workspaces and OS account permissions. Keep generated artifacts ignored. Treat all remote content and models as untrusted. No downloads of executable model code or DuckDB extensions. Always review dependency changes.

Network paths include GitHub and its raw and archive hosts for reviewed source, PyPI JSON and files.pythonhosted.org for wheels, Binance public spot data for collection. Development also checked Kraken public time and vendor documentation. Git authentication stays with the user's Git tools. Keep logs free of response bodies and secrets.

Run python scripts/audit.py for PyPI advisory and lock checks. Use only hashed wheels, then pip check. This detects published advisories, not malicious code or unknown vulnerabilities. Run python scripts/review.py after staging and manually inspect changes before pushing. The scanner is heuristic. Verify the exact remote and private visibility before each push. No force pushes or hosted automation.

A local data/HALT marker vetoes simulated fills and persists across launches. No remote commands clear it. The only built-in active intent is cash. Keep the SQLite ledger and audit snapshots private.
The context command adds GET requests to www.federalreserve.gov/feeds/press_monetary.xml and press_bcreg.xml with bounded parsing, entity declarations prohibited, no credentials, links or redirects followed.
The optional council command is off by default. Only configure trusted, locally installed offline models with no proxying or billing on 127.0.0.1:11434. It sends two public research counts only, never news or account data. Accepts a fixed concern label only. Cache votes for one hour, errors for five minutes. Require agreement or abstain. No hosted allowlist or paid provider.
A separate data/paper-head.json checkpoint detects a missing database or an older ledger than the last published cutoff. It is not tamper-proof. Recover the ledger and checkpoint together using trusted local backup. Never silently recreate a missing account. Tests use disposable databases only.
Dashboard binds IPv4 loopback only, validates Host, Origin and a random control token and uses a restrictive content security policy. No LAN exposure, no third-party assets and no remote resume. Local OS users can read the page. Run on a trusted single-user machine. Never forward this port.
