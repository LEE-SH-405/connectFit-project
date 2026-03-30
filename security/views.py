from django.utils.timezone import now
from .utils import record_audit_log
from drf_spectacular.utils import extend_schema
from rest_framework import views, status, permissions
from rest_framework.response import Response
from rest_framework.renderers import TemplateHTMLRenderer, JSONRenderer
from rest_framework.views import APIView
from rest_framework.renderers import BaseRenderer
from django.db import transaction
from django.shortcuts import render
from django.http import StreamingHttpResponse, HttpResponse
from django.db import connections
from django.db.utils import OperationalError
from django.utils.dateparse import parse_date
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView
import csv
from django.contrib.auth import get_user_model
User = get_user_model()
from .models import AuditLog, ApprovalRequest
from .serializers import AuditLogSerializer, ApprovalRequestSerializer
from .permissions import IsSecurityTeam, IsAuditTeam
from .registry import APPROVAL_HANDLERS
from django.shortcuts import get_object_or_404
from .models import AllowedIP
from django.http import HttpResponseForbidden

class AuditLogListView(views.APIView):
    permission_classes = [IsSecurityTeam | IsAuditTeam]
    serializer_class = AuditLogSerializer 

    def get(self, request):
        logs = AuditLog.objects.select_related('user').all()[:100]
        serializer = AuditLogSerializer(logs, many=True)
        return Response({"status": "success", "data": serializer.data})

class ApprovalRequestView(views.APIView):
    permission_classes = [IsSecurityTeam]
    serializer_class = ApprovalRequestSerializer
    renderer_classes = [JSONRenderer, TemplateHTMLRenderer]
    
    def get(self, request):
        """보안팀이 /approvals/ 주소로 접속했을 때"""
        pending_requests = ApprovalRequest.objects.filter(status='PENDING').exclude(maker=request.user)
        active_ips = AllowedIP.objects.filter(is_active=True).order_by('-created_at')

        return Response(
            {
                'requests': pending_requests, 
                'active_ips': active_ips # ✨ 화면으로 데이터 전달!
            }, 
            template_name='security/approval_list.html'
        )
    
    def post(self, request, pk):
        try:
            with transaction.atomic():
                approval_req = ApprovalRequest.objects.select_for_update().get(pk=pk)
                
                if approval_req.status != 'PENDING':
                    return Response({"error": "이미 처리된 요청입니다."}, status=400)
                
                # maker가 None(익명 차단)일 때는 이 조건이 False가 되어 정상적으로 승인 진행됨
                if approval_req.maker and approval_req.maker == request.user:
                    return Response({"error": "본인 요청 직접 승인 불가"}, status=403)

                is_approved = request.data.get('decision') == 'APPROVE'
                handler = APPROVAL_HANDLERS.get(approval_req.action_type)
                
                if not handler:
                    return Response({"error": f"{approval_req.action_type}에 대응하는 로직이 없습니다."}, status=500)

                success = handler(is_approved, approval_req.payload)

                if success:
                    approval_req.status = 'APPROVED' if is_approved else 'REJECTED'
                    approval_req.checker = request.user
                    approval_req.processed_at = now()
                    approval_req.save()

                    record_audit_log(request, f"{approval_req.status}_{approval_req.action_type}", level="INFO")
                    return Response({"message": f"{'승인' if is_approved else '반려'} 처리가 완료되었습니다."})
                
                return Response({"error": "로직 처리 중 오류가 발생했습니다."}, status=500)

        except ApprovalRequest.DoesNotExist:
            return Response({"error": "요청을 찾을 수 없습니다."}, status=404)
        except Exception as e:
            return Response({"error": str(e)}, status=500)

@extend_schema(exclude=True)
def health_check(request):
    # ✨ [수정] ALB가 헬스체크를 통과할 수 있도록 is_staff 권한 검사 로직을 삭제했습니다.
    try:
        db_conn = connections['default']
        db_conn.cursor()
    except OperationalError:
        return HttpResponse("Database Connection Error", status=503)
    return HttpResponse("OK", status=200)

class Echo:
    def write(self, value):
        return value

class PassthroughRenderer(BaseRenderer):
    media_type = 'text/csv'
    format = 'csv'
    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data

def mask_ip(ip):
    # (이 함수는 기존 아키텍트님 코드 그대로 100% 유지합니다!)
    if not ip: return "0.0.0.0"
    parts = ip.split('.')
    return f"{parts[0]}.{parts[1]}.***.***" if len(parts) == 4 else ip

class AuditLogDownloadView(APIView):
    permission_classes = [IsAuditTeam, IsSecurityTeam]
    renderer_classes = [PassthroughRenderer]

    def get(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        # ✨ [수정 포인트 1] 프론트엔드에서 버튼을 누를 때 보낸 '마스킹 여부'를 스위치로 받습니다. (기본값은 무조건 True로 방어)
        is_masked = request.query_params.get('mask_ip', 'true').lower() == 'true'

        logs = AuditLog.objects.all().order_by('-created_at')

        if start_date:
            logs = logs.filter(created_at__date__gte=parse_date(start_date))
        if end_date:
            logs = logs.filter(created_at__date__lte=parse_date(end_date))

        # ✨ [수정 포인트 2] 누군가 원본 IP(마스킹 해제)를 뽑아갔다면, 감사 로그의 경고 레벨을 'CRITICAL(심각)'로 확 올려버립니다!
        record_audit_log(
            request, 
            action="AUDIT_LOG_EXPORT", 
            level="WARNING" if is_masked else "CRITICAL",
            details={"format": "CSV", "filters": {"start": start_date, "end": end_date}, "is_masked": is_masked}
        )

        def stream():
            pseudo_buffer = Echo()
            writer = csv.writer(pseudo_buffer)
            
            yield writer.writerow(["ID", "User", "Action", "Level", "IP", "Created At", "Details"])
            
            for log in logs:
                # ✨ [수정 포인트 3] 스위치(is_masked)가 켜져 있을 때만 아키텍트님의 mask_ip() 함수를 통과시킵니다.
                final_ip = mask_ip(log.ip_address) if is_masked else (log.ip_address or "0.0.0.0")

                yield writer.writerow([
                    log.id, 
                    log.user.username if log.user else 'System/Anonymous', 
                    log.action, 
                    log.level, 
                    final_ip, # 👈 상황에 맞게 변환된 IP를 꽂아줍니다.
                    log.created_at.strftime('%Y-%m-%d %H:%M:%S'), 
                    log.details
                ])

        response = StreamingHttpResponse(stream(), content_type="text/csv")
        
        # ✨ [수정 포인트 4] 다운로드되는 파일 이름도 용도에 맞게 바꿔줍니다.
        filename = "audit_logs_masked.csv" if is_masked else "audit_logs_raw.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response
    
class SecurityDashboardView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = AuditLog
    template_name = 'security/dashboard.html'
    context_object_name = 'logs'
    paginate_by = 20
    permission_classes = [IsSecurityTeam]
    
    def test_func(self):
        # 시스템의 주인인 슈퍼유저는 프리패스로 통과!
        if self.request.user.is_superuser or getattr(self.request.user, 'role', None) == 'SUPER':
            return True
            
        # 그 외의 사용자는 기존처럼 보안팀 권한을 검사합니다.
        return IsSecurityTeam().has_permission(self.request, self)
        
    def handle_no_permission(self):
        # ✨ [추가] 몰래 접근하려 한 기록을 보안 로그에 남깁니다.
        if self.request.user.is_authenticated:
            record_audit_log(self.request, "UNAUTHORIZED_DASHBOARD_ACCESS", level="WARNING")

        # ✨ [핵심 수정] 장고의 기본 에러 페이지나 리다이렉트 대신, 미들웨어와 통일된 차단 화면을 렌더링합니다!
        html_content = f"""
        <div style="text-align: center; padding: 100px 20px; font-family: 'Pretendard', sans-serif;">
            <h1 style="color: #d93025; font-size: 32px; margin-bottom: 20px;">🚫 접근이 차단되었습니다</h1>
            <p style="font-size: 18px; color: #3c4043; line-height: 1.6;">
                현재 로그인하신 계정(<b>{self.request.user.username if self.request.user.is_authenticated else '익명'}</b>)은<br>
                <b>해당 메뉴에 접근할 권한이 없습니다.</b> (보안팀 전용)
            </p>
            <a href="/" style="display: inline-block; margin-top: 30px; padding: 12px 24px; background-color: #1a73e8; color: white; text-decoration: none; border-radius: 8px; font-weight: bold;">메인으로 돌아가기</a>
        </div>
        """
        # 상태 코드 403(Forbidden)과 함께 예쁜 화면을 반환합니다.
        return HttpResponseForbidden(html_content)
    
from django.core.cache import cache
class RevokeIPView(APIView):
    permission_classes = [IsSecurityTeam]

    def post(self, request):
        ip_address = request.data.get('ip_address')
        
        if not ip_address:
            return Response({"error": "차단할 IP 주소를 입력해주세요."}, status=400)

        allowed_ip = get_object_or_404(AllowedIP, ip_address=ip_address, is_active=True)
        
        # 1. DB에서 권한 회수 (차단)
        allowed_ip.is_active = False
        allowed_ip.save()

        # ✨ 2. [핵심 로직] 레디스(Redis)의 하이패스 기억을 강제로 삭제!
        cache_key_trusted = f"trusted_ip_{ip_address}"
        cache.delete(cache_key_trusted)

        # 3. 감사 로그 기록
        record_audit_log(
            request, 
            action="REVOKE_ALLOWED_IP", 
            level="WARNING",
            details={"revoked_ip": ip_address, "revoked_by": request.user.username}
        )

        return Response({"message": f"IP({ip_address})의 접근 권한이 즉시 회수되었습니다."})
    
class UserRoleManagementView(APIView):
    permission_classes = [IsSecurityTeam]

    def get(self, request):
        users = User.objects.filter(is_superuser=False).order_by('-date_joined')
        
        # ✨ [핵심 수정] DRF의 Response 대신 장고의 기본 render 함수를 사용합니다.
        # 이렇게 하면 JSON 변환 에러 없이 HTML 템플릿으로 데이터를 예쁘게 밀어 넣을 수 있습니다.
        return render(request, 'security/role_management.html', {'users': users})

    def post(self, request):
        # (POST 메서드 안의 로직은 기존 코드 그대로 유지합니다!)
        user_id = request.data.get('user_id')
        new_role = request.data.get('role')

        if not user_id or not new_role:
            return Response({"error": "잘못된 요청입니다."}, status=400)
        if str(request.user.id) == str(user_id):
            return Response({"error": "본인 권한 변경 불가─본인 계정의 권한은 스스로 변경할 수 없습니다."}, status=403)
        if new_role == 'SUPER' and not (request.user.is_superuser or getattr(request.user, 'role', None) == 'SUPER'):
            return Response({
                "error": "권한 승격 불가: 총괄 관리자(SUPER) 권한은 기존 총괄 관리자만 부여할 수 있습니다."
            }, status=403)
        target_user = get_object_or_404(User, id=user_id)
        old_role = getattr(target_user, 'role', 'USER')

        target_user.role = new_role
        target_user.save()

        # 감사 로그 기록
        record_audit_log(
            request,
            action="UPDATE_USER_ROLE",
            level="WARNING",
            details={
                "target_user": target_user.username,
                "old_role": old_role,
                "new_role": new_role,
                "changed_by": request.user.username
            }
        )

        return Response({"message": f"{target_user.username}님의 권한이 [{new_role}](으)로 변경되었습니다."})