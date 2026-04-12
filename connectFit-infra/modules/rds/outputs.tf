output "db_instance_address" {
  description = "RDS 인스턴스의 연결 주소"
  value       = aws_db_instance.connectfitdb.address
}

output "db_name" {
  value = aws_db_instance.connectfitdb.db_name
}

output "db_username" {
  value = aws_db_instance.connectfitdb.username
}

output "rds_password_arn" {
  value = aws_secretsmanager_secret.db_pass.arn
}
