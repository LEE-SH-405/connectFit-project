# ECS 클러스터 생성
resource "aws_ecs_cluster" "this" {
  name = var.cluster_name

  setting {
    name  = "containerInsights"
    value = "enabled" # 서비스별 CPU/메모리 모니터링 활성화
  }

  tags = {
    Name = var.cluster_name
  }
}

# Fargate 용량 제공자 설정 (서버리스 실행 환경)
resource "aws_ecs_cluster_capacity_providers" "this" {
  cluster_name = aws_ecs_cluster.this.name

  capacity_providers = ["FARGATE", "FARGATE_SPOT"] # 비용 절감을 위해 SPOT 추가 가능

  default_capacity_provider_strategy {
    base              = 1
    weight            = 100
    capacity_provider = "FARGATE_SPOT"
  }
}

# 프라이빗 DNS 네임스페이스 생성
resource "aws_service_discovery_private_dns_namespace" "connectfit_dns" {
  name        = "connectfit.local"
  description = "Service discovery for connectfit containers"
  vpc         = var.vpc_id
}

# 레디스용 서비스 등록
resource "aws_service_discovery_service" "redis_discovery" {
  name = "redis"

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.connectfit_dns.id
    dns_records {
      ttl  = 60
      type = "A"
    }
  }

  health_check_custom_config {
    failure_threshold = 1
  }
}
