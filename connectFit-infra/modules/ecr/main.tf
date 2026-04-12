# 1. ECR 리포지토리 생성 (Nginx, Django 각각 생성)
resource "aws_ecr_repository" "connectfit_repos" {
  for_each             = toset(["nginx", "django"]) # 리스트에 담긴 이름만큼 반복 생성
  name                 = "connectfit-${each.key}"    # connectfit-nginx, connectfit-django 생성
  image_tag_mutability = "MUTABLE"
  force_delete         = true                       # ECR 내부에 이미지가 있어도 강제 삭제 허용

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "connectfit-ecr-${each.key}"
  }
}

# 2. ECR 생명주기 정책 (각 리포지토리에 모두 적용)
resource "aws_ecr_lifecycle_policy" "connectfit_policy" {
  for_each   = aws_ecr_repository.connectfit_repos # 생성된 모든 리포지토리에 적용
  repository = each.value.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 5 images for cost saving"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 5
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}
