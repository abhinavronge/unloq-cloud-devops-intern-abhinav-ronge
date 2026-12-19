# EBS Cleanup Automation Runbook

## 1. Purpose

This runbook describes how to identify and safely clean up unused Amazon EBS volumes and snapshots using `cleanup.py`.

The tool supports offline analysis using the supplied JSON exports and read-only inspection of a live AWS account. Deletion is disabled by default and requires an explicit confirmation.

## 2. When to Run

- Run periodically (for example, monthly) to identify potentially unused EBS volumes and old snapshots.
- Run after infrastructure decommissioning or environment cleanup.
- Review the generated report before considering any deletion.

## 3. Execution

### Offline report

```bash
python seat/automation/cleanup.py --source files
```

### Live AWS inspection

```bash
python seat/automation/cleanup.py --source aws --region eu-west-2
```

### Deletion mode

```bash
python seat/automation/cleanup.py --source aws --region eu-west-2 --delete
```

Deletion requires explicit confirmation. The operator must verify the AWS account and region before proceeding.

## 4. Pre-deletion Checks

Before approving deletion:

1. Verify the AWS account ID and region.
2. Confirm that the volume is unattached and not required by an application.
3. Check resource tags, ownership and retention requirements.
4. Verify that snapshots are not managed by AWS Backup.
5. Check whether snapshots are referenced by registered AMIs.
6. Confirm that no recovery, compliance or business requirement depends on the resource.
7. Review the estimated cost savings and obtain the required approval.

Never delete resources solely because they meet the age criteria.

## 5. Recovery and Rollback

### Deleted EBS volume

- A deleted EBS volume cannot be directly restored.
- If a recent snapshot exists, create a new EBS volume from that snapshot.
- Reattach the restored volume where appropriate.
- Verify filesystem integrity and application functionality.

### Deleted EBS snapshot

- A deleted snapshot cannot be directly recovered.
- Check whether another snapshot, backup or AMI provides a recovery point.
- Restore from the available recovery source and validate the recovered data.

### After an accidental deletion

- Stop further cleanup operations.
- Notify the infrastructure owner.
- Identify the affected resource and available recovery points.
- Restore from the most recent valid backup or snapshot.
- Document the incident and review the cleanup approval process.

## 6. Operational Safety

- Default execution is report-only.
- Offline JSON mode does not support deletion.
- Deletion requires the `--delete` flag and explicit confirmation.
- AMI-dependent snapshots are excluded from deletion.
- AWS Backup-managed and protected resources are excluded.
- Deletion operations should be reviewed and audited.
- Cost estimates are approximate and depend on storage usage and AWS pricing.