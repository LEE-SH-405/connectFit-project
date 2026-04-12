variable "vpc_id" {
  description = "VPC의 ID"
  type        = string
}

variable "vpc_cidr" {
  description = "VPC의 CIDR 블록"
  type        = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "db_password" {
  sensitive = true
}

variable "rds_sg_id" {
  description = "보안 그룹 ID"
  type        = string
}
