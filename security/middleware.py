import logging
from django.http import JsonResponse
from django.utils.timezone import now
from django.conf import settings
from .utils import record_audit_log # 뒤에서 만들 유틸리티
import uuid

logger = logging.getLogger('security')

class ZeroTrustMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 1. 디바이스 ID 추출 전략 (Header 우선, Cookie 차선)
        # 브라우저 접속 시 헤더가 없어도 쿠키가 있다면 식별이 가능해집니다.
        header_device_id = request.headers.get('X-Device-ID')
        cookie_device_id = request.COOKIES.get('device_id')
        device_id = header_device_id or cookie_device_id

        # [DEBUG] 로그 출력
        print(f"--- [DEBUG] Access Attempt ---")
        print(f"IP: {request.META.get('REMOTE_ADDR')}")
        print(f"Device ID (Final): {device_id}")
        print(f"User: {request.user}")
        print(f"------------------------------")

        client_ip = self.get_client_ip(request)

        # 2. 예외 처리: 슈퍼유저 및 특정 경로(예: 어드민) 하이패스
        if request.path.startswith('/admin/'):
            return self.get_response(request)
            
        if request.user.is_authenticated and request.user.is_superuser:
            return self.get_response(request)

        # 3. IP 검증
        if not self.is_trusted_ip(client_ip):
            from .utils import record_audit_log
            record_audit_log(request, "UNAUTHORIZED_IP_ACCESS", level="CRITICAL")
            return JsonResponse({"error": "Access denied."}, status=403)

        # 4. 로그인 유저 대상 보안 체크
        if request.user.is_authenticated:
            # 기기 승인 여부 체크 (이제 device_id는 쿠키 값일 수도 있음)
            if not self.is_valid_device(request.user, device_id):
                return JsonResponse({"error": "Unapproved device."}, status=403)

            # 세션 무결성 검증
            if not self.verify_session_integrity(request, client_ip):
                request.session.flush()
                from .utils import record_audit_log
                record_audit_log(request, "SESSION_ANOMALY_DETECTED", level="WARNING")
                return JsonResponse({"error": "Session anomaly. Re-login required."}, status=401)

        # 5. 응답 객체 생성 및 쿠키 발급
        response = self.get_response(request)

        # 브라우저에 device_id 쿠키가 없다면 새로 발급 (이름표 달아주기)
        if not cookie_device_id:
            # 이미 헤더로 온 ID가 있다면 그걸 쓰고, 아예 없으면 새로 생성
            new_id = header_device_id or str(uuid.uuid4())[:8]
            response.set_cookie(
                'device_id', 
                new_id, 
                max_age=31536000, # 1년 유지
                httponly=True,    # JS에서 접근 불가 (보안)
                samesite='Lax'
            )
        
        return response    
        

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
    

