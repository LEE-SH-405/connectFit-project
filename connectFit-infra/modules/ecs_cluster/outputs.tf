output "cluster_id" {
  value       = aws_ecs_cluster.this.id
  description = "The ID of the ECS Cluster"
}

output "cluster_name" {
  value       = aws_ecs_cluster.this.name
  description = "The Name of the ECS Cluster"
}

output "redis_discovery_arn" {
  value       = aws_service_discovery_service.redis_discovery.arn # namespace가 아닌 service 리소스를 참조
  description = "The ARN of the Service Discovery Service for Redis"
}
