variable "vpc_id" {
  description = "VPC ID where NAT instance will be created"
  type        = string
}

variable "public_subnet_id" {
  description = "Public subnet ID for NAT instance"
  type        = string
}

variable "nat_sg_id" {
  description = "Security group ID for NAT instance"
  type        = string
}

variable "key_name" {
  description = "Key pair name for SSH access"
  type        = string
}

variable "private_route_table_id" {
  description = "Route table ID for private subnets to update route"
  type        = string
}
