# Redis 서비스의 Cloud Map 정규화된 도메인 이름(FQDN)을 내보냅니다.
output "redis_hostname" {
  value = "redis.${var.namespace}.local" # 예: redis.connectfit.local
}
