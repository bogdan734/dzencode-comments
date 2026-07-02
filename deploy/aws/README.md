# AWS deployment sketch

Target: multi-AZ, elastic. Suitable for the 1 M / 100 k profile with headroom.

## Managed services

| Layer            | Service                             |
| ---------------- | ----------------------------------- |
| Compute          | ECS Fargate (2× web, 2× worker)     |
| DB primary       | RDS Postgres 16 (db.t4g.medium)     |
| DB replica       | RDS read replica in second AZ       |
| Cache            | ElastiCache Redis (cache.t4g.small) |
| Broker           | Amazon MQ (RabbitMQ)                |
| Search           | OpenSearch (t3.small.search)        |
| Object storage   | S3 + CloudFront                     |
| Frontend         | S3 static site + CloudFront         |
| Load balancer    | ALB (sticky sessions for WS)        |
| Secrets          | AWS Secrets Manager                 |
| Observability    | CloudWatch + Managed Grafana        |

## Terraform module hooks (stubs)

See `deploy/aws/main.tf` — reference variables + resource skeletons. The
production-grade version is intentionally out of scope for the test task, but
the file demonstrates the intended shape.
