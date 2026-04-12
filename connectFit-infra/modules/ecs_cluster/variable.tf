variable "cluster_name" {
  description = "Name of the ECS Cluster"
  type        = string
  default     = "connectfit-cluster"
}

variable "vpc_id" {
  description = "The ID of the VPC"
  type        = string
}
