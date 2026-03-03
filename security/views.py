from django.utils.timezone import now  # 추가: processed_at 기록용
from .utils import record_audit_log   # 추가: 감사 로그 기록용
from drf_spectacular.utils import extend_schema # 추가: Swagger 가독성 향상
from rest_framework import views, status, permissions
from rest_framework.response import Response
from .models import AuditLog, ApprovalRequest
from .serializers import AuditLogSerializer, ApprovalRequestSerializer

class AuditLogListView(views.APIView):
    permission_classes = [permissions.IsAdminUser]
    serializer_class = AuditLogSerializer 

    def get(self, request):
        logs = AuditLog.objects.select_related('user').all()[:100]
        serializer = AuditLogSerializer(logs, many=True)
        return Response({"status": "success", "data": serializer.data})

class ApprovalRequestView(views.APIView):
    permission_classes = [permissions.IsAdminUser]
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