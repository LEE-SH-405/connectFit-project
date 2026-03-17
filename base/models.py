from django.db import models
from django.conf import settings
from django.utils import timezone

# base/models.py

# 1. 근태 관리 모델
class Attendance(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attendances', verbose_name="직원")
    date = models.DateField(default=timezone.now, verbose_name="근무 일자")
    check_in = models.DateTimeField(null=True, blank=True, verbose_name="출근 시간")
    check_out = models.DateTimeField(null=True, blank=True, verbose_name="퇴근 시간")
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']
        verbose_name = "근태 기록"
        verbose_name_plural = "근태 관리"

# 2. 인사팀 행정 요청 모델
class ServiceRequest(models.Model):
    CATEGORY_CHOICES = [
        ('ACCOUNT', '신입/기존 계정 생성 및 수정'),
        ('EQUIP', '장비 및 비품 지원 요청'),
        ('HR_INFO', '인사 정보 기록 변경'),
        ('ETC', '기타 행정 요청'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', '승인 대기'),
        ('IN_PROGRESS', '처리 중'),
        ('COMPLETED', '완료'),
        ('REJECTED', '반려'),
    ]

    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='my_requests', verbose_name="요청자")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='ACCOUNT', verbose_name="요청 분류")
    title = models.CharField(max_length=200, verbose_name="제목")
    content = models.TextField(verbose_name="요청 상세 내용")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', verbose_name="진행 상태")
    admin_feedback = models.TextField(null=True, blank=True, verbose_name="인사팀 피드백")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="요청일")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="최종 수정일")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "행정 요청"
        verbose_name_plural = "행정 요청 관리"