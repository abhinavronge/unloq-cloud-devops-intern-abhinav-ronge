# Option A: EBS clean-up

For Part 4 of the brief, if you choose Option A.

## Your task

Write a Python (boto3) or Bash tool that:

- reports unattached volumes older than 14 days and snapshots older than 90 days, with an estimated monthly cost (state your price assumption)
- can delete them, but only when asked: by default it does a dry run
- runs against the files below with no AWS access, and could also run against a real account

Add `RUNBOOK.md` in this folder covering when to run the tool, what to check before deleting, and how to undo a mistake. Put the tool and its tests here too.

## The data

| File | What it is |
| --- | --- |
| `volumes.json` | Output of `aws ec2 describe-volumes` for the account |
| `snapshots.json` | Output of `aws ec2 describe-snapshots --owner-ids self` for the account |

Both were exported from account `111122223333` in `eu-west-2` at **2026-11-16T09:00:00Z**. Treat that moment as "now" when you work out ages. IDs and the account number are made up.
