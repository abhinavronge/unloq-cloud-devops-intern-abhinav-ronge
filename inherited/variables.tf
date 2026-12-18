variable "region" {
  type    = string
  default = "eu-west-2"
}

variable "ami_id" {
  description = "Amazon Linux 2023 AMI for the region"
  type        = string
}

variable "instance_type" {
  type    = string
  default = "t3.small"
}

variable "site_bucket_name" {
  type    = string
  default = "shelf-site-prod"
}

variable "github_org" {
  type    = string
  default = "example-org"
}

variable "admin_token" {
  description = "Shared token for admin access to Shelf"
  type        = string
  default     = "shelf-admin-2f9c41d7e08b4a6c93e1"
}
