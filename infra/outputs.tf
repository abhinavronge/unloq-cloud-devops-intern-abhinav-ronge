output "api_ecr_repository_url" {
  description = "URL of the Shelf API ECR repository"
  value       = aws_ecr_repository.shelf.repository_url
}

output "web_ecr_repository_url" {
  description = "URL of the Shelf frontend ECR repository"
  value       = aws_ecr_repository.shelf_web.repository_url
}
