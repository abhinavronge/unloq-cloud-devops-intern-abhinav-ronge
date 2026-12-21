# Notes

## Decisions and trade-offs

- Used Docker Compose to simplify local application startup and management.
- Containerized both the FastAPI API and static frontend.
- Used nginx to serve frontend assets and proxy `/api` requests to the API container.
- Used a named Docker volume to preserve SQLite data across container restarts.
- Used a non-root container user to reduce privileges.
- Separated the safe CI workflow from AWS image publishing to avoid exposing cloud credentials to untrusted pull requests.
- Used Git commit SHA tags and ECR tag immutability for image traceability.
- Kept the supplied inherited infrastructure unchanged and created a separate Terraform configuration for the ECR improvement.
- Did not deploy infrastructure to AWS because deployment was not required by the assignment.


## Part 1 incident note

- No pre-existing application incident was encountered during baseline verification. The application was tested locally before containerisation to establish a working baseline.

### Initial application verification

- Set up an isolated Python 3.12.10 virtual environment using `venv`.
- Installed the application and development dependencies from the supplied requirements files.
- Ran the existing test suite: all 5 tests passed.
- Started the FastAPI application locally using Uvicorn on port 8000.
- Verified the `/health` endpoint returned HTTP 200 with status `ok`.
- Verified the POST and GET `/api/links` endpoints by creating and retrieving a bookmark.
- No changes were made to the original application code during baseline verification.


### Docker containerisation

- Created a Dockerfile using `python:3.12-slim` and installed the application dependencies.
- Configured the API to listen on `0.0.0.0:8000` so it is accessible outside the container.
- Ran the application as a non-root user.
- Used a Docker named volume mounted at `/data` to persist the SQLite database.
- Added a Docker health check using the application's `/health` endpoint.
- Used Docker Compose to simplify local build and execution.
- Added `.dockerignore` to exclude local development artifacts and tests from the build context.

**Validation:**
- Docker image built and container started successfully.
- Container reported healthy status.
- `/health` returned status `ok`, version `1.4.2`.
- POST `/api/links` returned `201 Created`; GET returned the created bookmark.
- Verified database persistence by running `docker compose down` followed by `docker compose up -d`; the previously created bookmark remained available.


### GitHub Actions CI workflow

- Created `.github/workflows/ci.yml` to automate application testing.
- Configured the workflow to run on pushes to `main` and pull requests targeting `main`.
- Used GitHub-hosted Ubuntu runners with Python 3.12.
- Installed application and development dependencies before running pytest.
- Kept AWS credentials and deployment operations out of the CI workflow to prevent untrusted pull-request code from accessing privileged AWS resources.

**Validation:**
- Ran the test suite locally: 5 tests passed.
- Verified the GitHub Actions workflow completed successfully on a push to `main`.
- GitHub Actions run: https://github.com/abhinavronge/unloq-cloud-devops-intern-abhinav-ronge/actions/runs/50339521497


### ECR repository security

- Created a separate Terraform configuration under `infra/`, keeping the supplied inherited infrastructure unchanged.
- Configured the Shelf ECR repository with immutable image tags to prevent existing tags from being overwritten.
- Enabled image scanning on push.
- Configured AES-256 encryption at rest.
- Used Terraform variables for the AWS region.

**Validation:**
- Ran `terraform fmt` successfully.
- Initialized Terraform with `terraform init -backend=false`.
- Ran `terraform validate` successfully.
- Terraform validation was performed locally; AWS resource creation and actual ECR behavior were not tested because no AWS deployment was performed.
- Did not apply the Terraform configuration or create AWS resources.

### Immutable Docker image publishing

- Created `.github/workflows/publish-image.yml` for manually triggered Docker image publishing.
- Replaced the mutable `latest` tag with the full Git commit SHA (`${{ github.sha }}`) to associate each image with its source revision.
- Configured GitHub Actions to authenticate with AWS using OIDC rather than long-lived AWS access keys.
- Added a job-level condition to allow publishing only when manually triggered against the `main` branch.
- Designed the workflow to push images to the ECR repository configured through Terraform.

**Validation and limitations:**
- Reviewed the workflow configuration locally.
- AWS IAM OIDC trust, role permissions, and the `AWS_ROLE_ARN` repository variable have not been configured.
- Image publishing has not been executed or tested against AWS.
- The workflow is manual-only and does not affect the existing CI pipeline.


### EBS and snapshot cleanup automation

- Selected Option A to build a Python-based EBS volume and snapshot cleanup tool.
- The tool supports offline analysis using the supplied AWS JSON exports and live AWS inspection using boto3.
- Uses the assignment export timestamp (2026-11-16T09:00:00Z) as the reference time for offline age calculations.
- Applies conservative exclusions for protected volumes, in-use volumes, finance restore assets, and AWS Backup-managed snapshots.
- Defaults to dry-run mode; deletion requires an explicit user action.
- Monthly cost estimates will use documented pricing assumptions rather than claiming exact AWS billing costs.

- Separated data loading, age calculation, candidate selection, cost estimation, reporting, and deletion into independent functions to improve testability.
- Used configurable, approximate monthly storage rates for gp2, gp3, io1, and standard EBS snapshots.
- Cost estimates exclude provisioned IOPS/throughput, taxes, discounts, and account-specific pricing.
- Snapshot deletion will require additional operator review because snapshots may support AMIs or recovery procedures.


### Initial EBS cleanup report validation

- Successfully ran the cleanup script against the supplied volume and snapshot JSON exports.
- Identified two eligible unattached EBS volumes and two eligible snapshots.
- Correctly excluded protected, in-use, recently created, restore-related, and AWS Backup-managed resources.
- Flagged the AMI-related snapshot for manual dependency review.
- Estimated potential monthly storage costs:
  - EBS volumes: $32.50
  - EBS snapshots: $5.50
  - Total: $38.00
- Confirmed that report generation is read-only and no AWS resources were deleted.
- Cost estimates are approximate and use the documented storage pricing assumptions.


### Automated tests for cleanup logic

- Added pytest coverage for age calculations, candidate selection, and monthly cost estimation.
- Added safety tests to verify that protected and in-use volumes are excluded.
- Verified that AWS Backup-managed snapshots are excluded.
- Tested exact 14-day and 90-day age boundaries to enforce strict age thresholds.
- All 19 automated tests passed.


### Live AWS inspection support

- Added boto3-based EC2 inspection for EBS volumes and account-owned snapshots.
- Implemented pagination to ensure all matching resources are retrieved.
- Added configurable AWS region support.
- Added separate offline and live data-source modes.
- Both modes share the same candidate-selection and reporting logic.
- AWS credentials are obtained through the standard boto3 credential chain; no credentials are hardcoded.


### Live AWS validation

- Successfully authenticated boto3 using AWS CLI login credentials.
- Installed the botocore CRT dependency required by the AWS login credential provider.
- Verified read-only access to EC2 volume and snapshot APIs.
- Executed the cleanup tool against my own AWS account in eu-west-2.
- Successfully retrieved and evaluated live EBS resource data.
- No eligible volumes or snapshots were found.
- Confirmed that live inspection did not modify or delete any AWS resources.


- Tested the deletion confirmation flow with both accepted and rejected input.
- Verified that offline file mode rejects deletion requests.
- Verified cancellation prevents deletion and confirmation is required before deletion requests are submitted.
- Tested deletion requests and per-resource failure handling using mocked AWS clients; no destructive operations were performed against my personal AWS account.

- Separated age-based cleanup candidates from deletion-safe candidates.
- Blocked snapshots referenced by registered AMIs.
- Blocked CreateImage-related snapshots for manual dependency review.
- Kept reporting separate from destructive operations to reduce accidental deletion risk.


### Deletion planning and confirmation safeguards

- Added AWS STS account identification to display the target account before deletion.
- Added a deletion plan showing the exact eligible resource IDs and storage details.
- Displayed blocked snapshots separately with their protection reasons.
- Required explicit operator confirmation before proceeding.
- Verified cancellation and confirmation paths using mocked AWS clients without executing destructive AWS operations against my personal AWS account.


### EBS cleanup automation – final validation

- Implemented offline reporting using the supplied EBS JSON exports.
- Implemented live, read-only inspection of EBS volumes and snapshots using boto3.
- Added deletion support with explicit, account-specific operator confirmation.
- Protected DoNotDelete and restore-related volumes, in-use volumes, AWS Backup-managed snapshots, and snapshots referenced by registered AMIs.
- Added conservative manual review for CreateImage snapshots.
- Deletion API requests are reported as accepted requests, not confirmed completed deletions.
- Added error handling so individual deletion failures do not prevent processing other candidates.
- Tested deletion and confirmation behaviour using mocked AWS clients.
- No destructive operations were performed against my personal AWS account.

**Validation results:**
- All 19 automation tests passed.
- Offline report identified two eligible volumes and two eligible snapshots.
- Estimated monthly savings: $38.00, based on documented simplified pricing assumptions.
- Live AWS read-only inspection completed successfully; no eligible resources were found in the inspected account and region.


## How I used AI tools

- Used ChatGPT as a technical learning and troubleshooting assistant while working through the assignment.
- Used it to understand Docker containerisation, Docker networking, persistent volumes, GitHub Actions security, AWS OIDC authentication, Terraform, and ECR image immutability.
- Used AI assistance to review implementation choices, explain command outputs, and identify potential security issues.
- Reviewed and tested commands and configurations locally rather than accepting suggestions without verification.
- Made implementation decisions based on the assignment requirements and verified results.


## What I'd do next with more time

- Expand automated tests to cover edge cases and failure scenarios.
- Configure and test GitHub OIDC authentication with a least-privilege AWS IAM role.
- Test image publishing against a dedicated AWS environment.
- Add image vulnerability reporting and image provenance/signing.
- Improve infrastructure security and introduce automated Terraform checks in CI.


## Time spent

- Application setup and baseline testing: 2 hrs approx
- Docker implementation and validation: 1 hr approx
- Infrastructure review: 1 hr approx
- GitHub Actions and Terraform: 2 hrs approx
- EBS Cleanup tool: 3 hrs approx
- Documentation and testing: 3 hrs approx
- Total: 12 hrs approx