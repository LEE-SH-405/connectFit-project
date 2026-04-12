variable "aws_region" {
  type = string
}

variable "cluster_id" {
  type = string
}

variable "cluster_name" {
  type = string
}

variable "ecr_repository_url" {
  type = string
}

variable "ecs_task_execution_role_arn" {
  type = string
}

variable "django_task_role_arn" {
  type        = string
  description = "SSM/ECS Exec 권한이 포함된 Role ARN"
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "app_sg_id" {
  type = string
}

variable "nlb_target_group_arn" {
  type        = string
  description = "Django를 향하는 NLB의 타겟 그룹 ARN"
}

variable "rds_hostname" {
  description = "RDS 연결 호스트 주소"
  type        = string
}

variable "rds_db_name" {
  description = "데이터베이스 이름"
  type        = string
}

variable "rds_username" {
  description = "데이터베이스 사용자명"
  type        = string
}

variable "rds_password_arn" {
  description = "Secrets Manager의 DB 패스워드 ARN"
  type        = string
}

variable "django_secret_key_arn" {
  description = "Secrets Manager의 Django Secret Key ARN"
  type        = string
}

variable "redis_hostname" {
  description = "The hostname of the Redis service"
  type        = string
}

variable "superuser_password_arn" {
  description = "Secrets Manager의 Django 슈퍼유저 비밀번호 ARN"
  type        = string
}

variable "efs_id" {
  description = "EFS File System ID for static files"
  type        = string
}

variable "bucket_name" {
  description = "The name of the S3 bucket for static files"
  type        = string
}

variable "bucket_arn" {
  description = "The ARN of the S3 bucket"
  type        = string
}

variable "csrf_domain" {
  description = "CSRF 검증을 통과하기 위한 실제 접속 도메인 (ALB DNS)"
  type        = string
}
