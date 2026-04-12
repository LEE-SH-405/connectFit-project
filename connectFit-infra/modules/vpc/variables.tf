variable "vpc_name" {
  description = "VPC의 이름"
  type        = string
  default     = "connectFit-vpc"
}

variable "vpc_cidr" {
  description = "VPC CIDR 블록"
  type        = string
  default     = "10.0.0.0/16"
}

variable "igw_name" {
  description = "인터넷 게이트웨이 이름"
  type        = string
  default     = "connectFit-IGW"
}

