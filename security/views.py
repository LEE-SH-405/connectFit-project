from django.shortcuts import render
from rest_framework import views, status, permissions
from rest_framework.response import Response
from django.utils.timezone import now
from .models import ApprovalRequest, AuditLog
from .utils import record_audit_log


class AuditLogListView(views.APIView):
    permission_classes = [permissions.IsAdminUser] # 오직 관리자만 접근 가능

    def get(self, request):
        # 최근 로그 100개를 가져옵니다.
        logs = AuditLog.objects.select_related('user').all()[:100]
        
        # UI 팀이 요구하는 JSON 형식으로 변환
        data = [{
            "id": log.id,
            "user": log.user.username if log.user else "Anonymous",
            "action": log.action,
            "level": log.level,
            "ip_address": log.ip_address,
            "device_id": log.device_id,
            "details": log.details,
            "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for log in logs]
        
        return Response({"status": "success", "data": data})

class ApprovalRequestView(views.APIView):
    permission_classes = [permissions.IsAdminUser] # 관리자만 접근 가능

    # 1. 승인 대기 목록 조회 (Checker용)
    def get(self, request):
        pending_list = ApprovalRequest.objects.filter(status='PENDING').exclude(maker=request.user)
        # UI 팀이 요구하는 형식에 맞춰 데이터 직렬화 (간단히 표현)
        data = [{"id": r.id, "maker": r.maker.username, "action": r.action_type, "created_at": r.created_at} for r in pending_list]
        return Response(data)

    # 2. 승인/반려 처리 (Checker용)
    def post(self, request, pk):
        try:
            approval_req = ApprovalRequest.objects.get(pk=pk, status='PENDING')
        except ApprovalRequest.DoesNotExist:
            return Response({"error": "요청을 찾을 수 없습니다."}, status=status.HTTP_404_NOT_FOUND)

        # 자신인 만든 요청은 승인 불가 (핵심 보안 로직)
        if approval_req.maker == request.user:
            return Response({"error": "본인의 요청은 직접 승인할 수 없습니다."}, status=status.HTTP_403_FORBIDDEN)

        decision = request.data.get('decision') # 'APPROVE' or 'REJECT'
        if decision == 'APPROVE':
            approval_req.status = 'APPROVED'
            approval_req.checker = request.user
            approval_req.processed_at = now()
            approval_req.save()
            
            # 여기서 실제 작업 수행 (예: 보안 정책 반영 등)
            record_audit_log(request, f"APPROVED_{approval_req.action_type}", level="INFO")
            return Response({"message": "승인되었습니다."})
        
        elif decision == 'REJECT':
            approval_req.status = 'REJECTED'
            approval_req.save()
            return Response({"message": "반려되었습니다."})

        return Response({"error": "잘못된 결정 코드입니다."}, status=status.HTTP_400_BAD_REQUEST)
# Create your views here.
from django.http import HttpResponse
from django.db import connections
from django.db.utils import OperationalError

def health_check(request):
    """
    AWS ALB가 이 엔드포인트를 호출하여 앱의 건강 상태를 판단합니다.
    """
    try:
        # 1. DB 연결 확인 (가장 가벼운 쿼리 실행)
        db_conn = connections['default']
        db_conn.cursor()
    except OperationalError:
        # DB 연결 실패 시 503 Service Unavailable 반환
        return HttpResponse("Database Connection Error", status=503)
    except Exception as e:
        # 기타 예상치 못한 에러
        return HttpResponse(f"Error: {str(e)}", status=500)

    # 2. 모든 것이 정상일 때 200 OK
    return HttpResponse("OK", status=200)