resource "aws_ecs_task_definition" "redis" {
  family                   = "connectfit-redis"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = var.ecs_task_execution_role_arn

  container_definitions = jsonencode([
    {
      name      = "redis"
      image     = "redis:7-alpine" # 가장 가벼운 공식 이미지
      essential = true
      portMappings = [{ containerPort = 6379, hostPort = 6379 }]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = "/ecs/connectfit-redis"
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "redis"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "redis" {
  name            = "connectfit-redis-service"
  cluster         = var.cluster_id
  task_definition = aws_ecs_task_definition.redis.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = [var.redis_sg_id]
    assign_public_ip = false
  }

  # 서비스 디스커버리 연결 (이 부분이 핵심입니다)
  service_registries {
    registry_arn = var.redis_discovery_arn
  }
}

# CloudWatch 로그 그룹 생성 리소스 추가
resource "aws_cloudwatch_log_group" "redis_log_group" {
  name              = "/ecs/connectfit-redis"
  
  # (선택 사항) 로그가 무한정 쌓이는 것을 방지하기 위해 보관 기간(일)을 설정하는 것을 권장합니다.
  retention_in_days = 1 
}
