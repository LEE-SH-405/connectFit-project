import logging
from django.http import JsonResponse
from django.utils.timezone import now
from django.conf import settings
from .utils import record_audit_log # 뒤에서 만들 유틸리티

logger = logging.getLogger('security')

class ZeroTrustMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 1. IP 검증 및 비인가 접근 로그 기록 [cite: 7, 15]
        print(f"--- [DEBUG] Access Attempt ---")
        print(f"IP: {request.META.get('REMOTE_ADDR')}")
        print(f"X-Forwarded-For: {request.META.get('HTTP_X_FORWARDED_FOR')}")
        print(f"Device ID Header: {request.headers.get('X-Device-ID')}")
        print(f"User: {request.user}")
        print(f"------------------------------")
        client_ip = self.get_client_ip(request)
        # 2. 이미 로그인한 슈퍼유저는 무조건 통과 (긴급 복구용)
        if request.user.is_authenticated and request.user.is_superuser:
            return self.get_response(request)
        if not self.is_trusted_ip(client_ip):
            record_audit_log(request, "UNAUTHORIZED_IP_ACCESS", level="CRITICAL") # 상세 로그 남기기 [cite: 5]
            return JsonResponse({"error": "Access denied."}, status=403)

        if request.user.is_authenticated:
            # 2. 기기 승인 여부 체크 [cite: 8]
            device_id = request.headers.get('X-Device-ID')
            if not self.is_valid_device(request.user, device_id):
                return JsonResponse({"error": "Unapproved device."}, status=403)

            # 3. 세션 무결성 검증 (환경 변화 감지 시 세션 파기) 
            if not self.verify_session_integrity(request, client_ip):
                request.session.flush() # 설계안대로 즉시 세션 파기 
                record_audit_log(request, "SESSION_ANOMALY_DETECTED", level="WARNING")
                return JsonResponse({"error": "Session anomaly. Re-login required."}, status=401)

        return self.get_response(request)

    def get_client_ip(self, request):
        # Nginx의 X-Forwarded-For 헤더를 통한 실제 IP 추출 [cite: 7, 16]
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

    def is_trusted_ip(self, ip):
        # 사내망 및 VPN IP 대역만 허용 (설정 파일에서 관리 권장) [cite: 7]
        return ip in getattr(settings, 'ALLOWED_INTERNAL_IPS', ['127.0.0.1'])

    def is_valid_device(self, user, device_id):
        # 기기 식별 및 승인 여부 확인 [cite: 6, 8]
        if not device_id:
            return False
        return user.devices.filter(device_id=device_id, is_approved=True).exists()
    def verify_session_integrity(self, request, current_ip):
        """
        접속 중 IP나 브라우저 정보(User-Agent)가 변경되었는지 확인합니다. 
        """
        stored_ip = request.session.get('initial_ip')
        stored_ua = request.session.get('initial_ua')
        current_ua = request.META.get('HTTP_USER_AGENT')

        # 처음 로그인 시 정보를 세션에 기록 (로그인 뷰에서 처리해도 됨)
        if not stored_ip or not stored_ua:
            request.session['initial_ip'] = current_ip
            request.session['initial_ua'] = current_ua
            return True

        # 현재 정보와 세션에 저장된 정보 대조
        if stored_ip != current_ip or stored_ua != current_ua:
            return False
            
        return True
    

