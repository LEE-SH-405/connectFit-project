from django.db import models
from django.conf import settings
from django.utils.timezone import now

class AuditLog(models.Model):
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
    
    # 접속 환경 정보 [수정: device_id 필드 삭제]
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'security_audit_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['action', 'level']),
            models.Index(fields=['created_at']),
        ]

class ApprovalRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', '승인 대기'),
        ('APPROVED', '승인 완료'),
        ('REJECTED', '반려됨'),
    ]

    # [핵심 수정] 미들웨어에서 익명 사용자가 차단되어 자동 요청될 때 maker=None이 들어갑니다.
    # 기존 코드에서는 null=True가 없어서 DB 제약 조건 에러(IntegrityError)가 발생할 수 있었습니다.
    maker = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        null=True,  # 필수 추가
        blank=True, # 필수 추가
        related_name='made_requests'
    )
    checker = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='checked_requests'
    )
    
    action_type = models.CharField(max_length=50, help_text="행위 종류")
    payload = models.JSONField(help_text="변경하려는 실제 데이터 내용")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    reason = models.TextField(blank=True, help_text="요청 사유 또는 반려 사유")
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'security_approval_requests'
        ordering = ['-created_at']

    def approve(self, checker_user):
        """승인 로직: 상태 변경 및 실제 반영 로직 트리거"""
        # maker가 존재할 때만 자가 승인 방지 로직을 태웁니다.
        if self.maker and self.maker == checker_user:
            raise ValueError("자신의 요청은 스스로 승인할 수 없습니다.") 
        
        self.status = 'APPROVED'
        self.checker = checker_user
        self.processed_at = now()
        self.save()

class AllowedIP(models.Model):
    """
    동적 IP 화이트리스트: 승인된 외근 IP 등을 관리
    """
    # [핵심 수정] 특정 유저에 종속되지 않는 '공용 오피스 IP' 등을 전역으로 허용할 수 있게 만듭니다.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,  # 필수 추가
        blank=True, # 필수 추가
        related_name='allowed_ips',
        help_text="이 IP를 할당받은 사용자 (비어있으면 공용 IP)"
    )
    ip_address = models.GenericIPAddressField(help_text="승인된 IP 주소")
    description = models.CharField(max_length=100, blank=True, help_text="예: 홍길동 사원 자택, 본사 오피스")
    is_active = models.BooleanField(default=False, help_text="보안팀 승인 여부")
    
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True, help_text="임시 허용 시 만료일")

    class Meta:
        db_table = 'security_allowed_ips'
        # user가 null일 수 있으므로 unique_together는 주의가 필요하지만, Django는 null을 각각 고유하게 취급하므로 유지해도 무방합니다.
        unique_together = ('user', 'ip_address') 
        verbose_name = "허용 IP"
        verbose_name_plural = "허용 IP 목록"

    def __str__(self):
        username = self.user.username if self.user else "공용"
        return f"{username} - {self.ip_address} ({'승인' if self.is_active else '대기'})"