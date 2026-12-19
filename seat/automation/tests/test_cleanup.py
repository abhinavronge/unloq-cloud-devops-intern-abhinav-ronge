import seat.automation.cleanup as cleanup
from datetime import datetime, timezone

from seat.automation.cleanup import (
    calculate_age_days,
    estimate_monthly_cost,
    find_volume_candidates,
    find_snapshot_candidates,
    load_json,
    get_deletion_candidates,
    get_aws_account_id,
    display_deletion_plan,
    EXPORT_TIME,
    VOLUMES_FILE,
    SNAPSHOTS_FILE,
)


def test_calculate_age_days():
    reference_time = datetime(2026, 11, 16, tzinfo=timezone.utc)
    created_at = "2026-11-01T00:00:00Z"

    age = calculate_age_days(created_at, reference_time)

    assert age == 15


def test_volume_candidates():
    data = load_json(VOLUMES_FILE)

    candidates = find_volume_candidates(
        data["Volumes"], EXPORT_TIME
    )

    candidate_ids = {item["id"] for item in candidates}

    assert candidate_ids == {
        "vol-0a1c3e5f7b9d2f4a6",
        "vol-0e5a7c9d2f3b4d6e1",
    }


def test_snapshot_candidates():
    data = load_json(SNAPSHOTS_FILE)

    candidates = find_snapshot_candidates(
        data["Snapshots"], EXPORT_TIME
    )

    candidate_ids = {item["id"] for item in candidates}

    assert candidate_ids == {
        "snap-01a2b3c4d5e6f7a81",
        "snap-03c4d5e6f7a8b9c13",
    }


def test_volume_cost_estimate():
    volume = {
        "volume_type": "gp2",
        "size_gb": 200,
    }

    assert estimate_monthly_cost(volume, "volume") == 20.00


def test_snapshot_cost_estimate():
    snapshot = {"size_gb": 80}

    assert estimate_monthly_cost(snapshot, "snapshot") == 4.00



def test_protected_volume_is_excluded():
    volumes = [
        {
            "VolumeId": "vol-protected",
            "State": "available",
            "CreateTime": "2025-01-01T00:00:00Z",
            "VolumeType": "gp3",
            "Size": 100,
            "Tags": [
                {"Key": "DoNotDelete", "Value": "true"}
            ],
        }
    ]

    candidates = find_volume_candidates(volumes, EXPORT_TIME)

    assert candidates == []



def test_in_use_volume_is_excluded():
    volumes = [
        {
            "VolumeId": "vol-in-use",
            "State": "in-use",
            "CreateTime": "2025-01-01T00:00:00Z",
            "VolumeType": "gp3",
            "Size": 100,
        }
    ]

    candidates = find_volume_candidates(volumes, EXPORT_TIME)

    assert candidates == []



def test_backup_managed_snapshot_is_excluded():
    snapshots = [
        {
            "SnapshotId": "snap-backup",
            "State": "completed",
            "StartTime": "2025-01-01T00:00:00Z",
            "VolumeSize": 100,
            "Description": "Created by AWS Backup",
            "Tags": [],
        }
    ]

    candidates = find_snapshot_candidates(snapshots, EXPORT_TIME)

    assert candidates == []



def test_volume_exactly_14_days_old_is_excluded():
    volumes = [
        {
            "VolumeId": "vol-14-days",
            "State": "available",
            "CreateTime": "2026-11-02T09:00:00Z",
            "VolumeType": "gp3",
            "Size": 50,
        }
    ]

    candidates = find_volume_candidates(volumes, EXPORT_TIME)

    assert candidates == []


def test_snapshot_exactly_90_days_old_is_excluded():
    snapshots = [
        {
            "SnapshotId": "snap-90-days",
            "State": "completed",
            "StartTime": "2026-08-18T09:00:00Z",
            "VolumeSize": 50,
            "Description": "Manual snapshot",
            "Tags": [],
        }
    ]

    candidates = find_snapshot_candidates(snapshots, EXPORT_TIME)

    assert candidates == []


from seat.automation.cleanup import confirm_deletion


def test_confirm_deletion_accepts_exact_account_confirmation(monkeypatch):
    monkeypatch.setattr(
        "builtins.input",
        lambda _: "DELETE 123456789012",
    )

    assert confirm_deletion("123456789012", "eu-west-2") is True


def test_confirm_deletion_rejects_other_input(monkeypatch):
    monkeypatch.setattr(
        "builtins.input",
        lambda _: "DELETE 999999999999",
    )

    assert confirm_deletion("123456789012", "eu-west-2") is False

from seat.automation.cleanup import find_ami_dependent_snapshot_ids


def test_find_ami_dependent_snapshot_ids():
    class FakePaginator:
        def paginate(self, Owners):
            assert Owners == ["self"]

            return [{
                "Images": [
                    {
                        "ImageId": "ami-test123",
                        "BlockDeviceMappings": [
                            {
                                "Ebs": {
                                    "SnapshotId": "snap-test123"
                                }
                            }
                        ]
                    }
                ]
            }]

    class FakeEC2Client:
        def get_paginator(self, operation_name):
            assert operation_name == "describe_images"
            return FakePaginator()

    result = find_ami_dependent_snapshot_ids(FakeEC2Client())

    assert result == {"snap-test123"}


def test_deletion_candidates_block_ami_and_createimage_snapshots():
    volumes = [
        {"id": "vol-test", "size_gb": 20, "volume_type": "gp3"}
    ]

    snapshots = [
        {
            "id": "snap-ami",
            "size_gb": 30,
            "description": "ordinary snapshot",
        },
        {
            "id": "snap-image",
            "size_gb": 40,
            "description": "Created by CreateImage",
        },
        {
            "id": "snap-safe",
            "size_gb": 50,
            "description": "manual backup",
        },
    ]

    safe_volumes, safe_snapshots, blocked_snapshots = (
        get_deletion_candidates(
            volumes,
            snapshots,
            {"snap-ami"},
        )
    )

    assert safe_volumes == volumes
    assert [s["id"] for s in safe_snapshots] == ["snap-safe"]

    assert [s["id"] for s, reason in blocked_snapshots] == [
        "snap-ami",
        "snap-image",
    ]


def test_get_aws_account_id(monkeypatch):
    class FakeSTS:
        def get_caller_identity(self):
            return {"Account": "123456789012"}

    monkeypatch.setattr(
        "seat.automation.cleanup.boto3.client",
        lambda service: FakeSTS(),
    )

    assert get_aws_account_id() == "123456789012"


def test_display_deletion_plan(capsys):
    display_deletion_plan(
        "123456789012",
        "eu-west-2",
        [{"id": "vol-test", "size_gb": 20, "volume_type": "gp3"}],
        [{"id": "snap-test", "size_gb": 30}],
    )

    output = capsys.readouterr().out

    assert "123456789012" in output
    assert "eu-west-2" in output
    assert "vol-test" in output
    assert "snap-test" in output



def mock_aws_workflow(monkeypatch):
    """Provide simulated AWS data without making real AWS calls."""

    monkeypatch.setattr(
        cleanup,
        "load_aws_resources",
        lambda region: ([], []),
    )

    monkeypatch.setattr(
        cleanup,
        "find_ami_dependent_snapshot_ids",
        lambda client: set(),
    )

    monkeypatch.setattr(
        cleanup,
        "get_aws_account_id",
        lambda: "123456789012",
    )

    class FakeEC2:
        def delete_volume(self, VolumeId):
            pass

        def delete_snapshot(self, SnapshotId):
            pass


    monkeypatch.setattr(
        cleanup.boto3,
        "client",
        lambda *args, **kwargs: FakeEC2(),
    )

    monkeypatch.setattr(
        cleanup,
        "find_volume_candidates",
        lambda volumes, reference_time: [
            {
                "id": "vol-test123",
                "size_gb": 20,
                "volume_type": "gp3",
                "age_days": 30,
            }
        ],
    )

    monkeypatch.setattr(
        cleanup,
        "find_snapshot_candidates",
        lambda snapshots, reference_time: [],
    )


def test_main_calls_delete_resources_after_confirmation(
    monkeypatch, capsys
):
    mock_aws_workflow(monkeypatch)

    monkeypatch.setattr(
        "builtins.input",
        lambda _: "DELETE 123456789012",
    )

    cleanup.main(["--source", "aws", "--region", "eu-west-2", "--delete"])

    output = capsys.readouterr().out

    assert "vol-test123" in output
    assert "Confirmation received." in output
    assert "Starting deletion..." in output
    assert "DELETION SUMMARY" in output
    assert "Deletion request accepted for volume: vol-test123" in output
    assert "Volume deletion requests accepted: 1" in output


def test_delete_resources_success():
    class FakeEC2:
        def __init__(self):
            self.deleted_volumes = []
            self.deleted_snapshots = []

        def delete_volume(self, VolumeId):
            self.deleted_volumes.append(VolumeId)

        def delete_snapshot(self, SnapshotId):
            self.deleted_snapshots.append(SnapshotId)

    ec2 = FakeEC2()

    result = cleanup.delete_resources(
        ec2,
        [{"id": "vol-test123"}],
        [{"id": "snap-test123"}],
    )

    assert ec2.deleted_volumes == ["vol-test123"]
    assert ec2.deleted_snapshots == ["snap-test123"]
    assert result["volume_requests_accepted"] == ["vol-test123"]
    assert result["snapshot_requests_accepted"] == ["snap-test123"]
    assert result["failures"] == []


def test_delete_resources_continues_after_failure():
    from botocore.exceptions import ClientError

    class FakeEC2:
        def delete_volume(self, VolumeId):
            if VolumeId == "vol-fail":
                raise ClientError(
                    {
                        "Error": {
                            "Code": "UnauthorizedOperation",
                            "Message": "Access denied",
                        }
                    },
                    "DeleteVolume",
                )

        def delete_snapshot(self, SnapshotId):
            pass

    ec2 = FakeEC2()

    result = cleanup.delete_resources(
        ec2,
        [
            {"id": "vol-fail"},
            {"id": "vol-success"},
        ],
        [{"id": "snap-success"}],
    )

    assert result["failures"] == ["vol-fail"]
    assert result["volume_requests_accepted"] == ["vol-success"]
    assert result["snapshot_requests_accepted"] == ["snap-success"]