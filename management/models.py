from django.db import models
from django.conf import settings

# ==============================================================================
# 1. 통합 부서 요청 모델 (모든 사원 -> 타 부서 요청용)
# ==============================================================================
class DepartmentRequest(models.Model):
    """타 부서로 업무나 지원을 요청하는 통합 요청 시스템"""
    
    # 요청을 받을 대상 부서 정의 (사내 실제 부서명에 맞게 언제든 수정 가능합니다)
    DEPARTMENT_CHOICES = [
        ('HR', '인사팀'),
        ('AUDIT', '감사팀'),
        ('IT', 'IT지원팀'),
        ('FACILITY', '총무/시설팀'),
        ('FINANCE', '재무팀'),
    ]

    STATUS_CHOICES = [
        ('PENDING', '접수 대기'),
        ('IN_PROGRESS', '처리 중'),
        ('COMPLETED', '처리 완료'),
        ('REJECTED', '반려됨'),
    ]

    # settings.AUTH_USER_MODEL을 써서 해준 님의 기존 유저 모델과 완벽하게 연결합니다.
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_requests', verbose_name="요청자")
    target_department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES, verbose_name="요청 대상 부서")
    
    title = models.CharField(max_length=200, verbose_name="요청 제목")
    content = models.TextField(verbose_name="요청 내용") 
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', verbose_name="진행 상태")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="요청 일시")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="최근 업데이트")

    class Meta:
        verbose_name = "부서 간 요청"
        verbose_name_plural = "부서 간 요청 목록"

    def __str__(self):
        return f"[{self.get_target_department_display()}] {self.title} - {self.requester.username}"


# ==============================================================================
# 2. 사원 정보 변경 이력 모델 (인사/감사팀 열람용 Audit Log)
# ==============================================================================
class EmployeeHistoryLog(models.Model):
    """사원의 부서 이동, 직급 변경, 권한 변경 등을 기록하는 감사(Audit) 로그"""
    
    target_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='history_logs', verbose_name="대상 사원")
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='made_changes', verbose_name="변경 처리자")
    
    change_category = models.CharField(max_length=50, verbose_name="변경 항목") # 예: '부서 이동', '직급 승진'
    previous_value = models.CharField(max_length=100, verbose_name="변경 전 데이터")
    new_value = models.CharField(max_length=100, verbose_name="변경 후 데이터")
    
    reason = models.CharField(max_length=200, blank=True, verbose_name="변경 사유")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="변경 일시")

    class Meta:
        verbose_name = "인사/감사 이력 로그"
        verbose_name_plural = "인사/감사 이력 로그 목록"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.target_user.username} - {self.change_category} 변경 ({self.created_at.strftime('%Y-%m-%d')})"