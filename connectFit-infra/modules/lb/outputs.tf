output "nginx_target_group_arn" {
  description = "ALB의 Target Group ARN을 외부로 노출합니다."
  value       = aws_lb_target_group.alb_tg.arn
}

output "nlb_target_group_arn" {
  value = aws_lb_target_group.nlb_tg.arn
}

output "internal_nlb_dns_name" {
  value = aws_lb.internal_nlb.dns_name
  description = "Nginx가 Django를 찾을 때 사용할 주소"
}

output "alb_arn" {
  description = "WAF 연결을 위해 외부 ALB의 ARN을 노출합니다."
  value       = aws_lb.external_alb.arn
}

output "alb_dns_name" {
  description = "유저가 실제로 접속하는 외부 ALB의 주소 (CSRF 허용용)"
  value       = aws_lb.external_alb.dns_name
}
