from .models import AuditLog

def record_audit_log(request, action, level="INFO", details=None):
    """
    모든 보안 이벤트를 DB에 기록합니다. (IP 기반 단일 추적으로 최적화됨)
    """
    # 1. IP 추출 (Nginx 프록시 / AWS ALB 대응)
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    ip = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
    
    # [삭제됨] 디바이스 ID 추출 로직 제거
    
    # 2. 로그 생성 (모델 필드에 직접 매핑)
    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        level=level,
        ip_address=ip,
        # [삭제됨] device_id 필드 제거
        user_agent=request.META.get('HTTP_USER_AGENT'),
        details=details or {}
    )