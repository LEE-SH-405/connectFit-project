output "vpc_id" {
  description = "생성된 VPC의 ID"
  value       = module.vpc.vpc_id
}

output "public_subnets" {
  description = "생성된 퍼블릭 서브넷 ID 목록"
  value       = module.vpc.public_subnet_ids
}

output "private_subnets" {
  description = "생성된 프라이빗 서브넷 ID 목록"
  value       = module.vpc.private_subnet_ids
}

# Bastion의 퍼블릭 IP 출력
output "bastion_ip" {
  value       = module.bastion.bastion_public_ip
  description = "The public IP address of the bastion host"
}

# 키 파일 저장 경로 안내 (참고용)
output "ssh_key_path" {
  value = "Check ./modules/bastion/connectfit-key.pem"
}

# GitHub Actions에서 사용할 OIDC Role ARN을 터미널에 출력
output "github_actions_role_arn" {
  value       = module.iam.github_actions_role_arn
  description = "ARN of the IAM Role for GitHub Actions (OIDC)"
}
