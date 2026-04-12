# 1. 테라폼 설정 (버전 관리)
terraform {
  required_version = ">= 1.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# 2. AWS 프로바이더 설정
provider "aws" {
  region = var.aws_region
}

# 3. VPC 모듈 호출
module "vpc" {
  source = "./modules/vpc"

  # 모듈 내부 variables.tf에 전달할 값들
  vpc_name = "${var.project_name}-vpc"
  vpc_cidr = var.vpc_cidr
  igw_name = "${var.project_name}-IGW"
}

# 4. 보안 그룹 생성 (VPC ID 전달)
module "security" {
  source = "./modules/security"
  vpc_id = module.vpc.vpc_id
  vpc_cidr = module.vpc.vpc_cidr
}

# 5. RDS 생성 (VPC의 서브넷 + 보안 그룹의 SG ID 전달)
module "rds" {
  source             = "./modules/rds"
  vpc_id             = module.vpc.vpc_id
  vpc_cidr           = "10.0.0.0/16"
  private_subnet_ids = module.vpc.private_subnet_ids
  rds_sg_id          = module.security.rds_sg_id # 보안 모듈의 아웃풋 사용
  db_password        = var.db_password
}

# 6. S3 추가
module "s3" {
  source      = "./modules/s3"
}

# 7. ECR(도커 이미지 저장소) 추가
module "ecr" {
  source = "./modules/ecr"
}

# 8. 로드밸런서 추가
module "lb" {
  source             = "./modules/lb"
  vpc_id             = module.vpc.vpc_id
  public_subnet_ids  = module.vpc.public_subnet_ids
  private_subnet_ids = module.vpc.private_subnet_ids
  alb_sg_id          = module.security.alb_sg_id
  # nlb_sg_id        = module.security.nlb_sg_id
}

# 9. IAM 모듈 먼저 호출
module "iam" {
  source = "./modules/iam"
  bucket_arn = module.s3.bucket_arn
}

# 10. bastion_host 생성
module "bastion" {
  source           = "./modules/bastion"
  public_subnet_id = module.vpc.public_subnet_ids[0] # 첫 번째 퍼블릭 서브넷에 생성
  bastion_sg_id    = module.security.bastion_sg_id
  bastion_instance_profile_name = module.iam.bastion_instance_profile_name
}

# 11. nat instance 생성
module "nat" {
  source           = "./modules/nat"
  vpc_id           = module.vpc.vpc_id
  public_subnet_id = module.vpc.public_subnet_ids[0]
  nat_sg_id        = module.security.nat_sg_id
  key_name         = "connectfit-key"
  private_route_table_id = module.vpc.private_route_table_id
}

# 12. 클러스터 생성
module "ecs_cluster" {
  source       = "./modules/ecs_cluster"
  cluster_name = "connectfit-cluster"
  vpc_id       = module.vpc.vpc_id
}

# 13. Django_ecs 생성
module "ecs_django" {
  source              = "./modules/ecs_django"
  bucket_name     = module.s3.bucket_name
  bucket_arn      = module.s3.bucket_arn
  redis_hostname = module.ecs_redis.redis_hostname # Redis 모듈의 아웃풋을 Django 인풋으로!
  aws_region          = var.aws_region
  cluster_id          = module.ecs_cluster.cluster_id
  cluster_name        = module.ecs_cluster.cluster_name
  ecr_repository_url  = module.ecr.repository_urls["django"]
  
  # ✨ lb 모듈에서 뽑아낸 ALB DNS 주소를 장고의 csrf_domain으로 전달!
  csrf_domain = module.lb.alb_dns_name
    
  # IAM 및 네트워크
  ecs_task_execution_role_arn = module.iam.ecs_task_execution_role_arn
  django_task_role_arn        = module.iam.django_task_role_arn # SSM 권한 포함 필수
  private_subnet_ids          = module.vpc.private_subnet_ids
  app_sg_id                   = module.security.django_sg_id
  
  # NLB 연결
  nlb_target_group_arn = module.lb.nlb_target_group_arn

  # RDS 관련 정보 (이미 생성된 RDS 모듈의 output을 사용하거나 직접 입력)
  rds_hostname     = module.rds.db_instance_address # RDS 모듈의 output 참조
  rds_db_name      = module.rds.db_name             # "connectfitdb"
  rds_username     = module.rds.db_username         # "cf_deployer"
  rds_password_arn = module.rds.rds_password_arn

  # Secrets Manager ARN 
  # (이 ARN들은 iam 모듈이나 직접 생성한 리소스에서 가져와야 합니다)
  django_secret_key_arn  = module.iam.django_secret_key_secret_arn
  superuser_password_arn = module.iam.superuser_password_arn
  efs_id                 = module.efs.efs_id
  depends_on             = [module.rds, module.lb, module.nat, module.ecs_redis]  
}

# 14. redis_ecs 생성
module "ecs_redis" {
  source                      = "./modules/ecs_redis"
  aws_region                  = var.aws_region
  cluster_id                  = module.ecs_cluster.cluster_id
  private_subnet_ids          = module.vpc.private_subnet_ids
  redis_sg_id                 = module.security.redis_sg_id
  redis_discovery_arn         = module.ecs_cluster.redis_discovery_arn
  ecs_task_execution_role_arn = module.iam.ecs_task_execution_role_arn
}

# 15. nginx_ecs 생성
module "ecs_nginx" {
  source                      = "./modules/ecs_nginx"
  aws_region                  = "ap-northeast-2" # 혹은 var.aws_region
  ecr_repository_url          = module.ecr.repository_urls["nginx"]
  cluster_id                  = module.ecs_cluster.cluster_id
  ecs_task_execution_role_arn = module.iam.ecs_task_execution_role_arn
  nginx_task_role_arn         = module.iam.nginx_task_role_arn
  public_subnet_ids           = module.vpc.public_subnet_ids
  nginx_sg_id                 = module.security.nginx_sg_id
  alb_target_group_arn        = module.lb.nginx_target_group_arn
  nlb_dns_name                = module.lb.internal_nlb_dns_name
  cluster_name                = module.ecs_cluster.cluster_name
  depends_on                  = [module.lb, module.ecs_django]
}

# 16. efs 생성
module "efs" {
  source = "./modules/efs"

  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  public_subnet_ids  = module.vpc.public_subnet_ids
  efs_sg_id          = module.security.efs_sg_id
  ecs_sg_id          = module.security.django_sg_id
}

# 17. waf 설정
module "waf" {
  source  = "./modules/waf"
  alb_arn = module.lb.alb_arn
}
