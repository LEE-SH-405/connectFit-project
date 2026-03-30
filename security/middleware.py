import logging
from django.core.cache import cache
from django.http import JsonResponse, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from security.models import ApprovalRequest, AllowedIP
from .utils import record_audit_log

class ZeroTrustMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        
        # 미등록 IP 전용 족쇄 (1분 10회)
        self.RATE_LIMIT = 10  
        self.RATE_TIME = 60   

    def __call__(self, request):
        # [Step 0] 진짜 클라이언트 IP 추출
        exempt_paths = [
            reverse('base:login'), 
            '/admin/', 
            '/static/', 
            '/', 
            '/health/', 
        ]
        client_ip = self.get_client_ip(request)

        # 정적 파일이나 헬스체크는 검사 없이 초고속 통과
        if request.path.startswith('/static/') or request.path.startswith('/media/') or request.path.startswith('/health/'):
            return self.get_response(request)

        # [Step 1] Redis를 활용한 '허가된 IP' 초고속 조회 (DB 부하 방지)
        cache_key_trusted = f"trusted_ip_{client_ip}"
        is_ip_trusted = cache.get(cache_key_trusted)

        if is_ip_trusted is None:
            is_ip_trusted = AllowedIP.objects.filter(ip_address=client_ip, is_active=True).exists()
            
            if is_ip_trusted:
                cache.set(cache_key_trusted, True, 300)
            else:
                cache.set(cache_key_trusted, False, 3)

        # [Step 2] '미등록 IP'에만 가혹한 DDoS 방어막 가동
        if not is_ip_trusted and not request.user.is_authenticated:
            cache_key_limit = f"ddos_block_{client_ip}"
            req_count = cache.get(cache_key_limit, 0)

            if req_count >= self.RATE_LIMIT:
                # ✨ [핵심 수정] 무서운 429 텍스트 대신, 깔끔한 통일된 차단 화면을 띄워줍니다.
                return HttpResponse(
                    self._get_block_html(client_ip, "비정상적인 트래픽이 감지되어 일시적으로 접근이 제한되었습니다.<br>1분 후 다시 시도해 주세요."), 
                    status=429
                )

            if req_count == 0:
                cache.set(cache_key_limit, 1, self.RATE_TIME)
            else:
                cache.incr(cache_key_limit)

        # [Step 3] 예외 경로 통과
        for path in exempt_paths:
            if request.path == path or (path != '/' and request.path.startswith(path)):
                return self.get_response(request)
                
        # [Step 4] 최고관리자 프리패스
        if request.user.is_authenticated:
            if request.user.is_superuser or getattr(request.user, 'role', None) == 'SUPER':
                return self.get_response(request)

        # [Step 5] 최종 시나리오 분기
        if is_ip_trusted:
            if request.user.is_authenticated:
                if not self.verify_session_integrity(request, client_ip):
                    request.session.flush()
                    return JsonResponse({"error": "Session anomaly."}, status=401)
                return self.get_response(request)
            else:
                return redirect(f"{reverse('base:login')}?next={request.path}")
        else:
            payload = {
                "ip_address": client_ip,
                "user_id": request.user.id if request.user.is_authenticated else None,
                "attempt_path": request.path
            }
            self._trigger_auto_request(request.user, "UNAUTHORIZED_ACCESS", payload)
            
            record_audit_log(request, "BLOCK_UNAUTHORIZED_ENV", level="CRITICAL")
            
            # ✨ [핵심 수정] 미등록 IP 차단 시에도 동일한 UI 템플릿을 호출하여 사용합니다.
            return HttpResponse(
                self._get_block_html(client_ip, "보안팀에 승인 요청이 자동으로 접수되었으니, 승인을 기다려주세요."), 
                status=403
            )

    # --- 클래스 내부 종속 메서드 ---
    
    # ✨ [추가] 차단 화면 HTML을 만들어주는 공통 렌더링 함수
    def _get_block_html(self, client_ip, detail_message):
        return f"""
        <div style="text-align: center; padding: 100px 20px; font-family: 'Pretendard', sans-serif;">
            <h1 style="color: #d93025; font-size: 32px; margin-bottom: 20px;">🚫 접근이 차단되었습니다</h1>
            <p style="font-size: 18px; color: #3c4043; line-height: 1.6;">
                현재 접속하신 환경(<b>IP: {client_ip}</b>)은 안전하지 않거나 등록되지 않았습니다.<br>
                {detail_message}
            </p>
            <a href="/" style="display: inline-block; margin-top: 30px; padding: 12px 24px; background-color: #1a73e8; color: white; text-decoration: none; border-radius: 8px; font-weight: bold;">메인으로 돌아가기</a>
        </div>
        """

    def _trigger_auto_request(self, user, action_type, payload):
        maker = user if (user and user.is_authenticated) else None
        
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
            if x_forwarded_for:
                ips = [ip.strip() for ip in x_forwarded_for.split(',')]
                return ips[0] 
            return request.META.get('REMOTE_ADDR')

    def verify_session_integrity(self, request, current_ip):
        stored_ip = request.session.get('initial_ip')
        stored_ua = request.session.get('initial_ua')
        current_ua = request.META.get('HTTP_USER_AGENT')
        if not stored_ip or not stored_ua:
            request.session['initial_ip'] = current_ip
            request.session['initial_ua'] = current_ua
            return True
        return stored_ip == current_ip and stored_ua == current_ua