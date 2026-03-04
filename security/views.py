from django.utils.timezone import now  # 추가: processed_at 기록용
from .utils import record_audit_log   # 추가: 감사 로그 기록용
from drf_spectacular.utils import extend_schema # 추가: Swagger 가독성 향상
from rest_framework import views, status, permissions
from rest_framework.response import Response
from .models import AuditLog, ApprovalRequest
from .serializers import AuditLogSerializer, ApprovalRequestSerializer
from .permissions import IsSecurityTeam, IsAuditTeam
import csv
from django.http import StreamingHttpResponse
from django.db import transaction
from django.shortcuts import render
from rest_framework.renderers import TemplateHTMLRenderer, JSONRenderer
from rest_framework.response import Response


class AuditLogListView(views.APIView):
    permission_classes = [IsSecurityTeam | IsAuditTeam]
    serializer_class = AuditLogSerializer 

    def get(self, request):
        logs = AuditLog.objects.select_related('user').all()[:100]
        serializer = AuditLogSerializer(logs, many=True)
        return Response({"status": "success", "data": serializer.data})

from .registry import APPROVAL_HANDLERS # 핸들러 지도를 가져옵니다.

class ApprovalRequestView(views.APIView):
    permission_classes = [IsSecurityTeam]
    serializer_class = ApprovalRequestSerializer
    renderer_classes = [TemplateHTMLRenderer, JSONRenderer]
    def get(self, request):
        """보안팀이 /approvals/ 주소로 접속했을 때"""
        pending_requests = ApprovalRequest.objects.filter(status='PENDING').exclude(maker=request.user)

        # 렌더러가 설정되어 있으므로, 이제 이 Response가 정상적으로 HTML을 찾아갑니다.
        return Response(
            {'requests': pending_requests}, 
            template_name='security/approval_list.html'
        )
    
    def post(self, request, pk):
        try:
            with transaction.atomic():
                # 1. 대상 요청 잠금 및 기본 검증
                approval_req = ApprovalRequest.objects.select_for_update().get(pk=pk)
                
                if approval_req.status != 'PENDING':
                    return Response({"error": "이미 처리된 요청입니다."}, status=400)
                if approval_req.maker == request.user:
                    return Response({"error": "본인 요청 직접 승인 불가"}, status=403)

                # 2. 보안팀의 결정 (Bool)
                # "decision" 대신 "is_approved"를 쓰면 더 유기적입니다.
                is_approved = request.data.get('decision') == 'APPROVE'

                # 3. [핵심] 등록된 핸들러 찾기
                handler = APPROVAL_HANDLERS.get(approval_req.action_type)
                
                if not handler:
                    return Response({"error": f"{approval_req.action_type}에 대응하는 로직이 없습니다."}, status=500)

                # 4. 핸들러 실행 (B는 True/False만 받고 결과는 A, C가 처리)
                success = handler(is_approved, approval_req.details)

                if success:
                    # 핸들러가 성공(True)을 반환했을 때만 상태를 저장합니다.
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

# Health Check 뷰 (기존 코드 유지)
from django.http import HttpResponse
from django.db import connections
from django.db.utils import OperationalError

@extend_schema(exclude=True)
def health_check(request):
    # 간단하게 스태프 권한 체크만 추가해도 DoS 방어 효과가 큽니다.
    if not request.user.is_staff:
        return HttpResponse("Unauthorized", status=401)
        
    try:
        db_conn = connections['default']
        db_conn.cursor()
    except OperationalError:
        return HttpResponse("Database Connection Error", status=503)
    return HttpResponse("OK", status=200)


class Echo:
    """CSV 데이터를 스트리밍하기 위한 의사(pseudo) 버퍼"""
    def write(self, value):
        return value


from rest_framework.views import APIView
from rest_framework.renderers import BaseRenderer
from django.utils.dateparse import parse_date

class PassthroughRenderer(BaseRenderer):
    media_type = 'text/csv'
    format = 'csv'
    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data
def mask_ip(ip):
    if not ip: return "0.0.0.0"
    parts = ip.split('.')
    return f"{parts[0]}.{parts[1]}.***.***" if len(parts) == 4 else ip

class AuditLogDownloadView(APIView):
    permission_classes = [IsAuditTeam]
    renderer_classes = [PassthroughRenderer]

    def get(self, request):
        # 1. 필터 조건 및 초기 쿼리셋 설정
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        # 여기서 정의한 logs 변수를 끝까지 들고 가야 합니다!
        logs = AuditLog.objects.all().order_by('-created_at')

        # 2. 필터링 적용
        if start_date:
            logs = logs.filter(created_at__date__gte=parse_date(start_date))
        if end_date:
            logs = logs.filter(created_at__date__lte=parse_date(end_date))

        # 3. 내보내기 행위 기록 (필터 조건도 함께 저장하면 완벽합니다)
        from .utils import record_audit_log
        record_audit_log(
            request, 
            action="AUDIT_LOG_EXPORT", 
            level="WARNING",
            details={
                "format": "CSV", 
                "filters": {"start": start_date, "end": end_date}
            }
        )

        # ⚠️ 중요: 여기서 logs = AuditLog.objects.all() 을 다시 적으면 안 됩니다! 
        # 위에서 필터링된 logs를 그대로 stream에 사용합니다.

        # 4. 스트리밍 데이터 생성
        def stream():
            pseudo_buffer = Echo()
            writer = csv.writer(pseudo_buffer)
            
            # 헤더 전송
            yield writer.writerow(["ID", "User","Device ID", "Action", "Level", "IP", "Created At", "Details"])
            
            # 필터링된 쿼리셋을 순회 (Lazy Evaluation으로 인해 여기서 쿼리가 실행됨)
            for log in logs:
                device_id = log.device_id if log.device_id else 'N/A'
                yield writer.writerow([
                    log.id, 
                    log.user.username, 
                    device_id,
                    log.action, 
                    log.level, 
                    mask_ip(log.ip_address), # IP 마스킹 적용
                    log.created_at.strftime('%Y-%m-%d %H:%M:%S'), # 날짜 포맷팅
                    log.details
                ])

        response = StreamingHttpResponse(stream(), content_type="text/csv")
        response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'
        return response
    
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

class SecurityDashboardView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = AuditLog
    template_name = 'security/dashboard.html'
    context_object_name = 'logs'
    paginate_by = 20
    permission_classes = [IsSecurityTeam]
    def test_func(self):
        user = self.request.user
        # 보안팀(SECURITY)이나 최고관리자(SUPER)만 접근 가능
        return IsSecurityTeam().has_permission(self.request, self)
    def handle_no_permission(self):
        # 권한 없는 유저가 들어오면 403 페이지나 메인으로 튕기기
        from django.contrib import messages
        messages.error(self.request, "보안팀 전용 대시보드입니다. 접근 권한이 없습니다.")
        return super().handle_no_permission()