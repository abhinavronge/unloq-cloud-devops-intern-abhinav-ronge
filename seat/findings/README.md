# Option B: security findings

For Part 4 of the brief, if you choose Option B.

## Your task

The six files here are findings from GuardDuty and Amazon Inspector, exported on 2026-11-16 and trimmed. In `TRIAGE.md` at the root of the repo, cover each finding:

- what it means
- whether it's a real problem
- its priority
- your first action
- what you'd check before acting
- who you'd tell

Then write a one-page runbook for the finding you expect to recur most often.

IDs, account numbers, IP addresses, domains and CVEs are made up.

## What's in the account

Account `111122223333`, region `eu-west-2`.

| Resource | What it is | Owner |
| --- | --- | --- |
| EC2 instance `i-0de5c7a1b9f3e2d40` (`dev-box`) | Shared developer instance for trying out changes. SSH is open to the internet so the team can reach it from home. Its role has `PowerUserAccess`. | Platform team |
| ECS service `shelf-api` | The production API, public behind CloudFront. Runs image `shelf-api:1.4.2`. | Platform team |
| ECR repository `shelf-api` | Images from `0.9.0` to `1.4.2`. Only `1.4.2` is running. | Platform team |
| Root user | Kept for emergencies and billing. The CTO holds the credentials. | CTO |

Office and VPN traffic leaves from `198.51.100.200`.
