from rest_framework import status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .serializers import DeviceRegistrationSerializer, UserRegistrationSerializer
from .models import Device, User
from security.permissions import IsAuditTeam, IsHRTeam, IsSecurityTeam
from security.utils import record_audit_log # 보안 앱의 유틸리티 활용
from django.shortcuts import render # 템플릿 서빙을 위해 추가

class EmployeeOnboardingView(views.APIView):
    permission_classes = [IsHRTeam]

    def get(self, request):
        """
        인사팀이 /api/users/onboarding/ 경로로 접속하면 등록 페이지(HTML)를 보여줍니다.
        """
        # 이미지의 경로 구조에 맞춰 'users/create_user.html'을 호출합니다.
        return render(request, 'users/create_user.html')


    def post(self, request):
        user_serializer = UserRegistrationSerializer(data=request.data)
        if user_serializer.is_valid():
            employee = user_serializer.save()

            record_audit_log(
                request,
                action=f"HR_ONBOARDING_{employee.username}",
                level="INFO",
                details={"role_assigned": employee.role}
            )

            # 메시지를 로직에 맞게 '계정 생성' 위주로 수정
            return Response(
                {"message": f"{employee.username} 사원 계정 등록 완료. 이후 기기 등록 및 보안 승인 절차를 진행해 주세요."},
                status=status.HTTP_201_CREATED
            )
        return Response(user_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        return x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')

from rest_framework.views import APIView
from security.throttling import GlobalDDoSThrottle # 아까 만든 클래스

class OrgChartView(APIView):
    """
    조직도 조회: 내부 임직원 정보 유출 방지를 위해 엄격한 Throttling과 권한 적용
    """
    # 1. 10회/분 초과 시 차단 및 CRITICAL 로그 기록 (기존 유지)
    throttle_classes = [GlobalDDoSThrottle] 
    
    # 2. 권한 수정: 인사/보안/감사팀 또는 최소한 권한이 검증된 스태프만 접근
    # 만약 전 직원이 봐야 한다면 IsAuthenticated를 유지하되, 
    # 관리용 조직도라면 아래와 같이 RBAC를 적용합니다.
    permission_classes = [IsHRTeam | IsSecurityTeam | IsAuditTeam] 

    def get(self, request):
        # 조직도 데이터 로직
        # [Architect Tip] 실제 데이터 호출 시에도 .only()나 .values()를 써서 
        # 필요한 필드만 최소한으로 노출하는 것이 보안상 유리합니다.
        return Response({"status": "success", "data": "조직도 데이터"})