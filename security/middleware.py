import logging
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from security.models import ApprovalRequest, AllowedIP
# Device 모델과 uuid 모듈은 이제 사용하지 않으므로 제거했습니다.
from .utils import record_audit_log
from django.utils.deprecation import MiddlewareMixin

class ZeroTrustMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.exempt_paths = [
            reverse('login'), 
            '/admin/', 
            '/static/', 
            '/', 
            '/health/',
        ]

    def __call__(self, request):
        # [Step 1] 예외 경로 통과
        for path in self.exempt_paths:
            if request.path == path or (path != '/' and request.path.startswith(path)):
                return self.get_response(request)
                
        # [Step 1.5] 슈퍼유저/최고관리자 프리패스
        if request.user.is_authenticated:
            if request.user.is_superuser or getattr(request.user, 'role', None) == 'SUPER':
                return self.get_response(request)

        # [Step 2] 정보 추출 (오직 IP만)
        client_ip = self.get_client_ip(request)

        # [Step 3] 환경 신뢰도 검증 (IP만 확인)
        is_ip_trusted = AllowedIP.objects.filter(ip_address=client_ip, is_active=True).exists()

        # [시나리오 A] 허가된 환경 (Known Zone)
        if is_ip_trusted:
            if request.user.is_authenticated:
                if not self.verify_session_integrity(request, client_ip):
                    request.session.flush()
                    return JsonResponse({"error": "Session anomaly."}, status=401)
                return self.get_response(request)
            else:
                return redirect(f"{reverse('login')}?next={request.path}")

        # [시나리오 B] 인가되지 않은 환경 (Unknown Zone)
        else:
            # payload에서 device_id를 완전히 제거했습니다.
            payload = {
                "ip_address": client_ip,
                "user_id": request.user.id if request.user.is_authenticated else None,
                "attempt_path": request.path
            }
            self._trigger_auto_request(request.user, "UNAUTHORIZED_ACCESS", payload)
            
            record_audit_log(request, "BLOCK_UNAUTHORIZED_ENV", level="CRITICAL")
            return JsonResponse({
                "error": "Unapproved environment.",
                "message": f"등록되지 않은 IP({client_ip})입니다. 보안팀의 승인을 기다려주세요."
            }, status=403)

    # --- 클래스 내부 종속 메서드 ---
    def _trigger_auto_request(self, user, action_type, payload):
        maker = user if (user and user.is_authenticated) else None
        
        # [핵심 수정] 중복 요청 완벽 차단 로직
        # 이전에는 payload 전체(경로 포함)를 비교해서 경로가 다르면 중복 생성되었습니다.
        # 이제는 '해당 IP'로 대기 중인 요청이 있는지만 검사합니다.
        exists = ApprovalRequest.objects.filter(
            action_type=action_type,
            status='PENDING',
            payload__ip_address=payload.get('ip_address')
        ).exists()

        if not exists:
            ApprovalRequest.objects.create(
                maker=maker,
                action_type=action_type,
                payload=payload,
                reason="미등록 IP 접속 시도 (시스템 자동 감지)"
            )

    # --- 유틸리티 메서드들 ---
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