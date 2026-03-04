from django.shortcuts import render
from rest_framework import status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .serializers import DeviceRegistrationSerializer
from .models import Device
from security.permissions import IsHRTeam

class DeviceRegisterView(views.APIView):
    permission_classes = [IsHRTeam]

    def post(self, request):
        serializer = DeviceRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            # 사용자와 기기 바인딩 및 승인 대기 상태로 저장 
            serializer.save(
                user=request.user,
                is_approved=False,
                last_login_ip=self.get_client_ip(request)
            )
            return Response(
                {"message": "기기 등록 신청이 완료되었습니다. 보안팀 승인 후 이용 가능합니다."},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        return x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')
# Create your views here.


from rest_framework.views import APIView
from security.throttling import OrgChartThrottle # 아까 만든 클래스

class OrgChartView(APIView):
    # 10회/분 초과 시 차단 및 CRITICAL 로그 기록
    throttle_classes = [OrgChartThrottle]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 조직도 데이터 로직 (예시)
        return Response({"status": "success", "data": "조직도 데이터"})