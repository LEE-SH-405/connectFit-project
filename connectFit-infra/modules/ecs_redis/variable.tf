variable "aws_region" {
  type = string
}

variable "cluster_id" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "redis_sg_id" {
  type = string
}

variable "redis_discovery_arn" {
  type = string
}

variable "ecs_task_execution_role_arn" {
  type = string
}

variable "namespace" {
  description = "Service discovery namespace (e.g., connectfit)"
  type        = string
  default     = "connectfit" # 기본값 설정 가능
}
