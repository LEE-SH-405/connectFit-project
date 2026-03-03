from .models import AuditLog

def record_audit_log(request, action, level="INFO", details=None):
    """
    모든 보안 이벤트를 DB에 기록합니다. 
    """
    # Nginx 프록시 환경 고려 IP 추출 [cite: 7, 16]
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    ip = x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')
    
    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        level=level,
        ip_address=ip,
        device_id=request.headers.get('X-Device-ID'),
        user_agent=request.META.get('HTTP_USER_AGENT'),
        details=details or {}
    )