# --- ALB (External) ---
resource "aws_lb" "external_alb" {
  name               = "connectfit-alb"
  internal           = false # 퍼블릭
  load_balancer_type = "application"
  security_groups    = [var.alb_sg_id]
  subnets            = var.public_subnet_ids # 퍼블릭 서브넷 사용

  tags = { Name = "connectfit-alb" }
}

resource "aws_lb_target_group" "alb_tg" {
  name     = "connectfit-alb-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = var.vpc_id
  target_type = "ip"

health_check {
    protocol            = "HTTP"
    path                = "/health/"  # [수정] 기본값 / 에서 /health/ 로 변경
    port                = "traffic-port"
    healthy_threshold   = 3
    unhealthy_threshold = 3
    timeout             = 5
    interval            = 30
    matcher             = "200"
  }
}

resource "aws_lb_listener" "alb_listener" {
  load_balancer_arn = aws_lb.external_alb.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.alb_tg.arn
  }
}

# --- NLB (Internal) ---
resource "aws_lb" "internal_nlb" {
  name               = "connectfit-nlb"
  internal           = true # 프라이빗
  load_balancer_type = "network"
  subnets            = var.private_subnet_ids # 프라이빗 서브넷 사용
  # security_groups  = [var.nlb_sg_id] # 필요한 경우 추가

  tags = { Name = "connectfit-nlb" }
}

resource "aws_lb_target_group" "nlb_tg" {
  name     = "connectfit-nlb-tg"
  port     = 8000 # 예시 포트
  protocol = "TCP"
  vpc_id   = var.vpc_id
  target_type = "ip"

  health_check {
    protocol = "TCP" # NLB는 TCP 헬스체크가 기본
    port     = "8000"
    interval            = 30  # 30초마다 체크
    healthy_threshold   = 2  # 2번 연속 성공 시 정상
    unhealthy_threshold = 10  # 10번 연속 실패 시 비정상
  }
}



resource "aws_lb_listener" "nlb_listener" {
  load_balancer_arn = aws_lb.internal_nlb.arn
  port              = "8000"
  protocol          = "TCP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.nlb_tg.arn
  }
}
