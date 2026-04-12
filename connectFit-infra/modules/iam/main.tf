# 1. ECS Task Execution Role (공통: ECR 이미지 풀, CloudWatch 로그 기록용)
resource "aws_iam_role" "ecs_task_execution_role" {
  name = "connectfit-ecs-task-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "execution_policy" {
  role       = aws_iam_role.ecs_task_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# 2. ECS Exec 전용 정책 (Nginx와 Django가 공유해서 사용)
resource "aws_iam_policy" "ecs_exec_policy" {
  name        = "connectfit-ecs-exec-policy"
  description = "Policy to allow ECS Exec via SSM Messages"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "ssmmessages:CreateControlChannel",
        "ssmmessages:CreateDataChannel",
        "ssmmessages:OpenControlChannel",
        "ssmmessages:OpenDataChannel"
      ]
      Resource = "*"
    }]
  })
}

# 3. Nginx 전용 Task Role
resource "aws_iam_role" "nginx_task_role" {
  name = "connectfit-nginx-task-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "nginx_exec_attach" {
  role       = aws_iam_role.nginx_task_role.name
  policy_arn = aws_iam_policy.ecs_exec_policy.arn
}

# 4. Django 전용 Task Role
resource "aws_iam_role" "django_task_role" {
  name = "connectfit-django-task-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
    }]
  })
}

# 장고 태스크에도 ECS Exec 권한 부여
resource "aws_iam_role_policy_attachment" "django_exec_attach" {
  role       = aws_iam_role.django_task_role.name
  policy_arn = aws_iam_policy.ecs_exec_policy.arn
}

# 5. Bastion용 IAM Role (이전과 동일)
resource "aws_iam_role" "bastion_role" {
  name = "connectfit-bastion-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ecs_full_access" {
  role       = aws_iam_role.bastion_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonECS_FullAccess"
}

resource "aws_iam_instance_profile" "bastion_profile" {
  name = "connectfit-bastion-profile"
  role = aws_iam_role.bastion_role.name
}

# 6. Secrets Manager 읽기 권한 정책
resource "aws_iam_policy" "secrets_policy" {
  name        = "connectfit-secrets-read-policy"
  description = "Allow ECS to read secrets from Secrets Manager"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "secretsmanager:GetSecretValue"
      Resource = "*" # 보안을 위해 나중에 특정 ARN으로 제한하는 것이 좋습니다.
    }]
  })
}

# 7. Execution Role에 시크릿 정책 연결
resource "aws_iam_role_policy_attachment" "execution_secrets_attach" {
  role       = aws_iam_role.ecs_task_execution_role.name
  policy_arn = aws_iam_policy.secrets_policy.arn
}

# 1. 시크릿 상자 생성 (기존 코드)
resource "aws_secretsmanager_secret" "django_secret_key" {
  name        = "connectfit/django/secret-key-${formatdate("YYYYMMDDHHmmss", timestamp())}"
  description = "Secret key for Django application"

  lifecycle {
    ignore_changes = [name]
  }
}

# 2. [추가] 시크릿 내용물(초기값) 생성 
# 이 코드가 없으면 "ResourceNotFoundException" 에러가 발생합니다.
resource "aws_secretsmanager_secret_version" "django_secret_key_val" {
  secret_id     = aws_secretsmanager_secret.django_secret_key.id
  # 초기 임시 값을 넣습니다. (배포 후 AWS 콘솔에서 실제 키로 변경 가능)
  secret_string = "django-insecure-connectfit-default-key-2026" 
}

# 1. 슈퍼유저 비밀번호용 시크릿 상자 생성
resource "aws_secretsmanager_secret" "django_superuser_password" {
  name        = "connectfit/django/superuser-password-${formatdate("YYYYMMDDHHmmss", timestamp())}"
  description = "Password for Django admin superuser"

  lifecycle {
    ignore_changes = [name]
  }
}

# 2. 슈퍼유저 비밀번호 초기값 설정 (요청하신 admin1234 적용)
resource "aws_secretsmanager_secret_version" "superuser_password_val" {
  secret_id     = aws_secretsmanager_secret.django_superuser_password.id
  secret_string = "admin1234" # 초기 비밀번호 설정
}

# 8. Django S3 접근 정책 (Resource 부분을 변수로 변경)
resource "aws_iam_policy" "django_s3_access" {
  name        = "connectfit-django-s3-policy"
  description = "Allow Django to upload static files to S3"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action   = ["s3:PutObject", "s3:PutObjectAcl", "s3:GetObject", "s3:ListBucket", "s3:DeleteObject"]
        Effect   = "Allow"
        Resource = [
          var.bucket_arn,           # 수정됨
          "${var.bucket_arn}/*"     # 수정됨
        ]
      }
    ]
  })
}

# 9. [추가] Django Task Role에 S3 정책 연결 (핵심!)
resource "aws_iam_role_policy_attachment" "django_s3_attach" {
  role       = aws_iam_role.django_task_role.name
  policy_arn = aws_iam_policy.django_s3_access.arn
}

# 10. GitHub OIDC Provider 생성 (AWS 계정 내에 1개만 존재해야 합니다)
resource "aws_iam_openid_connect_provider" "github_actions" {
  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  
  # GitHub OIDC의 공식 인증서 지문(Thumbprint)입니다.
  thumbprint_list = [
    "6938fd4d98bab03faadb97b34396831e3780aea1", 
    "1c58a3a8518e8759bf075b76b750d4f2df264fcd"
  ]
}

# 11. GitHub Actions가 Assume(빌려 쓸) IAM Role 생성
resource "aws_iam_role" "github_actions_role" {
  name = "connectfit-github-actions-deploy-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRoleWithWebIdentity"
      Effect = "Allow"
      Principal = {
        Federated = aws_iam_openid_connect_provider.github_actions.arn
      }
      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        }
        StringLike = {
          # 정확히 이 레포지토리의 main 브랜치에서 실행되는 액션만 이 역할을 빌려 쓸 수 있습니다.
          "token.actions.githubusercontent.com:sub" = "repo:seyoung927/connectfit_2nd:ref:refs/heads/main"
        }
      }
    }]
  })
}

# 12. GitHub Actions Role에 필요한 권한(Policy) 부여
resource "aws_iam_policy" "github_actions_policy" {
  name        = "connectfit-github-actions-deploy-policy"
  description = "Permissions for GitHub Actions to deploy to ECR and ECS"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # ECR 로그인 및 이미지 푸시/삭제 권한
        Effect = "Allow"
        Action = [
          "ecr:GetAuthorizationToken",
          "ecr:BatchCheckLayerAvailability",
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage",
          "ecr:InitiateLayerUpload",
          "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload",
          "ecr:PutImage",
          "ecr:BatchDeleteImage"
        ]
        Resource = "*" 
      },
      {
        # ECS 서비스 업데이트 권한 (롤링 업데이트용)
        Effect = "Allow"
        Action = [
          "ecs:UpdateService",
          "ecs:DescribeServices"
        ]
        Resource = "*" 
      },
      {
        # ECS가 컨테이너를 실행할 때 Task Role 등을 가져갈 수 있도록 PassRole 권한 허용
        Effect = "Allow"
        Action = "iam:PassRole"
        Resource = "*" 
      }
    ]
  })
}

# 13. Role과 Policy 연결
resource "aws_iam_role_policy_attachment" "github_actions_attach" {
  role       = aws_iam_role.github_actions_role.name
  policy_arn = aws_iam_policy.github_actions_policy.arn
}

