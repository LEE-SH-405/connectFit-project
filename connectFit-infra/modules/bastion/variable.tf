variable "public_subnet_id" {
  description = "The ID of the public subnet"
  type        = string
}

variable "bastion_sg_id" {
  description = "The ID of the security group for bastion"
  type        = string
}

variable "bastion_instance_profile_name" {
  description = "The name of the IAM instance profile for the bastion host"
  type        = string
}
