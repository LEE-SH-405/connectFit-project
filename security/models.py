from django.db import models
from django.conf import settings

class AuditLog(models.Model):
    # 로그 레벨 분류
    LEVEL_CHOICES = [
        ('INFO', '일반 정보'),
        ('WARNING', '경고 (이상 징후)'),
        ('CRITICAL', '위험 (차단 및 침해)'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=100, help_text="행위 종류 (예: LOGIN, FILE_DOWNLOAD)")
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='INFO')
    
    # 접속 환경 정보 [cite: 6, 7]
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device_id = models.CharField(max_length=255, null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    # 추가 상세 데이터 (JSON으로 유연하게 저장) [cite: 3]
    details = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'security_audit_logs'
        ordering = ['-created_at']
        # 성능을 위해 주요 필드에 인덱스 추가
        indexes = [
            models.Index(fields=['action', 'level']),
            models.Index(fields=['created_at']),
        ]

    
from django.utils.timezone import now

class ApprovalRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', '승인 대기'),
        ('APPROVED', '승인 완료'),
        ('REJECTED', '반려됨'),
    ]

    # 요청자 (Maker) 
    maker = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='made_requests'
    )
    # 승인자 (Checker) - Maker와 Checker는 동일인일 수 없음 
    checker = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='checked_requests'
    )
    
    action_type = models.CharField(max_length=50, help_text="행위 종류 (예: USER_DELETION, CONFIG_CHANGE)")
    payload = models.JSONField(help_text="변경하려는 실제 데이터 내용")
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    
    # 보안 검토용 메모
    reason = models.TextField(blank=True, help_text="요청 사유 또는 반려 사유")
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'security_approval_requests'
        ordering = ['-created_at']

    def approve(self, checker_user):
        """승인 로직: 상태 변경 및 실제 반영 로직 트리거"""
        if self.maker == checker_user:
            raise ValueError("자신의 요청은 스스로 승인할 수 없습니다.") # 2인 체계의 핵심
        
        self.status = 'APPROVED'
        self.checker = checker_user
        self.processed_at = now()
        self.save()
        # 여기서 실제 데이터 반영 로직(예: 유저 삭제 등)을 실행합니다.
