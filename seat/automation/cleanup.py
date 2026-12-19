
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError


# Directory containing the supplied AWS JSON exports
BASE_DIR = Path(__file__).resolve().parent

VOLUMES_FILE = BASE_DIR / "volumes.json"
SNAPSHOTS_FILE = BASE_DIR / "snapshots.json"

# Assignment thresholds
VOLUME_AGE_DAYS = 14
SNAPSHOT_AGE_DAYS = 90

# Assignment export timestamp: use this as "now" for offline analysis
EXPORT_TIME = datetime.fromisoformat("2026-11-16T09:00:00+00:00")

# Approximate monthly storage prices in USD per GB
STORAGE_RATES = {
    "gp2": 0.10,
    "gp3": 0.08,
    "io1": 0.125,
    "snapshot": 0.05,
}


# loading json files
# returns a dictionary whose "Volumes" key contains the list of EBS volumes.
def load_json(file_path):
    """Load and return data from a JSON file."""
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


# calculate resource age in days, including fractional days
def calculate_age_days(created_at, reference_time):
    """Return resource age in days, including fractional days."""
    if isinstance(created_at, str):
        created_at = datetime.fromisoformat(
            created_at.replace("Z", "+00:00")
        )

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    age = reference_time - created_at
    return age.total_seconds() / 86400


# extract resource tags
# a volume tagged DoNotDelete=true must never become a cleanup candidate.
# converts AWS-style tags into a simple dictionary.
# [
#     {"Key": "Name", "Value": "finance-restore"},
#     {"Key": "DoNotDelete", "Value": "true"}
# ]
# to
# {
#   "Name": "finance-restore",
#   "DoNotDelete": "true"
# }
def get_tags(resource):
    """Convert AWS-style tags into a simple dictionary."""
    return {
        tag["Key"]: tag["Value"]
        for tag in resource.get("Tags", [])
    }


# find eligible volumes for cleanup
def find_volume_candidates(volumes, reference_time):
    """Find old, unattached volumes that are safe to review."""
    candidates = []

    for volume in volumes:
        # Only consider volumes that are currently available.
        if volume.get("State") != "available":
            continue

        # Check the creation date.
        age_days = calculate_age_days(
            volume["CreateTime"], reference_time
        )

        if age_days <= VOLUME_AGE_DAYS:
            continue

        tags = get_tags(volume)

        # Respect explicit deletion protection.
        if tags.get("DoNotDelete", "").lower() == "true":
            continue

        # Conservatively protect resources marked for restoration.
        tag_values = " ".join(tags.values()).lower()
        if "restore" in tag_values:
            continue

        candidates.append({
            "id": volume["VolumeId"],
            "size_gb": volume["Size"],
            "volume_type": volume["VolumeType"],
            "age_days": round(age_days, 1),
        })

    return candidates


# find eligible snapshots for cleanup
def find_snapshot_candidates(snapshots, reference_time):
    """Find old, completed snapshots that are not backup-managed."""
    candidates = []

    for snapshot in snapshots:
        if snapshot.get("State") != "completed":
            continue

        age_days = calculate_age_days(
            snapshot["StartTime"], reference_time
        )

        if age_days <= SNAPSHOT_AGE_DAYS:
            continue

        description = snapshot.get("Description", "").lower()
        tags = get_tags(snapshot)

        # Do not include snapshots managed by AWS Backup.
        is_backup_managed = (
            "aws backup" in description
            or any(key.lower().startswith("aws:backup:") for key in tags)
        )

        if is_backup_managed:
            continue

        candidates.append({
            "id": snapshot["SnapshotId"],
            "size_gb": snapshot["VolumeSize"],
            "age_days": round(age_days, 1),
            "description": snapshot.get("Description", ""),
        })

    return candidates


# cost estimation
def estimate_monthly_cost(resource, resource_type):
    """Estimate monthly storage cost in USD."""
    if resource_type == "volume":
        rate = STORAGE_RATES.get(resource["volume_type"], 0)
        size_gb = resource["size_gb"]

    elif resource_type == "snapshot":
        rate = STORAGE_RATES["snapshot"]
        size_gb = resource["size_gb"]

    else:
        raise ValueError(f"Unsupported resource type: {resource_type}")

    return round(size_gb * rate, 2)


# report generation
def generate_report(
    volume_candidates,
    snapshot_candidates,
    ami_dependent_snapshot_ids=None,
):
    """Print cleanup candidates and estimated monthly savings."""

    if ami_dependent_snapshot_ids is None:
        ami_dependent_snapshot_ids = set()

    print("\n========== EBS CLEANUP REPORT ==========")

    volume_total = 0

    print("\n--- Unattached EBS Volumes ---")

    if not volume_candidates:
        print("No eligible volumes found.")

    for volume in volume_candidates:
        cost = estimate_monthly_cost(volume, "volume")
        volume_total += cost

        print(
            f"ID: {volume['id']} | "
            f"Type: {volume['volume_type']} | "
            f"Size: {volume['size_gb']} GB | "
            f"Age: {volume['age_days']} days | "
            f"Estimated cost: ${cost:.2f}/month"
        )

    snapshot_total = 0

    print("\n--- EBS Snapshots ---")

    if not snapshot_candidates:
        print("No eligible snapshots found.")

    for snapshot in snapshot_candidates:
        cost = estimate_monthly_cost(snapshot, "snapshot")
        snapshot_total += cost

        review_note = ""
        if "createimage" in snapshot["description"].lower():
            review_note = " | MANUAL AMI DEPENDENCY CHECK REQUIRED"

        print(
            f"ID: {snapshot['id']} | "
            f"Size: {snapshot['size_gb']} GB | "
            f"Age: {snapshot['age_days']} days | "
            f"Estimated cost: ${cost:.2f}/month"
            f"{review_note}"
        )

        if snapshot["id"] in ami_dependent_snapshot_ids:
            print("  BLOCKED: Referenced by a registered AMI.")

    print("\n--- Estimated Monthly Cost ---")
    print(f"Volumes:   ${volume_total:.2f}")
    print(f"Snapshots: ${snapshot_total:.2f}")
    print(f"Total:     ${volume_total + snapshot_total:.2f}")

    print("\nNOTE: Estimates use simplified storage pricing assumptions.")
    print("No resources have been deleted.")
    print("========================================\n")


# Uses the EC2 describe_images API to retrieve AMIs owned by your AWS account.
# Handles pagination, so it doesn't stop at the first batch of AMIs.
# Examines each AMI's block device mappings.
# Collects the EBS snapshot IDs referenced by those AMIs.
# Returns a set of IDs that must not be automatically deleted.
def find_ami_dependent_snapshot_ids(ec2_client):
    """Return snapshot IDs referenced by registered AMIs owned by this account."""

    dependent_snapshot_ids = set()

    paginator = ec2_client.get_paginator("describe_images")

    for page in paginator.paginate(Owners=["self"]):
        for image in page.get("Images", []):
            for mapping in image.get("BlockDeviceMappings", []):
                ebs = mapping.get("Ebs", {})
                snapshot_id = ebs.get("SnapshotId")

                if snapshot_id:
                    dependent_snapshot_ids.add(snapshot_id)

    return dependent_snapshot_ids


def get_current_utc_time():
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def load_aws_resources(region):
    """Retrieve EBS volumes and owned snapshots from AWS."""

    ec2 = boto3.client("ec2", region_name=region)

    volumes = []
    snapshots = []

    # Retrieve all volumes, handling AWS pagination.
    volume_paginator = ec2.get_paginator("describe_volumes")

    for page in volume_paginator.paginate():
        volumes.extend(page.get("Volumes", []))

    # Retrieve snapshots owned by the current AWS account.
    snapshot_paginator = ec2.get_paginator("describe_snapshots")

    for page in snapshot_paginator.paginate(OwnerIds=["self"]):
        snapshots.extend(page.get("Snapshots", []))

    return volumes, snapshots


def get_deletion_candidates(
    volume_candidates,
    snapshot_candidates,
    ami_dependent_snapshot_ids,
):
    """Separate automatically deletable resources from protected snapshots."""

    safe_snapshots = []
    blocked_snapshots = []

    for snapshot in snapshot_candidates:
        snapshot_id = snapshot["id"]
        description = snapshot.get("description", "").lower()

        if snapshot_id in ami_dependent_snapshot_ids:
            blocked_snapshots.append(
                (snapshot, "Referenced by a registered AMI")
            )
        elif "createimage" in description:
            blocked_snapshots.append(
                (snapshot, "CreateImage snapshot requires manual review")
            )
        else:
            safe_snapshots.append(snapshot)

    return volume_candidates, safe_snapshots, blocked_snapshots


def get_aws_account_id():
    """Return the AWS account ID for the active credentials."""

    sts = boto3.client("sts")
    identity = sts.get_caller_identity()

    return identity["Account"]


def display_deletion_plan(
    account_id,
    region,
    volume_candidates,
    snapshot_candidates,
):
    """Display the exact AWS resources proposed for deletion."""

    print("\n========== DELETION PLAN ==========")
    print(f"AWS Account: {account_id}")
    print(f"AWS Region:  {region}")

    print("\nEBS volumes:")
    if volume_candidates:
        for volume in volume_candidates:
            print(
                f"  {volume['id']} | "
                f"{volume['size_gb']} GB | "
                f"{volume['volume_type']}"
            )
    else:
        print("  None")

    print("\nEBS snapshots:")
    if snapshot_candidates:
        for snapshot in snapshot_candidates:
            print(
                f"  {snapshot['id']} | "
                f"{snapshot['size_gb']} GB"
            )
    else:
        print("  None")

    print("\nWARNING: Deletion may permanently remove AWS resources.")
    print("==================================")


def delete_resources(ec2_client, volume_candidates, snapshot_candidates):
    """Request deletion of approved EBS volumes and snapshots.

    A successful API response means AWS accepted the deletion request.
    It does not independently confirm that deletion has completed.
    """

    results = {
        "volume_requests_accepted": [],
        "snapshot_requests_accepted": [],
        "failures": [],
    }

    # Request deletion of eligible EBS volumes.
    for volume in volume_candidates:
        volume_id = volume["id"]

        try:
            ec2_client.delete_volume(VolumeId=volume_id)

            print(
                f"Deletion request accepted for volume: {volume_id}"
            )
            results["volume_requests_accepted"].append(volume_id)

        except (ClientError, BotoCoreError) as error:
            print(f"Failed to delete volume {volume_id}: {error}")
            results["failures"].append(volume_id)

    # Request deletion of eligible EBS snapshots.
    for snapshot in snapshot_candidates:
        snapshot_id = snapshot["id"]

        try:
            ec2_client.delete_snapshot(SnapshotId=snapshot_id)

            print(
                f"Deletion request accepted for snapshot: {snapshot_id}"
            )
            results["snapshot_requests_accepted"].append(snapshot_id)

        except (ClientError, BotoCoreError) as error:
            print(f"Failed to delete snapshot {snapshot_id}: {error}")
            results["failures"].append(snapshot_id)

    # Display a summary of API request outcomes.
    print("\n========== DELETION SUMMARY ==========")
    print(
        f"Volume deletion requests accepted: "
        f"{len(results['volume_requests_accepted'])}"
    )
    print(
        f"Snapshot deletion requests accepted: "
        f"{len(results['snapshot_requests_accepted'])}"
    )
    print(
        f"Failed deletion requests: "
        f"{len(results['failures'])}"
    )
    print(
        "Note: Accepted requests do not confirm completed deletion."
    )
    print("======================================")

    return results


# def confirm_deletion(account_id, region):
#     """Require explicit operator confirmation before deletion."""

#     print("\nWARNING: You are requesting AWS resource deletion.")
#     print(f"Target AWS account: {account_id}")
#     print(f"Target AWS region: {region}")

#     confirmation = input(
#         "\nType DELETE to confirm this operation: "
#     )

#     return confirmation == "DELETE"

def confirm_deletion(account_id, region):
    """Require account-specific operator confirmation before deletion."""

    print("\nWARNING: You are requesting AWS resource deletion.")
    print(f"Target AWS account: {account_id}")
    print(f"Target AWS region: {region}")

    expected_confirmation = f"DELETE {account_id}"

    confirmation = input(
        f"\nType '{expected_confirmation}' to confirm this operation: "
    ).strip()

    return confirmation == expected_confirmation


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Report old EBS volumes and snapshots."
    )

    parser.add_argument(
        "--source",
        choices=["files", "aws"],
        default="files",
        help="Data source: supplied JSON files or live AWS.",
    )

    parser.add_argument(
        "--region",
        default="eu-west-2",
        help="AWS region for live inspection.",
    )

    parser.add_argument(
        "--delete",
        action="store_true",
        help="Request deletion of eligible AWS resources.",
    )

    args = parser.parse_args(argv)

    if args.delete and args.source == "files":
        parser.error(
            "Deletion is not supported in files mode. "
            "Offline JSON exports are for reporting only."
        )

    ami_dependent_snapshot_ids = set()

    if args.source == "files":
        reference_time = EXPORT_TIME

        volume_data = load_json(VOLUMES_FILE)
        snapshot_data = load_json(SNAPSHOTS_FILE)

        volumes = volume_data["Volumes"]
        snapshots = snapshot_data["Snapshots"]

    else:
        reference_time = get_current_utc_time()
        print(f"Inspecting AWS region: {args.region}")

        volumes, snapshots = load_aws_resources(args.region)

        ec2_client = boto3.client("ec2", region_name=args.region)
        ami_dependent_snapshot_ids = find_ami_dependent_snapshot_ids(ec2_client)

        print(
            f"Found {len(ami_dependent_snapshot_ids)} snapshot(s) "
            "referenced by registered AMIs."
        )

    volume_candidates = find_volume_candidates(
        volumes, reference_time
    )

    snapshot_candidates = find_snapshot_candidates(
        snapshots, reference_time
    )

    generate_report(volume_candidates, snapshot_candidates, ami_dependent_snapshot_ids)


    if args.delete:
        account_id = get_aws_account_id()

        safe_volumes, safe_snapshots, blocked_snapshots = (
            get_deletion_candidates(
                volume_candidates,
                snapshot_candidates,
                ami_dependent_snapshot_ids,
            )
        )

        display_deletion_plan(
            account_id,
            args.region,
            safe_volumes,
            safe_snapshots,
        )

        if blocked_snapshots:
            print("\n--- Blocked Snapshots ---")

            for snapshot, reason in blocked_snapshots:
                print(f"{snapshot['id']}: {reason}")

        if not safe_volumes and not safe_snapshots:
            print("\nNo deletion-safe resources found.")
            print("No resources were deleted.")
            return

        if not confirm_deletion(account_id, args.region):
            print("Deletion cancelled. No resources were deleted.")
            return

        print("\nConfirmation received. Starting deletion...")

        delete_resources(
            ec2_client,
            safe_volumes,
            safe_snapshots,
        )


if __name__ == "__main__":
    main()
