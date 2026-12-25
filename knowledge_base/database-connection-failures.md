# Runbook: Database connection failures (PostgreSQL)

## Symptoms
API returns HTTP 500. Logs show "connection refused", "too many clients already" or pool timeouts.

## Checks (read-only)
- `pg_isready -h <host> -p 5432` shows whether the server accepts connections.
- `SELECT count(*), state FROM pg_stat_activity GROUP BY state;` shows connection usage.
- `SHOW max_connections;` shows the limit.

## Likely causes and fixes
- Pool exhaustion: many "idle in transaction" sessions. Fix code that does not close sessions.
- Server down: check the PostgreSQL service logs and disk space.
- Wrong credentials after a change: compare the application's environment settings.

## Risky actions (need approval)
Restarting PostgreSQL or terminating backends drops active work.
