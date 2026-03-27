# base/views.py 

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages 
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import timezone
from community.models import Post
from reservation.models import Reservation
import csv
from django.http import HttpResponse
import datetime

# ✨ Notification 모델도 함께 불러옵니다.
from .models import ServiceRequest, Attendance, Notification
from .forms import ServiceRequestForm

# ==============================================================================
# ✨ 우리가 만든 권한 검증 '문지기(데코레이터)'를 불러옵니다!
# (users 앱의 decorators.py에 저장해 두었다고 가정합니다)
# ==============================================================================
from users.decorators import role_required 

User = get_user_model()


def landing(request):
    return render(request, 'base/landing.html')

@login_required(login_url='base:login')
def main(request):
    now = timezone.localtime()
    today = now.date()

    recent_posts = Post.objects.all().order_by('-created_at')[:5]
    today_reservations = Reservation.objects.filter(date=today).order_by('start_time')
    attendance = Attendance.objects.filter(user=request.user, date=today).first()

    context = {
        'recent_posts': recent_posts,
        'today_reservations': today_reservations,
        'attendance': attendance,  
        'today': today,
    }
    return render(request, 'base/main.html', context)


def login_page(request):
    if request.method == 'POST':
        username_input = request.POST.get('username')
        password_input = request.POST.get('password')

        user = authenticate(request, username=username_input, password=password_input)

        if user is not None:
            login(request, user)
            return redirect('base:main')
        else:
            messages.error(request, '아이디 또는 비밀번호가 올바르지 않습니다.')

    return render(request, 'base/login.html')

def logout_user(request):
    logout(request)
    return redirect('base:landing')


@login_required(login_url='base:login')
def organization_chart(request):
    org_users = User.objects.filter(is_active=True).order_by('username')
    users_with_status = []
    
    for user in org_users:
        is_online = cache.get(f'seen_{user.username}') is not None
        users_with_status.append({'user': user, 'is_online': is_online})
    
    context = {'users_with_status': users_with_status}
    return render(request, 'base/organization.html', context)


# ==============================================================================
# ✨ (사원용) 인사팀 행정 요청 전용 뷰
# ==============================================================================
@login_required(login_url='base:login')
def hr_request_list(request):
    my_requests = ServiceRequest.objects.filter(requester=request.user).order_by('-created_at')
    
    if request.method == 'POST':
        form = ServiceRequestForm(request.POST)
        if form.is_valid():
            new_request = form.save(commit=False)
            new_request.requester = request.user
            new_request.save()
            messages.success(request, "인사팀에 행정 요청이 성공적으로 접수되었습니다.")
            return redirect('base:hr_request_list')
    else:
        form = ServiceRequestForm()

    context = {
        'my_requests': my_requests,
        'form': form
    }
    return render(request, 'base/hr_request.html', context)


# ==============================================================================
# ✨ (관리자용) 전 직원 업무 요청 관리 뷰 (승인/반려 처리 및 알림 발송)
# ==============================================================================
# 기존의 지저분한 if not is_admin: 코드를 지우고, 데코레이터 한 줄로 끝냅니다!
@login_required(login_url='base:login')
@role_required(['HR', 'SUPER']) # [수정] decorators.py 구현 방식에 맞게 리스트 형태로 전달
def admin_request_manage(request):
    """ 관리자(HR, SUPER)가 사원들의 요청을 보고 처리하는 페이지입니다. """

    if request.method == 'POST':
        req_id = request.POST.get('request_id')
        new_status = request.POST.get('status')
        feedback = request.POST.get('admin_feedback', '')
        
        target_req = get_object_or_404(ServiceRequest, id=req_id)
        
        # 상태가 변경되었을 때만 알림을 보냅니다.
        status_changed = target_req.status != new_status
        
        target_req.status = new_status
        target_req.admin_feedback = feedback
        target_req.save()
        
        # ✨ 상태가 바뀌었다면 해당 사원에게 알림 객체를 생성합니다.
        if status_changed:
            Notification.objects.create(
                user=target_req.requester,
                message=f"요청하신 [{target_req.title}] 건의 상태가 '{target_req.get_status_display()}'(으)로 변경되었습니다."
            )

        messages.success(request, f"[{target_req.title}] 요청이 '{target_req.get_status_display()}' 상태로 변경되었습니다.")
        return redirect('base:admin_request_manage')

    # 모든 사원의 요청을 가져옵니다.
    all_requests = ServiceRequest.objects.all().order_by('-created_at')
    
    return render(request, 'base/admin_hr_request.html', {
        'all_requests': all_requests,
        'status_choices': ServiceRequest.STATUS_CHOICES
    })


# ==============================================================================
# ✨ 근태 관리 - 출근/퇴근 처리 및 기록 보기 뷰
# ==============================================================================
@login_required(login_url='base:login')
def check_in(request):
    if request.method == 'POST':
        now = timezone.localtime()
        today = now.date()
        attendance, created = Attendance.objects.get_or_create(user=request.user, date=today, defaults={'status': 'NORMAL'})
        
        if not attendance.check_in:
            attendance.check_in = now
            work_start_time = now.replace(hour=9, minute=0, second=0, microsecond=0)
            if now > work_start_time:
                attendance.status = 'LATE'
            attendance.save()
            messages.success(request, f"[{now.strftime('%H:%M:%S')}] 출근 완료! 오늘도 화이팅입니다.")
        else:
            messages.warning(request, "이미 출근 기록이 있습니다.")
    return redirect('base:main')

@login_required(login_url='base:login')
def check_out(request):
    if request.method == 'POST':
        now = timezone.localtime()
        today = now.date()
        attendance = Attendance.objects.filter(user=request.user, date=today).first()
        
        if attendance and attendance.check_in:
            if not attendance.check_out:
                attendance.check_out = now
                attendance.save()
                messages.success(request, f"[{now.strftime('%H:%M:%S')}] 퇴근 완료! 수고하셨습니다.")
            else:
                messages.warning(request, "이미 퇴근 처리가 완료되었습니다.")
        else:
            messages.error(request, "출근 기록이 없어 퇴근 처리가 불가능합니다.")
    return redirect('base:main')

@login_required(login_url='base:login')
def attendance_history(request):
    today = timezone.localtime().date()
    try:
        year = int(request.GET.get('year'))
    except (TypeError, ValueError):
        year = today.year
    try:
        month = int(request.GET.get('month'))
    except (TypeError, ValueError):
        month = today.month
        
    if month == 1:
        prev_month, prev_year = 12, year - 1
    else:
        prev_month, prev_year = month - 1, year
        
    if month == 12:
        next_month, next_year = 1, year + 1
    else:
        next_month, next_year = month + 1, year

    my_history = Attendance.objects.filter(user=request.user, date__year=year, date__month=month).order_by('-date')
    
    stats = {
        'normal': my_history.filter(status='NORMAL').count(),
        'late': my_history.filter(status='LATE').count(),
        'early': my_history.filter(status='EARLY').count(),
        'absent': my_history.filter(status='ABSENT').count(),
        'sick': my_history.filter(status='SICK').count(),
        'annual': my_history.filter(status='ANNUAL').count(),
    }
    
    context = {
        'my_history': my_history, 'current_year': year, 'current_month': month,
        'prev_year': prev_year, 'prev_month': prev_month, 'next_year': next_year, 'next_month': next_month, 'stats': stats,
    }
    return render(request, 'base/attendance_history.html', context)


# ==============================================================================
# ✨ (관리자용) 전 직원 근태 관리
# ==============================================================================
# 여기도 데코레이터를 달고 중복되던 권한 검사 코드를 싹 지웠습니다!
@login_required(login_url='base:login')
@role_required(['HR', 'SUPER']) # [수정] decorators.py 구현 방식에 맞게 리스트 형태로 전달
def admin_attendance_manage(request):
    if request.method == 'POST':
        target_user_id = request.POST.get('user_id')
        target_date_str = request.POST.get('target_date')
        new_status = request.POST.get('status')
        new_note = request.POST.get('note')
        
        try:
            target_user = User.objects.get(id=target_user_id)
            target_date = datetime.datetime.strptime(target_date_str, '%Y-%m-%d').date()
            attendance, created = Attendance.objects.get_or_create(user=target_user, date=target_date, defaults={'status': new_status, 'note': new_note})
            if not created:
                attendance.status = new_status
                attendance.note = new_note
                attendance.save()
            messages.success(request, f"{target_user.username} 사원의 {target_date_str} 근태 상태가 [{attendance.get_status_display()}] (으)로 수정되었습니다.")
        except Exception as e:
            messages.error(request, f"수정 중 오류가 발생했습니다: {str(e)}")
        return redirect(f"{request.path}?date={target_date_str}")

    target_date_str = request.GET.get('date')
    if target_date_str:
        try:
            target_date = datetime.datetime.strptime(target_date_str, '%Y-%m-%d').date()
        except ValueError:
            target_date = timezone.localtime().date()
    else:
        target_date = timezone.localtime().date()

    all_users = User.objects.filter(is_active=True).order_by('username')
    attendance_list = [{'user': u, 'record': Attendance.objects.filter(user=u, date=target_date).first()} for u in all_users]
        
    context = {
        'target_date': target_date.strftime('%Y-%m-%d'),
        'attendance_list': attendance_list,
        'status_choices': Attendance.STATUS_CHOICES,
    }
    return render(request, 'base/admin_attendance.html', context)


# ==============================================================================
# ✨ (관리자용) 전 직원 근태 엑셀 다운로드
# ==============================================================================
# 마찬가지로 데코레이터를 달아 파일 유출을 방지합니다.
@login_required(login_url='base:login')
@role_required(['HR', 'SUPER']) # [수정] decorators.py 구현 방식에 맞게 리스트 형태로 전달
def export_attendance_excel(request):
        
    target_date_str = request.GET.get('date')
    if target_date_str:
        try:
            target_date = datetime.datetime.strptime(target_date_str, '%Y-%m-%d').date()
        except ValueError:
            target_date = timezone.localtime().date()
    else:
        target_date = timezone.localtime().date()
        
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="attendance_report_{target_date}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['사원명', '근무 일자', '출근 시간', '퇴근 시간', '상태', '비고'])
    
    all_users = User.objects.filter(is_active=True).order_by('username')
    for u in all_users:
        record = Attendance.objects.filter(user=u, date=target_date).first()
        if record:
            check_in_str = record.check_in.strftime("%H:%M:%S") if record.check_in else "-"
            check_out_str = record.check_out.strftime("%H:%M:%S") if record.check_out else "-"
            status_str = record.get_status_display()
            note_str = record.note if record.note else "-"
        else:
            check_in_str = check_out_str = note_str = "-"
            status_str = "결근(기록없음)"
        writer.writerow([u.username, target_date.strftime("%Y-%m-%d"), check_in_str, check_out_str, status_str, note_str])
    return response


# ==============================================================================
# ✨ [보안 피드백 반영] 공통 에러 핸들러 뷰 (정보 노출 방어)
# ==============================================================================
def generic_error_page(request, exception=None):
    """
    400(잘못된 요청), 403(권한 없음), 404(페이지 없음) 에러 발생 시
    해커에게 서버 상태를 노출하지 않기 위해 모두 동일한 에러 화면으로 연결합니다.
    """
    return render(request, 'base/error.html')

def server_error_page(request):
    """
    500(서버 내부 오류) 에러 전용 뷰입니다.
    마찬가지로 동일한 통합 에러 화면을 보여줍니다.
    """
    return render(request, 'base/error.html')