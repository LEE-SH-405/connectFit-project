variable "aws_region" {
  description = "인프라를 배포할 AWS 리전"
  type        = string
  default     = "ap-northeast-2" # 서울 리전
}

variable "project_name" {
  description = "프로젝트의 공통 이름"
  type        = string
  default     = "connectFit"
}

variable "vpc_cidr" {
  description = "VPC CIDR 대역"
  type        = string
  default     = "10.0.0.0/16"
}

variable "db_password" {
  description = "RDS 비밀번호"
  type        = string
  default     = "connectfit1234"
  sensitive   = true # 터미널 로그에 비밀번호가 노출되지 않도록 설정
}

variable "s3_bucket_name" {
  default = "connectfit-storage-bucket"
}

variable "key_name" {
  description = "Name of the AWS Key Pair to use for SSH"
  type        = string
  default     = "connectfit-key"
}
#
#
