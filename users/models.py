from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    # 사내 권한 관리를 위한 항목
    class Role(models.TextChoices):
        SUPER = 'SUPER', '총괄 관리자'
        HR = 'HR', '인사팀'
        SECURITY = 'SECURITY', '보안팀'
        AUDIT = 'AUDIT', '감사팀'
        USER = 'USER', '일반 사용자'

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.USER
    )
    # 사내 시스템 식별을 위한 사번 [cite: 1]
    employee_id = models.CharField(max_length=20, unique=True, verbose_name="사번")
    REQUIRED_FIELDS = ['email', 'employee_id']
    # ABAC(속성 기반 권한)를 위한 유연한 데이터 저장소 [cite: 3]
    attributes = models.JSONField(default=dict, blank=True, help_text="부서, 직급 등 속성 정보")
    
    class Meta:
        db_table = 'users'

class Device(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    # 소프트웨어 고유 식별값 [cite: 6]
    device_id = models.CharField(max_length=255, unique=True)
    # 기기 승인 상태 (보안팀 승인 대기 로직용) 
    is_approved = models.BooleanField(default=False)
    # 세션 관리를 위한 마지막 접속 정보 
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    # mTLS 인증서 지문 등 보안 식별자 [cite: 6]
    cert_fingerprint = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_devices'