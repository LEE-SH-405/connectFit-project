# 1. CloudWatch Log Group 생성
resource "aws_cloudwatch_log_group" "nginx_log" {
  name              = "/ecs/connectfit-nginx"
  retention_in_days = 7
}

# 2. ECS Task Definition (Nginx)
resource "aws_ecs_task_definition" "nginx" {
  family                   = "connectfit-nginx"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"

  # 루트 모듈에서 전달받은 IAM Role ARN 사용
  execution_role_arn = var.ecs_task_execution_role_arn
  task_role_arn      = var.nginx_task_role_arn

  container_definitions = jsonencode([
    {
      name      = "nginx"
      # [수정] ecr_repository_url에 직접 :latest를 붙여 항상 최신 이미지를 불러오도록 설정
      image     = "${var.ecr_repository_url}:latest"
      essential = true

      environment = [
        {
          name  = "NLB_DNS_NAME"
          value = var.nlb_dns_name # 이 변수는 루트 모듈에서 넘겨받아야 합니다.
        }
      ]

      portMappings = [
        {
          containerPort = 80
          hostPort      = 80
        }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.nginx_log.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "nginx"
        }
      }
    }
  ])
}

# 3. ECS Service
resource "aws_ecs_service" "nginx" {
  name            = "connectfit-nginx-service"
  cluster         = var.cluster_id
  task_definition = aws_ecs_task_definition.nginx.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  # 베스천 호스트에서 접속 가능하도록 ECS Exec 활성화
  enable_execute_command = true

  network_configuration {
    subnets          = var.public_subnet_ids
    security_groups  = [var.nginx_sg_id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = var.alb_target_group_arn
    container_name   = "nginx"
    container_port   = 80
  }

  # 배포 안정성을 위해 서비스가 정상 상태가 될 때까지 테라폼 대기
  wait_for_steady_state = true
}

# 4. Auto Scaling Target (Nginx Service)
resource "aws_appautoscaling_target" "nginx" {
  max_capacity       = 5
  min_capacity       = 2
  
  # 주의: resource_id에는 클러스터 '이름'이 필요합니다. 
  # 루트 모듈에서 클러스터 이름을 넘겨주는 변수(var.cluster_name)가 필요할 수 있습니다.
  resource_id        = "service/${var.cluster_name}/${aws_ecs_service.nginx.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

# 5. Auto Scaling Policy (CPU 70% Target Tracking)
resource "aws_appautoscaling_policy" "nginx_cpu_policy" {
  name               = "connectfit-nginx-cpu-policy"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.nginx.resource_id
  scalable_dimension = aws_appautoscaling_target.nginx.scalable_dimension
  service_namespace  = aws_appautoscaling_target.nginx.service_namespace

  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    
    target_value       = 70.0
    scale_in_cooldown  = 300  # 스케일 인(축소) 전 대기 시간 (초)
    scale_out_cooldown = 60   # 스케일 아웃(확장) 전 대기 시간 (초)
  }
}
