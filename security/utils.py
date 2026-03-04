from .models import AuditLog

def record_audit_log(request, action, level="INFO", details=None):
    """
    모든 보안 이벤트를 DB에 기록합니다.
    """
    # 1. IP 추출 (Nginx 프록시 대응)
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    ip = x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')
    
    # 2. 디바이스 ID 추출 (Header 우선, 없으면 Cookie 확인)
    # 브라우저 접속자는 헤더가 없으므로 쿠키에서 가져옵니다.
    device_id = request.headers.get('X-Device-ID') or request.COOKIES.get('device_id')
    
    # 3. 로그 생성 (모델 필드에 직접 매핑)
    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        level=level,
        ip_address=ip,
        device_id=device_id or "UNKNOWN_DEVICE", # 둘 다 없으면 UNKNOWN
        user_agent=request.META.get('HTTP_USER_AGENT'),
        details=details or {}
    )