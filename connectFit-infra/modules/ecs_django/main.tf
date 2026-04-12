# 0. Secrets Manager에서 DB 비밀번호 값 가져오기
data "aws_secretsmanager_secret_version" "db_pass" {
  secret_id = var.rds_password_arn # 변수로 받은 ARN을 사용
}

# 1. CloudWatch Log Group
resource "aws_cloudwatch_log_group" "django_log" {
  name              = "/ecs/connectfit-django"
  retention_in_days = 7
}

# 2. ECS Task Definition
resource "aws_ecs_task_definition" "django" {
  family                   = "connectfit-django"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = var.ecs_task_execution_role_arn
  task_role_arn            = var.django_task_role_arn

  # ✅ [추가] 미디어 파일을 위한 볼륨 정의
  volume {
    name = "media_volume"
    efs_volume_configuration {
      file_system_id          = var.efs_id
      root_directory          = "/" # EFS 내부의 /media 디렉토리 사용
      transit_encryption      = "ENABLED"
    }
  }

  container_definitions = jsonencode([
    {
      name      = "django"
      image     = "${var.ecr_repository_url}:latest"
      essential = true

      mountPoints = [
        # ✅ [추가] 장고 컨테이너의 /app/media 경로에 EFS 연결
        {
          sourceVolume  = "media_volume"
          containerPath = "/app/media" # settings.py의 MEDIA_ROOT 경로와 일치해야 함
          readOnly      = false
        }
      ]


      portMappings = [
        {
          containerPort = 8000 # 장고 앱 포트
          hostPort      = 8000
        }
      ]
      environment = [
        {
          name  = "REDIS_URL"
          # 변수를 조합하여 redis://redis.connectfit.local:6379/0 형태를 만듭니다.
          value = "redis://${var.redis_hostname}:6379/0"
        },

        # ✨ [추가] ALB DNS 주소를 장고 환경 변수로 주입
        { name = "CSRF_DOMAIN", value = var.csrf_domain },

        {
          name  = "DATABASE_URL"
          # PostgreSQL을 사용하신다면 postgresql:// 형식을 사용해야 합니다.
          # 로그에서 postgres:// 형식을 사용 중이었으니 아래와 같이 조합합니다.
          value = "postgres://${var.rds_username}:${data.aws_secretsmanager_secret_version.db_pass.secret_string}@${var.rds_hostname}:5432/${var.rds_db_name}"
        },
        { name = "AWS_STORAGE_BUCKET_NAME", value = var.bucket_name }, 
        { name = "AWS_S3_REGION_NAME", value = var.aws_region },
        { name = "DB_HOST",   value = var.rds_hostname },
        { name = "DB_NAME",   value = var.rds_db_name },
        { name = "DB_USER",   value = var.rds_username },
        { name = "DB_PORT",   value = "5432" },
        { name  = "FILE_ENCRYPTION_KEY",   value = "iqMTWWc0R5rPH9zQxapM7_lt51YkTXEQUonYVcaoRmw=" },

        # --- 추가: 슈퍼유저 생성용 변수 ---
        { name = "DJANGO_SUPERUSER_USERNAME", value = "admin" },
        { name = "DJANGO_SUPERUSER_EMAIL",    value = "admin@connectfit.com" }
      ]
      secrets = [
        { name = "DB_PASSWORD", valueFrom = var.rds_password_arn },
        { name = "SECRET_KEY", valueFrom = var.django_secret_key_arn },
        { name = "DJANGO_SUPERUSER_PASSWORD", valueFrom = var.superuser_password_arn }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.django_log.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "django"
        }
      }
    }
  ])
}

# 3. ECS Service
resource "aws_ecs_service" "django" {
  name                   = "connectfit-django-service"
  cluster                = var.cluster_id
  task_definition        = aws_ecs_task_definition.django.arn
  desired_count          = 2
  launch_type            = "FARGATE"
  enable_execute_command = true # ECS Exec 활성화 (Bastion 접속용)
  
  # --- 여기 추가! 마이그레이션 중 헬스체크 실패를 방지합니다 ---
  health_check_grace_period_seconds = 300 

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = [var.app_sg_id]
    assign_public_ip = false # 프라이빗 서브넷이므로 false
  }

  load_balancer {
    target_group_arn = var.nlb_target_group_arn
    container_name   = "django"
    container_port   = 8000
  }
}

# 4. Auto Scaling 설정
resource "aws_appautoscaling_target" "django_target" {
  max_capacity       = 5
  min_capacity       = 2
  resource_id        = "service/${var.cluster_name}/${aws_ecs_service.django.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

# CPU 사용률 70% 기준으로 스케일링
resource "aws_appautoscaling_policy" "django_cpu_policy" {
  name               = "django-cpu-autoscaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.django_target.resource_id
  scalable_dimension = aws_appautoscaling_target.django_target.scalable_dimension
  service_namespace  = aws_appautoscaling_target.django_target.service_namespace

  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    target_value = 70.0
    scale_in_cooldown  = 300  # 스케일 인(축소) 전 대기 시간 (초)
    scale_out_cooldown = 60   # 스케일 아웃(확장) 전 대기 시간 (초)
  }
}
