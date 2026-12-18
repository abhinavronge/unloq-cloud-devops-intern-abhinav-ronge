output "api_public_ip" {
  value = aws_instance.shelf.public_ip
}

output "site_url" {
  value = "http://${aws_cloudfront_distribution.site.domain_name}"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.shelf.repository_url
}

# Copy these into the repo's GitHub secrets.
output "deploy_access_key_id" {
  value = aws_iam_access_key.deploy.id
}

output "deploy_secret_access_key" {
  value     = aws_iam_access_key.deploy.secret
  sensitive = true
}
