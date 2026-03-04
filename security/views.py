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

    def get(self, request):
        pending = ApprovalRequest.objects.filter(status='PENDING').exclude(maker=request.user)
        serializer = ApprovalRequestSerializer(pending, many=True)
        return Response(serializer.data)

    # Swagger에서 POST 요청 시 보낼 데이터를 설명해줍니다.
    @extend_schema(
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "decision": {"type": "string", "description": "APPROVE 또는 REJECT"}
                },
                "required": ["decision"]
            }
        }
    )
    def post(self, request, pk):
        try:
            approval_req = ApprovalRequest.objects.get(pk=pk, status='PENDING')
        except ApprovalRequest.DoesNotExist:
            return Response({"error": "요청을 찾을 수 없습니다."}, status=status.HTTP_404_NOT_FOUND)

        # 본인 요청 승인 불가 (핵심 보안 로직)
        if approval_req.maker == request.user:
            return Response({"error": "본인의 요청은 직접 승인할 수 없습니다."}, status=status.HTTP_403_FORBIDDEN)

        decision = request.data.get('decision')
        if decision == 'APPROVE':
            approval_req.status = 'APPROVED'
            approval_req.checker = request.user
            approval_req.processed_at = now()
            approval_req.save()
            
            record_audit_log(request, f"APPROVED_{approval_req.action_type}", level="INFO")
            return Response({"message": "승인되었습니다."})
        
        elif decision == 'REJECT':
            approval_req.status = 'REJECTED'
            approval_req.save()
            return Response({"message": "반려되었습니다."})

        return Response({"error": "잘못된 결정 코드입니다."}, status=status.HTTP_400_BAD_REQUEST)

# Health Check 뷰 (기존 코드 유지)
from django.http import HttpResponse
from django.db import connections
from django.db.utils import OperationalError

@extend_schema(exclude=True)
def health_check(request):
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