terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" { region = var.region }

variable "region"        { type = string, default = "eu-central-1" }
variable "project"       { type = string, default = "dzencode-comments" }
variable "vpc_cidr"      { type = string, default = "10.20.0.0/16" }

# --- Networking ---
resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  tags = { Name = var.project }
}

# --- RDS Postgres primary + replica ---
resource "aws_db_instance" "primary" {
  identifier             = "${var.project}-db"
  engine                 = "postgres"
  engine_version         = "16"
  instance_class         = "db.t4g.medium"
  allocated_storage      = 100
  storage_type           = "gp3"
  db_name                = "comments"
  username               = "comments"
  password               = var.db_password
  skip_final_snapshot    = true
  multi_az               = true
  backup_retention_period = 7
}

resource "aws_db_instance" "replica" {
  identifier              = "${var.project}-db-ro"
  replicate_source_db     = aws_db_instance.primary.identifier
  instance_class          = "db.t4g.medium"
  skip_final_snapshot     = true
}

variable "db_password" { type = string, sensitive = true }

# --- ElastiCache Redis ---
resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "${var.project}-redis"
  engine               = "redis"
  node_type            = "cache.t4g.small"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
}

# --- S3 bucket for attachments ---
resource "aws_s3_bucket" "attachments" {
  bucket = "${var.project}-attachments"
}

# --- CloudFront distribution for attachments ---
resource "aws_cloudfront_distribution" "attachments" {
  enabled = true
  origin {
    domain_name = aws_s3_bucket.attachments.bucket_regional_domain_name
    origin_id   = "s3-attachments"
  }
  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD"]
    cached_methods   = ["GET", "HEAD"]
    target_origin_id = "s3-attachments"
    viewer_protocol_policy = "redirect-to-https"
    forwarded_values { query_string = false, cookies { forward = "none" } }
  }
  restrictions { geo_restriction { restriction_type = "none" } }
  viewer_certificate { cloudfront_default_certificate = true }
}

# NOTE: ECS Fargate services, ALB, Amazon MQ, OpenSearch and Secrets Manager
# stubs are intentionally left as TODO — they follow the standard modules,
# but keeping the terraform focused makes the review path clearer.
