variable "vpc_id" {}
variable "private_subnet_ids" {}
variable "public_subnet_ids" {
  type = list(string)
}
variable "ecs_sg_id" {}
variable "efs_sg_id" {
  description = "Security Group ID for EFS"
  type        = string
}
