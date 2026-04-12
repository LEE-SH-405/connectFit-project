output "ecs_task_execution_role_arn" {
  value = aws_iam_role.ecs_task_execution_role.arn
}

output "nginx_task_role_arn" {
  value = aws_iam_role.nginx_task_role.arn
}

output "bastion_instance_profile_name" {
  value       = aws_iam_instance_profile.bastion_profile.name
  description = "The name of the IAM instance profile for the bastion host"
}

output "django_task_role_arn" {
  value = aws_iam_role.django_task_role.arn
}

output "django_secret_key_secret_arn" {
  value = aws_secretsmanager_secret.django_secret_key.arn
}

output "superuser_password_arn" {
  value = aws_secretsmanager_secret.django_superuser_password.arn
}

output "github_actions_role_arn" {
  value       = aws_iam_role.github_actions_role.arn
  description = "ARN of the IAM Role for GitHub Actions"
}
