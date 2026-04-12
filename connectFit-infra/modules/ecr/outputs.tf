# 1. 모든 리포지토리의 URL을 Map 형태로 출력
output "repository_urls" {
  description = "The URLs of the ECR repositories (nginx, django)"
  value       = { for k, v in aws_ecr_repository.connectfit_repos : k => v.repository_url }
  # 출력 예시: { "django" = "123.dkr.ecr.ap-northeast-2.amazonaws.com/connectfit-django", "nginx" = "..." }
}

# 2. 모든 리포지토리의 ARN을 Map 형태로 출력
output "repository_arns" {
  description = "The ARNs of the ECR repositories"
  value       = { for k, v in aws_ecr_repository.connectfit_repos : k => v.arn }
}
