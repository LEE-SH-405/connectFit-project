# management/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import DepartmentRequest, EmployeeHistoryLog

# ✨ 커스텀 권한 데코레이터 불러오기
from users.decorators import role_required

# 기존에 있던 is_hr_or_audit 커스텀 체크 함수는 
# 우리가 만든 role_required 데코레이터로 완벽히 대체 가능하므로 삭제했습니다.

# 1. 요청 작성 뷰 (누구나 가능)
@login_required(login_url='base:login')
def request_create(request):
    if request.method == 'POST':
        target_department = request.POST.get('target_department')
        title = request.POST.get('title')
        content = request.POST.get('content')
        
        if target_department and title and content:
            DepartmentRequest.objects.create(
                requester=request.user,
                target_department=target_department,
                title=title,
                content=content
            )
            messages.success(request, "요청이 성공적으로 접수되었습니다.")
            return redirect('management:my_request_list')
    
    departments = DepartmentRequest.DEPARTMENT_CHOICES
    return render(request, 'management/request_create.html', {'departments': departments})

# 2. 내 요청 목록 보기 (일반 사원용)
@login_required(login_url='base:login')
def my_request_list(request):
    my_requests = DepartmentRequest.objects.filter(requester=request.user).order_by('-created_at')
    return render(request, 'management/my_requests.html', {'my_requests': my_requests})

# 3. 요청 상세 보기 및 상태 변경 (공통/관리자)
@login_required(login_url='base:login')
def request_detail(request, pk):
    req = get_object_or_404(DepartmentRequest, pk=pk)
    
    # ✨ 보안: 작성자 본인이거나, 해당 부서 관리자(HR/AUDIT/SUPER)만 볼 수 있게 제한
    # (본인 검증이 들어가야 하므로 이 부분은 뷰 내부에 if문으로 남겨둡니다.)
    user_role = getattr(request.user, 'role', '')
    is_manager = request.user.is_superuser or user_role in ['HR', 'AUDIT', 'SUPER']
    
    can_view = (req.requester == request.user) or is_manager
    if not can_view:
        messages.error(request, "해당 문서를 볼 권한이 없습니다.")
        return redirect('base:main')

    # 관리자가 상태를 변경(POST)했을 때 처리
    if request.method == 'POST' and is_manager:
        new_status = request.POST.get('status')
        if new_status:
            req.status = new_status
            req.save()
            messages.success(request, f"요청 상태가 '{req.get_status_display()}'(으)로 변경되었습니다.")
            return redirect('management:request_detail', pk=pk)

    return render(request, 'management/request_detail.html', {'req': req})

# 4. 통합 관리자 대시보드
# ✨ 기존 @user_passes_test를 지우고 직관적인 데코레이터로 변경!
@login_required(login_url='/')
@role_required('HR', 'AUDIT')
def hr_audit_dashboard(request):
    history_logs = EmployeeHistoryLog.objects.select_related('target_user', 'changed_by').all()[:50] 
    user_role = getattr(request.user, 'role', '')
    
    if request.user.is_superuser or user_role in ['AUDIT', 'SUPER']:
        incoming_requests = DepartmentRequest.objects.all().order_by('-created_at')
    else:
        incoming_requests = DepartmentRequest.objects.filter(target_department=user_role).order_by('-created_at')
        
    context = {
        'history_logs': history_logs,
        'incoming_requests': incoming_requests,
        'user_dept': user_role,
    }
    return render(request, 'management/hr_audit_dashboard.html', context)