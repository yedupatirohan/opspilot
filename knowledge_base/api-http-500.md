# Runbook: API HTTP 500 errors

## First checks
- Find the first stack trace in the application logs, not the latest one.
- Compare the start time with the last deployment or configuration change.
- Call the health endpoint and check each dependency.

## Common causes
- Database or cache unreachable.
- Missing environment variable after a deployment.
- Unhandled exception on unexpected input.

## Recovery
Roll back the last deployment if errors started with it. A rollback needs approval.
