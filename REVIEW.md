# Review of `inherited/`

List the problems from most to least serious.

| # | Severity | What's wrong | Why it matters | Fix | Check before changing it in a live account |
| --- | --- | --- | --- | --- | --- |
| 1 | Critical | GitHub Actions uses `pull_request_target` and checks out code from the pull request while AWS credentials are available. | Untrusted pull-request code could execute with privileged workflow access and expose AWS credentials. | Use `pull_request` for untrusted validation without secrets. Restrict privileged deployment to trusted pushes to the main branch. | Check existing branch protection rules, workflow triggers, deployment dependencies and whether any external contributors rely on the current workflow. |
| 2 | Critical | CI IAM user has `AdministratorAccess` and uses long-lived access keys. | Compromised GitHub secrets could provide broad access to the AWS account. | Replace static credentials with GitHub OIDC and a least-privilege IAM role. | Audit AWS API calls made by the pipeline, identify required permissions, test OIDC authentication and retain a controlled rollback path. |
| 3 | High | Security group allows SSH (22) and API (8000) from `0.0.0.0/0`. | Exposes SSH and the application API to the entire internet, increasing attack surface. | Restrict SSH to trusted IPs or use Systems Manager Session Manager. Restrict API ingress to required sources. | Identify legitimate users and integrations, check current traffic and confirm alternative administrative access before modifying rules. |
| 4 | High | EC2 root EBS volume has encryption disabled. | Data stored on the volume is not encrypted at rest. | Enable EBS encryption using an approved KMS key or account-level default encryption. | Check snapshot dependencies, instance type and encryption requirements. Plan migration or replacement if the existing volume cannot be encrypted in place. |
| 5 | High | OIDC trust policy allows `repo:${var.github_org}/*`. | Other repositories in the organization may be able to assume the deployment role if other trust conditions permit it. | Restrict the trust policy to the exact repository and trusted branch or GitHub environment. | Identify all repositories and workflows using the role, verify their subjects and test the revised trust policy before rollout. |
| 6 | High | Admin token has a hardcoded default in Terraform variables and is passed through EC2 user data. | Secrets may be exposed through source control, Terraform state, user-data access or operational logs. | Remove hardcoded defaults, use AWS Secrets Manager or Parameter Store and avoid embedding secrets in user data. | Identify services consuming the token, check secret rotation requirements and confirm applications can retrieve the replacement securely. |
| 7 | Medium | CI publishes images using only the mutable `latest` tag. | Image identity is not reproducible, making rollbacks and deployment auditing difficult. | Publish immutable commit-SHA tags and deploy the exact image version. | Check deployment consumers, rollback procedures and whether existing automation assumes the `latest` tag. |
| 8 | Medium | CloudWatch log retention is configured as `0` (never expire). | Logs accumulate indefinitely, increasing storage costs and potentially conflicting with retention requirements. | Configure an explicit retention period based on operational and compliance needs. | Check audit requirements, incident investigation needs and existing retention policies before deleting older logs. |
| 9 | Medium | S3 public access protections are disabled and a public-read bucket policy exists. | Objects may be accessed directly through S3, bypassing CloudFront access controls. | Keep the bucket private and configure CloudFront Origin Access Control (OAC). | Check whether users, applications or external systems access S3 directly before removing public access. |
| 10 | Medium | CloudFront uses `allow-all` viewer protocol policy and an HTTP S3 website origin. | HTTP traffic is permitted, and origin communication is not protected by HTTPS. | Redirect viewers to HTTPS and use a private S3 REST origin with OAC and HTTPS. | Check DNS, certificates, origin configuration, caching behaviour and whether the current website endpoint is required. |


## The three I fixed in code

1. **Safer CI workflow**
   - Created `.github/workflows/ci.yml`.
   - Uses `pull_request` instead of the inherited `pull_request_target` pattern.
   - Runs application tests without AWS credentials.
   - Restricts permissions to `contents: read`.
   - Verified locally and through a successful GitHub Actions run.

2. **Immutable image identification**
   - Created `.github/workflows/publish-image.yml`.
   - Uses the full Git commit SHA as the Docker image tag instead of `latest`.
   - Improves traceability between the image and its source revision.
   - Configured manual image publishing with GitHub OIDC authentication.
   - AWS publishing and deployment remain untested because AWS IAM configuration was not provided.

3. **ECR repository hardening**
   - Created a separate Terraform configuration under `infra/`.
   - Configured ECR image tags as `IMMUTABLE`.
   - Enabled image scanning on push and AES-256 encryption at rest.
   - Verified Terraform formatting and configuration using `terraform fmt -check` and `terraform validate`.
   - Did not deploy or create AWS resources.
