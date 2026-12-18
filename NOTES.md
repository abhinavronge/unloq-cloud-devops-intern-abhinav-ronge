# Notes

## Decisions and trade-offs

- Used Docker Compose to simplify local application startup and management.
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


## How I used AI tools

- Used ChatGPT as a technical learning and troubleshooting assistant while working through the assignment.
- Used it to understand Docker containerisation, Docker networking, persistent volumes, GitHub Actions security, AWS OIDC authentication, Terraform, and ECR image immutability.
- Used AI assistance to review implementation choices, explain command outputs, and identify potential security issues.
- Reviewed and tested commands and configurations locally rather than accepting suggestions without verification.
- Made implementation decisions based on the assignment requirements and verified results.


## What I'd do next with more time

- Complete the Python automation utility for identifying potentially stale EBS volumes and snapshots.
- Expand automated tests to cover edge cases and failure scenarios.
- Configure and test GitHub OIDC authentication with a least-privilege AWS IAM role.
- Test image publishing against a dedicated AWS environment.
- Add image vulnerability reporting and image provenance/signing.
- Improve infrastructure security and introduce automated Terraform checks in CI.


## Time spent

- Application setup and baseline testing:
- Docker implementation and validation:
- Infrastructure review:
- GitHub Actions and Terraform:
- Documentation and testing:
- Total: