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

from .models import AuditLog, ApprovalRequest
from .serializers import AuditLogSerializer, ApprovalRequestSerializer
from .permissions import IsSecurityTeam, IsAuditTeam
from .registry import APPROVAL_HANDLERS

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
        return Response(
            {'requests': pending_requests}, 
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
    if not request.user.is_staff:
        return HttpResponse("Unauthorized", status=401)
        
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
    if not ip: return "0.0.0.0"
    parts = ip.split('.')
    return f"{parts[0]}.{parts[1]}.***.***" if len(parts) == 4 else ip

class AuditLogDownloadView(APIView):
    permission_classes = [IsAuditTeam]
    renderer_classes = [PassthroughRenderer]

    def get(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        logs = AuditLog.objects.all().order_by('-created_at')

        if start_date:
            logs = logs.filter(created_at__date__gte=parse_date(start_date))
        if end_date:
            logs = logs.filter(created_at__date__lte=parse_date(end_date))

        record_audit_log(
            request, 
            action="AUDIT_LOG_EXPORT", 
            level="WARNING",
            details={"format": "CSV", "filters": {"start": start_date, "end": end_date}}
        )

        def stream():
            pseudo_buffer = Echo()
            writer = csv.writer(pseudo_buffer)
            
            # [핵심 수정] CSV 헤더에서 "Device ID" 열을 삭제했습니다.
            yield writer.writerow(["ID", "User", "Action", "Level", "IP", "Created At", "Details"])
            
            for log in logs:
                # [핵심 수정] log.device_id 속성 호출 부분을 완전히 제거했습니다.
                yield writer.writerow([
                    log.id, 
                    log.user.username if log.user else 'System/Anonymous', 
                    log.action, 
                    log.level, 
                    mask_ip(log.ip_address), 
                    log.created_at.strftime('%Y-%m-%d %H:%M:%S'), 
                    log.details
                ])

        response = StreamingHttpResponse(stream(), content_type="text/csv")
        response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'
        return response

class SecurityDashboardView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = AuditLog
    template_name = 'security/dashboard.html'
    context_object_name = 'logs'
    paginate_by = 20
    permission_classes = [IsSecurityTeam]
    
    def test_func(self):
        # 보안팀(SECURITY)이나 최고관리자(SUPER)만 접근 가능
        return IsSecurityTeam().has_permission(self.request, self)
        
    def handle_no_permission(self):
        from django.contrib import messages
        messages.error(self.request, "보안팀 전용 대시보드입니다. 접근 권한이 없습니다.")
        return super().handle_no_permission()