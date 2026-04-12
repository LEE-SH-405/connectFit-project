output "rds_sg_id" {
  value = aws_security_group.rds_sg.id
}

output "django_sg_id" {
  value = aws_security_group.django_sg.id
}

output "alb_sg_id" {
  description = "The ID of the Security Group for the ALB"
  value       = aws_security_group.alb_sg.id 
}

output "bastion_sg_id" {
  value = aws_security_group.bastion_sg.id
}

output "nat_sg_id" {
  value = aws_security_group.nat_sg.id
}

output "nginx_sg_id" {
  value = aws_security_group.nginx_sg.id
}

output "redis_sg_id" {
  value = aws_security_group.redis_sg.id  # 실제 리소스 이름에 맞춰 수정
}

output "efs_sg_id" {
  value = aws_security_group.efs_sg.id
}
