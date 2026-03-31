from django.db import models
from django.conf import settings

class Facility(models.Model):
    """예약 가능한 시설 정보 (대회의실, 소회의실, 체육관 등)"""
    name = models.CharField(max_length=100, verbose_name="시설 이름")
    description = models.TextField(blank=True, verbose_name="시설 설명")

    def __str__(self):
        return self.name

class Reservation(models.Model):
    """시설 예약 정보"""
    # 예약 상태 정의 (무조건 승인 대기 상태로 시작)
    STATUS_CHOICES = [
        ('PENDING', '승인 대기'),
        ('APPROVED', '승인 완료'),
        ('REJECTED', '승인 거절'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name="예약자"
    )
    facility = models.ForeignKey(
        Facility, 
        on_delete=models.CASCADE, 
        verbose_name="예약 시설"
    )
    
    date = models.DateField(verbose_name="예약 날짜")
    start_time = models.TimeField(verbose_name="시작 시간")
    end_time = models.TimeField(verbose_name="종료 시간")
    
    reason = models.TextField(verbose_name="사유")
    
    # 승인 시스템 핵심 필드
    status = models.CharField(
        max_length=10, 
        choices=STATUS_CHOICES, 
        default='PENDING', 
        verbose_name="예약 상태"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="신청 일시")

    class Meta:
        verbose_name = "시설 예약"
        verbose_name_plural = "시설 예약 목록"

    def __str__(self):
        return f"{self.date} {self.facility.name} - {self.user}"