# modules/s3/outputs.tf

# 1. 버킷 이름 (Django의 AWS_STORAGE_BUCKET_NAME 환경변수에 주입용)
output "bucket_name" {
  description = "The name of the S3 bucket"
  value       = aws_s3_bucket.connectfit_bucket.id
}

# 2. 버킷 ARN (ECS Task Role의 IAM Policy에서 Resource 지정용)
output "bucket_arn" {
  description = "The ARN of the S3 bucket"
  value       = aws_s3_bucket.connectfit_bucket.arn
}

# 3. 버킷 도메인 (필요 시 Nginx나 CloudFront 설정용)
output "bucket_domain_name" {
  description = "The bucket domain name"
  value       = aws_s3_bucket.connectfit_bucket.bucket_domain_name
}
