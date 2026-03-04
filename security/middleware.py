import logging
import uuid
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from security.models import ApprovalRequest, AllowedIP
from users.models import Device
from .utils import record_audit_log

class ZeroTrustMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.exempt_paths = [
            reverse('login'), 
            '/admin/', 
            '/static/', 
            '/', 
        ]

    def __call__(self, request):
        # [Step 1] 예외 경로 통과 로직 수정
        for path in self.exempt_paths:
            # 정확히 일치하거나, 특정 폴더(/admin/, /static/)로 시작하는 경우만 통과
            if request.path == path or (path != '/' and request.path.startswith(path)):
                return self.get_response(request)
        if request.user.is_authenticated:
            if request.user.is_superuser or getattr(request.user, 'role', None) == 'SUPER':
                return self.get_response(request)
        # [Step 2] 정보 추출
        client_ip = self.get_client_ip(request)
        device_id = request.headers.get('X-Device-ID') or request.COOKIES.get('device_id')

        # [Step 3] 환경 신뢰도 검증
        # 로그인 전이라도 이 IP/기기 자체가 우리 DB에 '승인'된 것인지 확인합니다.
        is_ip_trusted = AllowedIP.objects.filter(ip_address=client_ip, is_active=True).exists()
        is_device_trusted = Device.objects.filter(device_id=device_id, is_approved=True).exists()

        # [시나리오 A] 허가된 환경 (Known Zone)
        if is_ip_trusted and is_device_trusted:
            if request.user.is_authenticated:
                if not self.verify_session_integrity(request, client_ip):
                    request.session.flush()
                    return JsonResponse({"error": "Session anomaly."}, status=401)
                return self.get_response(request)
            else:
                # 아키텍트님의 기획대로: 신뢰 기기니까 로그인하라고 안내 후 이동
                return redirect(f"{reverse('login')}?next={request.path}")

        # [시나리오 B] 인가되지 않은 환경 (Unknown Zone)
        else:
            # 여기서 직접 로직을 짜지 않고, 정의한 메서드를 호출합니다.
            payload = {
                "ip_address": client_ip,
                "device_id": device_id,
                "attempt_path": request.path
            }
            self._trigger_auto_request(request.user, "UNAUTHORIZED_ACCESS", payload)
            
            record_audit_log(request, "BLOCK_UNAUTHORIZED_ENV", level="CRITICAL")
            return JsonResponse({
                "error": "Unapproved environment.",
                "message": "등록되지 않은 환경입니다. 보안팀의 승인을 기다려주세요."
            }, status=403)

    # --- 클래스 내부 종속 메서드 (보안팀 보고) ---
    def _trigger_auto_request(self, user, action_type, payload):
        """내부 로직을 분리하여 관리 (재사용성 및 가독성)"""
        # 익명 사용자일 경우 처리
        maker = user if (user and user.is_authenticated) else None
        
        # 중복 요청 방지 로직 (PENDING 상태인 동일 요청 확인)
        exists = ApprovalRequest.objects.filter(
            maker=maker,
            action_type=action_type,
            status='PENDING',
            payload=payload
        ).exists()

        if not exists:
            ApprovalRequest.objects.create(
                maker=maker,
                action_type=action_type,
                payload=payload,
                reason="미등록 환경 접속 시도 (시스템 자동 감지 및 생성)"
            )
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