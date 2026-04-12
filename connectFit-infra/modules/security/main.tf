# ==========================================
# 1. 보안 그룹 '껍데기'들 정의 (리소스 생성)
# ==========================================

resource "aws_security_group" "alb_sg" {
  name   = "connectfit-alb-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-alb-sg" }
}

resource "aws_security_group" "nlb_sg" {
  name   = "connectfit-nlb-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-nlb-sg" }
}

resource "aws_security_group" "nginx_sg" {
  name   = "connectfit-nginx-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-nginx-sg" }
}

resource "aws_security_group" "django_sg" {
  name   = "connectfit-django-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-django-sg" }
}

resource "aws_security_group" "rds_sg" {
  name   = "connectfit-rds-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-rds-sg" }
}

resource "aws_security_group" "bastion_sg" {
  name   = "connectfit-bastion-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-bastion-sg" }
}

resource "aws_security_group" "nat_sg" {
  name   = "connectfit-nat-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-nat-sg" }
}

resource "aws_security_group" "redis_sg" {
  name   = "connectfit-redis-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-redis-sg" }
}

resource "aws_security_group" "efs_sg" {
  name   = "connectfit-efs-sg"
  vpc_id = var.vpc_id
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = "connectfit-efs-sg" }
}


# ==========================================
# 2. 보안 그룹 '규칙' 정의 (의존성 해결 및 트래픽 허용)
# ==========================================

# --- ALB 규칙 ---
resource "aws_security_group_rule" "alb_http_ingress" {
  type              = "ingress"
  from_port         = 80
  to_port           = 80
  protocol          = "tcp"
  cidr_blocks       = ["0.0.0.0/0"]
  security_group_id = aws_security_group.alb_sg.id
}

resource "aws_security_group_rule" "alb_https_ingress" {
  type              = "ingress"
  from_port         = 443
  to_port           = 443
  protocol          = "tcp"
  cidr_blocks       = ["0.0.0.0/0"]
  security_group_id = aws_security_group.alb_sg.id
}

# --- NLB 규칙 ---
resource "aws_security_group_rule" "nlb_from_nginx" {
  type                     = "ingress"
  from_port                = 8000
  to_port                  = 8000
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.nginx_sg.id
  security_group_id        = aws_security_group.nlb_sg.id
}

resource "aws_security_group_rule" "nlb_from_vpc" {
  type              = "ingress"
  from_port         = 8000
  to_port           = 8000
  protocol          = "tcp"
  cidr_blocks       = [var.vpc_cidr]
  security_group_id = aws_security_group.nlb_sg.id
}

# --- Nginx 규칙 ---
resource "aws_security_group_rule" "nginx_from_alb" {
  type                     = "ingress"
  from_port                = 80
  to_port                  = 80
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.alb_sg.id
  security_group_id        = aws_security_group.nginx_sg.id
}

# --- Django 규칙 ---
resource "aws_security_group_rule" "django_from_nginx" {
  type                     = "ingress"
  from_port                = 8000
  to_port                  = 8000
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.nginx_sg.id
  security_group_id        = aws_security_group.django_sg.id
}

resource "aws_security_group_rule" "django_from_vpc" {
  type              = "ingress"
  from_port         = 8000
  to_port           = 8000
  protocol          = "tcp"
  cidr_blocks       = [var.vpc_cidr]
  security_group_id = aws_security_group.django_sg.id
}

# --- Bastion Host 규칙 ---
resource "aws_security_group_rule" "bastion_ssh_ingress" {
  type              = "ingress"
  from_port         = 22
  to_port           = 22
  protocol          = "tcp"
  cidr_blocks       = ["0.0.0.0/0"] # 권장: 본인 IP 대역으로 축소 예: "211.x.x.x/32"
  security_group_id = aws_security_group.bastion_sg.id
}

# --- NAT Instance 규칙 ---
resource "aws_security_group_rule" "nat_ssh_from_bastion" {
  type                     = "ingress"
  from_port                = 22
  to_port                  = 22
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.bastion_sg.id
  security_group_id        = aws_security_group.nat_sg.id
}

resource "aws_security_group_rule" "nat_traffic_from_vpc" {
  type              = "ingress"
  from_port         = 0
  to_port           = 0
  protocol          = "-1"
  cidr_blocks       = [var.vpc_cidr]
  security_group_id = aws_security_group.nat_sg.id
}

# --- 데이터베이스 및 캐시 규칙 ---
resource "aws_security_group_rule" "rds_from_django" {
  type                     = "ingress"
  from_port                = 5432
  to_port                  = 5432
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.django_sg.id
  security_group_id        = aws_security_group.rds_sg.id
}

resource "aws_security_group_rule" "redis_from_django" {
  type                     = "ingress"
  from_port                = 6379
  to_port                  = 6379
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.django_sg.id
  security_group_id        = aws_security_group.redis_sg.id
}

# --- efs 규칙 ---
# efs 장고 규칙
resource "aws_security_group_rule" "efs_ingress" {
  type                     = "ingress"
  from_port                = 2049
  to_port                  = 2049
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.django_sg.id
  security_group_id        = aws_security_group.efs_sg.id
}

# ==========================================
# 3. 상태 이동 (State Migration) 블록
# ==========================================
moved {
  from = module.efs.aws_security_group.efs_sg
  to   = module.security.aws_security_group.efs_sg
}
