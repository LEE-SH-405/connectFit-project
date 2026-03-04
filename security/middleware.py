import logging
import uuid
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings
from security.models import ApprovalRequest, AllowedIP
from users.models import Device
from .utils import record_audit_log

logger = logging.getLogger('security')

class ZeroTrustMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # 1. 보안 체크를 건너뛸 화이트리스트 (메인, 로그인, 정적 파일 등)
        self.exempt_paths = [
            reverse('login'), 
            '/admin/', 
            '/static/', 
            '/media/',
            # 메인 홈페이지 경로가 '/' 라면 추가
            '/', 
        ]

    def __call__(self, request):
        # [Step 1] 예외 경로 하이패스 (로그인 페이지 등은 누구나 접근 가능)
        if any(request.path == path or request.path.startswith(path) for path in self.exempt_paths):
            return self.get_response(request)

        # [Step 2] 환경 정보 추출 (기존 로직 유지)
        client_ip = self.get_client_ip(request)
        header_device_id = request.headers.get('X-Device-ID')
        cookie_device_id = request.COOKIES.get('device_id')
        device_id = header_device_id or cookie_device_id

        # [Step 3] 환경 신뢰도 검증 (IP 및 기기 등록 여부)
        # 이제 DB에 등록된 AllowedIP와 Device를 기준으로 판별합니다.
        is_ip_trusted = AllowedIP.objects.filter(ip_address=client_ip, is_active=True).exists()
        is_device_trusted = Device.objects.filter(device_id=device_id, is_approved=True).exists()

        # [시나리오 A] 허가된 환경 (IP & 기기 모두 승인됨)
        if is_ip_trusted and is_device_trusted:
            if request.user.is_authenticated:
                # 세션 무결성 검증 (기존 로직 유지)
                if not self.verify_session_integrity(request, client_ip):
                    request.session.flush()
                    record_audit_log(request, "SESSION_ANOMALY", level="WARNING")
                    return JsonResponse({"error": "Session anomaly. Re-login required."}, status=401)
                return self.get_response(request)
            else:
                # 환경은 신뢰할 수 있으나 로그인이 안 된 경우 -> 로그인 페이지로 안내
                return redirect(f"{reverse('login')}?next={request.path}")

        # [시나리오 B] 인가되지 않은 환경 (신규 접속 혹은 위협)
        else:
            # 1. 자동 승인 요청 생성 (보안팀 알람용)
            # 이미 펜딩 중인 동일 요청이 있다면 새로 만들지 않습니다.
            ApprovalRequest.objects.get_or_create(
                maker=request.user if request.user.is_authenticated else None,
                action_type="UNAUTHORIZED_ACCESS_ATTEMPT",
                details={
                    "ip_address": client_ip,
                    "device_id": device_id,
                    "path": request.path
                },
                status='PENDING'
            )
            
            # 2. 감사 로그 기록 및 차단 응답
            record_audit_log(request, "BLOCK_UNAUTHORIZED_ENVIRONMENT", level="CRITICAL")
            return JsonResponse({
                "error": "Unapproved environment.",
                "message": "등록되지 않은 기기나 IP입니다. 보안팀에 승인 요청이 자동 접수되었습니다."
            }, status=403)

    # --- 유틸리티 메서드들 (기존과 동일) ---
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        return x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')

    def verify_session_integrity(self, request, current_ip):
        stored_ip = request.session.get('initial_ip')
        stored_ua = request.session.get('initial_ua')
        current_ua = request.META.get('HTTP_USER_AGENT')
        if not stored_ip or not stored_ua:
            request.session['initial_ip'] = current_ip
            request.session['initial_ua'] = current_ua
            return True
        return stored_ip == current_ip and stored_ua == current_ua