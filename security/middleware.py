# security/middleware.py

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

        # ✨ [Step 1] Redis를 활용한 '허가된 IP' 초고속 조회 (DB 부하 방지)
        cache_key_trusted = f"trusted_ip_{client_ip}"
        is_ip_trusted = cache.get(cache_key_trusted)

        if is_ip_trusted is None:
            # Redis에 정보가 없으면 딱 한 번만 DB를 찔러봄
            is_ip_trusted = AllowedIP.objects.filter(ip_address=client_ip, is_active=True).exists()
            
            if is_ip_trusted:
                # [수정] 정상 허가된 IP는 5분(300초) 동안 길게 기억 (서버 성능 극대화)
                cache.set(cache_key_trusted, True, 300)
            else:
                # 🚨 [수정] 미등록 IP는 단 3초만 기억!
                # (보안팀이 승인 버튼을 누르면 길어도 3초 뒤엔 하이패스로 통과되도록 튜닝)
                cache.set(cache_key_trusted, False, 3)

        # ✨ [Step 2] '미등록 IP'에만 가혹한 DDoS 방어막 가동
        if not is_ip_trusted:
            cache_key_limit = f"ddos_block_{client_ip}"
            req_count = cache.get(cache_key_limit, 0)

            if req_count >= self.RATE_LIMIT:
                # 🚨 제한 초과 시 DB 접근도, 화면 렌더링도 없이 칼차단
                return HttpResponse(
                    "<h1>429 Too Many Requests</h1><p>비정상적인 트래픽이 감지되어 IP가 일시적으로 차단되었습니다. 1분 후 다시 시도하세요.</p>", 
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
            # 정상 허가된 유저는 카운팅 없이 쾌적하게 서비스 이용
            if request.user.is_authenticated:
                if not self.verify_session_integrity(request, client_ip):
                    request.session.flush()
                    return JsonResponse({"error": "Session anomaly."}, status=401)
                return self.get_response(request)
            else:
                return redirect(f"{reverse('base:login')}?next={request.path}")
        else:
            # 미등록 IP가 메인/로그인 화면 외의 곳을 찌르면 승인 요청 자동 생성 후 튕겨냄
            payload = {
                "ip_address": client_ip,
                "user_id": request.user.id if request.user.is_authenticated else None,
                "attempt_path": request.path
            }
            self._trigger_auto_request(request.user, "UNAUTHORIZED_ACCESS", payload)
            
            record_audit_log(request, "BLOCK_UNAUTHORIZED_ENV", level="CRITICAL")
            return HttpResponse(
                f"""
                <div style="text-align: center; padding: 100px 20px; font-family: 'Pretendard', sans-serif;">
                    <h1 style="color: #d93025; font-size: 32px; margin-bottom: 20px;">🚫 접근이 차단되었습니다</h1>
                    <p style="font-size: 18px; color: #3c4043; line-height: 1.6;">
                        현재 접속하신 환경은 <b>등록되지 않은 IP ({client_ip})</b> 입니다.<br>
                        보안팀에 승인 요청이 자동으로 접수되었으니, 승인을 기다려주세요.
                    </p>
                    <a href="/" style="display: inline-block; margin-top: 30px; padding: 12px 24px; background-color: #1a73e8; color: white; text-decoration: none; border-radius: 8px; font-weight: bold;">메인으로 돌아가기</a>
                </div>
                """, 
                status=403
            )

    # (이하 _trigger_auto_request, get_client_ip, verify_session_integrity 메서드는 기존과 완전히 동일하게 유지합니다.)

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
            """
            ✨ [핵심 튜닝] AWS ALB 및 Proxy 체인 환경에서의 IP 위조 방어
            클라이언트가 위조한 가짜 IP가 맨 앞에 오더라도, 
            ALB가 보증하는 '진짜 공인 IP'를 뒤에서부터 역추적하여 찾아냅니다.
            """
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ips = [ip.strip() for ip in x_forwarded_for.split(',')]
                
                # 리스트를 뒤에서부터 순회하며 내부망(Private) 대역이 아닌 첫 번째 공인 IP를 찾습니다.
                for ip in reversed(ips):
                    if not (ip.startswith('10.') or 
                            ip.startswith('192.168.') or 
                            (ip.startswith('172.') and 16 <= int(ip.split('.')[1]) <= 31) or 
                            ip == '127.0.0.1'):
                        return ip
                        
                # 만약 전부 내부망 IP라면(사내망 테스트 등) 가장 마지막에 붙은 프록시 IP를 반환합니다.
                return ips[-1]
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