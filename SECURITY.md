# Security

Only public market reads. No exchange credentials, provider keys, authenticated orders or paid services. The optional local dashboard and council are described below. Use trusted local workspaces and OS account permissions. Treat remote content as untrusted. No downloads of executable model code or DuckDB extensions. Always review dependency changes.

Network paths include GitHub and its raw and archive hosts for reviewed source, PyPI JSON and files.pythonhosted.org for wheels, Binance public spot data for collection. Development also checked Kraken public time and vendor documentation. Git authentication stays with the user's Git tools. Keep logs free of response bodies and secrets.

Run python scripts/audit.py for PyPI advisory and lock checks. Use only hashed wheels, then pip check. This detects published advisories, not malicious code or unknown vulnerabilities. Run python scripts/review.py after staging and manually inspect changes before pushing. The scanner is heuristic. Verify the exact remote and private visibility before each push. No force pushes or hosted automation.

A local data/HALT marker vetoes simulated fills and persists across launches. No remote commands clear it. The only built-in active intent is cash. Keep the SQLite ledger and audit snapshots private.
The context command adds GET requests to www.federalreserve.gov/feeds/press_monetary.xml and press_bcreg.xml with bounded parsing, entity declarations prohibited, no credentials, links or redirects followed.
The optional council command is off by default. Only configure trusted, locally installed offline models with no proxying or billing on 127.0.0.1:11434. It sends two public research counts only, never news or account data. Accepts a fixed concern label only. Cache votes for one hour, errors for five minutes. Require agreement or abstain. No hosted allowlist or paid provider.
A separate data/paper-head.json checkpoint detects a missing database or an older ledger than the last published cutoff. It is not tamper-proof. Recover the ledger and checkpoint together using trusted local backup. Never silently recreate a missing account. Tests use disposable databases only.
Dashboard binds IPv4 loopback only, validates Host, Origin and a random control token and uses a restrictive content security policy. No LAN exposure, no third-party assets and no remote resume. Local OS users can read the page. Run on a trusted single-user machine. Never forward this port.
Keep local snapshot directories private. After corruption, halt and stop the writer. Preserve damaged files for diagnosis. Verify a copy with apex.recovery.verify, compare its cutoff to paper-head.json, and reconcile any missing later decisions before a deliberate restore. Never automatically overwrite a ledger or clear a loss latch. Local snapshots do not protect against drive loss.

Paper cycle fingerprints cover exact stored state, UTC cutoff and audit text. SQLite commits them alongside new rows. The writer checks the latest row and the published anchor before reuse. The observer checks all versioned rows and enforces zero fills independently. Legacy rows have accounting and policy checks only. These are local corruption detectors. An attacker with write access could replace both data and checksums. Keep trusted external backups separate.

Supervisors spawn fixed project modules with the same interpreter, no shell and no privileged commands. They retry unexpected exits only. A stalled process is not forcibly killed. An operator must investigate persistent faults and decide when to clear an emergency halt.

The scheduled task uses the current interactive token, limited run level, fixed local script and no stored password. Python starts in isolated mode. Task Scheduler triggers every two minutes and ignores duplicate instances. Watchdog launches are limited to three per role per half hour. Child supervisors retain their own retry budget and independent ledger preflight. Do not clear HALT or override an occupied lock to recover.

Read the [Microsoft task registration reference](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/schtasks-create) for interactive limited tasks. Observed the ApexTradeAI registration with an interactive token and IgnoreNew instance policy. Static inventory checks reject certain unsafe call names and direct dependencies and require the empty approval set. These checks are intentionally narrow. They do not prove absence of arbitrary code paths or replace code review.

Optional spot aggregate reads use CCXT public GET for two fixed pairs, seven bounded page calls per pair per minute plus connector retries. Keep Parquet and integrity receipts local. A digest detects accidental modification, not a hostile local user able to rewrite both files. No scheduled calls or trading permissions.

H1 reads only the three fixed public ticker symbols. Stop the sample burst on any transport or schema error and keep the failure. Do not replace missing sealed samples. The report cannot authorize a paper order.

`python -m apex.venues` has a bounded pilot of two credential-free HTTPS reads from api.kraken.com/0/public/OHLC. Allow at least 1.1 seconds between calls per [Kraken rate guidance](https://support.kraken.com/articles/206548367-what-are-the-api-rate-limits-). Requests use fixed symbols, a ten second timeout, and fail closed on an unexpected schema. Preserve failures. Subsequent invocations check retained evidence offline.

Storage admission always rechecks the managed namespaces and free volume space. Nested symlinks and Windows reparse points cause refusal. The operating user is trusted, and a concurrent filesystem change is still possible between inspection and use.

The observer schedules one short-lived local child per UTC hour after its audit. Limit duration to 45 seconds and deny redirects, account credentials, environment proxies, compressed responses and payloads over 64 KiB. Four fixed GETs cover api.alternative.me/fng/, /v2/global/, /v2/ticker/1/ and blockstream.info/api/blocks. Store only validated fields and exception class names in data/public-context. Reservations prevent repeated downloads within a failed hour. Missing observations stay missing. Use data/DISABLE-CONTEXT for opt-out.

ApexTradeAIResearch is an interactive, limited Windows task. No administrator rights or credentials. It reads local data, never chooses commands from a receipt and does not require network access. Hashes detect accidental changes, not malicious changes by an account with local write privileges. Keep the checkout and project interpreter under the trusted user's control. Sleep, battery policy and sign-out can suspend scheduling.
