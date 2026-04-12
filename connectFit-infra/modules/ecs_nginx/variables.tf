# 1. AWS 지역 (로그 설정 등에 사용)
variable "aws_region" {
  description = "AWS region for CloudWatch logs"
  type        = string
}

# 2. ECR 이미지 관련
variable "ecr_repository_url" {
  description = "Nginx ECR 리포지토리 URL (태그 제외)"
  type        = string
}

# 3. ECS 클러스터 관련
variable "cluster_id" {
  description = "The ID of the ECS cluster"
  type        = string
}

# 4. IAM Role 관련
variable "ecs_task_execution_role_arn" {
  description = "The ARN of the ECS task execution role (for pulling images and logs)"
  type        = string
}

# 5. ECS Exec 및 컨테이너 내부 프로세스용 Role
variable "nginx_task_role_arn" {
  description = "The ARN of the ECS task role (for SSM/ECS Exec)"
  type        = string
}

# 6. 네트워크 관련
variable "public_subnet_ids" {
  description = "List of public subnet IDs where Nginx will be deployed"
  type        = list(string)
}

variable "nginx_sg_id" {
  description = "Security group ID for the Nginx ECS service"
  type        = string
}

# 7. ALB(로드밸런서) 관련
variable "alb_target_group_arn" {
  description = "The ARN of the ALB target group for Nginx"
  type        = string
}

# 8. NLB 관련 (Nginx가 프록시할 대상)
variable "nlb_dns_name" {
  description = "The DNS name of the Network Load Balancer to proxy requests to"
  type        = string
}

# 추가: ECS 클러스터 이름 (오토스케일링 resource_id 생성에 필요)
variable "cluster_name" {
  description = "The name of the ECS cluster"
  type        = string
}
