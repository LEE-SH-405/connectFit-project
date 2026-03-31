import calendar
from datetime import datetime, timedelta # timedelta 추가
from django.utils import timezone         # timezone 추가
from django.shortcuts import render, redirect, get_object_or_404 # ✨ get_object_or_404 추가
from django.contrib import messages       # 에러 메시지 알림용
from django.contrib.auth.decorators import login_required, user_passes_test # ✨ 관리자 권한 확인용 추가
from .models import Facility, Reservation
from .forms import ReservationForm

# ✨ 관리자(admin/superuser)인지 확인하는 함수 추가
def is_admin(user):
    return user.is_authenticated and user.is_superuser

# 1. 메인 달력 화면
@login_required(login_url='base:login')
def calendar_view(request):
    # ✨ 수정: 달력 기준 시간도 한국 시간(localtime)으로 맞춥니다.
    now = timezone.localtime()
    year = int(request.GET.get('year', now.year))
    month = int(request.GET.get('month', now.month))
    
    cal = calendar.Calendar(firstweekday=0) 
    month_days = cal.monthdayscalendar(year, month)
    
    # ✨ 수정: 달력에 표시할 때도 '시작 시간 순서'로 정렬해서 보여줍니다.
    reservations = Reservation.objects.filter(date__year=year, date__month=month).order_by('start_time')
    facilities = Facility.objects.all()

    # 반복문에서 사용할 2000년부터 2040년(2041 직전)까지의 연도 범위 생성
    year_range = range(2000, 2041)

    context = {
        'year': year, 'month': month,
        'month_days': month_days,
        'reservations': reservations,
        'facilities': facilities,
        'today': now.date(),
        'year_range': year_range,
    }
    return render(request, 'reservation/calendar.html', context)

# 2. 예약 생성 (신청)
@login_required(login_url='base:login')
def reserve_create(request):
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            # 중복 예약 체크 로직
            facility = form.cleaned_data['facility']
            date = form.cleaned_data['date']
            start = form.cleaned_data['start_time']
            end = form.cleaned_data['end_time']

            # ✨ 검증 1: 과거 날짜 예약 시도 차단 (한국 시간 기준)
            if date < timezone.localtime().date():
                messages.error(request, "지나버린 날짜에는 예약할 수 없습니다.")
                return render(request, 'reservation/reserve_create.html', {'form': form})

            # ✨ 검증 2: 시작 시간이 종료 시간보다 늦은 경우 차단
            if start >= end:
                messages.error(request, "종료 시간은 시작 시간보다 늦어야 합니다.")
                return render(request, 'reservation/reserve_create.html', {'form': form})

            # 같은 시설, 같은 날짜에 시간이 겹치는 승인된 예약이 있는지 확인
            overlap = Reservation.objects.filter(
                facility=facility,
                date=date,
                status='APPROVED' # 승인된 예약과만 비교
            ).filter(
                start_time__lt=end, # 기존 시작시간이 새 종료시간보다 빠르고
                end_time__gt=start  # 기존 종료시간이 새 시작시간보다 늦으면 중복
            ).exists()

            if overlap:
                messages.error(request, "해당 시간에는 이미 승인된 예약이 있습니다.")
            else:
                reservation = form.save(commit=False)
                reservation.user = request.user
                reservation.status = 'PENDING'
                reservation.save()
                return redirect('reservation:calendar')
    else:
        # ✨ 핵심 수정: 기본값을 세팅할 때 UTC(now) 대신 한국 시간(localtime)을 사용합니다.
        now = timezone.localtime()
        
        # 시간 단위를 30분 단위로 올림 처리 (예: 10:55 -> 11:00)
        if now.minute < 30:
            start_default = now.replace(minute=30, second=0).strftime('%H:%M')
        else:
            start_default = (now + timedelta(hours=1)).replace(minute=0, second=0).strftime('%H:%M')
        
        # 기본 종료 시간을 시작 시간으로부터 +30분으로 자동 설정
        end_default = (datetime.strptime(start_default, '%H:%M') + timedelta(minutes=30)).strftime('%H:%M')

        initial_data = {
            'date': now.date(),
            'start_time': start_default,
            'end_time': end_default,
        }
        form = ReservationForm(initial=initial_data)
    
    return render(request, 'reservation/reserve_create.html', {'form': form})

# 3. 예약 수정
# ✨ 내 예약 수정 기능 추가 (대기 중인 예약만 수정 가능)
@login_required(login_url='base:login')
def reserve_edit(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id, user=request.user)
    
    # 이미 승인되거나 거절된 예약은 수정 불가
    if reservation.status != 'PENDING':
        messages.error(request, "이미 처리된 예약은 수정할 수 없습니다.")
        return redirect('reservation:my_reservations')

    if request.method == 'POST':
        form = ReservationForm(request.POST, instance=reservation)
        if form.is_valid():
            # 수정 시에도 시간 논리 검증 적용
            if form.cleaned_data['start_time'] >= form.cleaned_data['end_time']:
                messages.error(request, "종료 시간은 시작 시간보다 늦어야 합니다.")
            else:
                form.save()
                messages.success(request, "예약 신청 내용이 수정되었습니다.")
                return redirect('reservation:my_reservations')
    else:
        form = ReservationForm(instance=reservation)
    
    # 예약 신청 페이지(reserve_create.html)를 똑같이 사용하되 '수정 모드'임을 알림
    return render(request, 'reservation/reserve_create.html', {'form': form, 'is_edit': True})

# 4. 날짜별 예약 상세
@login_required(login_url='base:login')
def daily_detail(request, year, month, day):
    # url에서 받은 연, 월, 일로 날짜 객체 생성
    selected_date = datetime(year, month, day).date()
    
    # 해당 날짜의 모든 예약 가져오기 (시간 순으로 정렬)
    daily_reservations = Reservation.objects.filter(date=selected_date).order_by('start_time')
    
    context = {
        'selected_date': selected_date,
        'reservations': daily_reservations,
    }
    return render(request, 'reservation/daily_detail.html', context)

# 5. 내 예약 목록 보기
@login_required(login_url='base:login')
def my_reservations(request):
    """
    로그인한 사용자(request.user)가 신청한 예약만 필터링해서 보여주는 뷰입니다.
    가장 최근 날짜와 시간이 위로 오도록 내림차순('-date', '-start_time')으로 정렬합니다.
    """
    # 본인의 예약만 가져오기
    reservations = Reservation.objects.filter(user=request.user).order_by('-date', '-start_time')
    
    return render(request, 'reservation/my_reservations.html', {'reservations': reservations})

# 6. 예약 취소
@login_required(login_url='base:login')
def cancel_reservation(request, reservation_id):
    """
    예약을 취소(삭제)하는 뷰입니다.
    ✨ 해준 님의 요청: 승인 완료된 예약(APPROVED)도 취소할 수 있도록 수정되었습니다.
    """
    if request.method == 'POST':
        # 예약 번호와 요청자가 일치하는 데이터만 가져옵니다.
        reservation = get_object_or_404(Reservation, id=reservation_id, user=request.user)
        
        # 승인 여부와 상관없이 삭제를 허용합니다.
        reservation.delete()
        messages.success(request, '예약이 성공적으로 취소되었습니다.')
            
    return redirect('reservation:my_reservations')


# ==============================================================================
# ✨ 아래부터 관리자 전용 '승인 대기 목록' 및 '승인/거절 처리' 기능입니다.
# ==============================================================================

@user_passes_test(is_admin, login_url='/') # 일반 유저는 접근 불가 (메인으로 튕김)
def admin_pending_reservations(request):
    """
    관리자 전용: '승인 대기(PENDING)' 상태인 모든 예약을 보여줍니다.
    ✨ 추가 기능: 현재 시간보다 시작 시간이 지난 예약은 자동으로 '거절(REJECTED)' 처리합니다.
    """
    # ✨ 자동 거절 로직에도 localtime을 적용하여 정확한 한국 시간과 비교합니다.
    now = timezone.localtime()
    
    # 1. 자동 거절 로직
    expired_reservations = Reservation.objects.filter(
        status='PENDING'
    )

    for res in expired_reservations:
        if res.date < now.date() or (res.date == now.date() and res.start_time < now.time()):
            res.status = 'REJECTED'
            res.reason = "(시스템 자동 거절: 예약 가능 시간 경과)"
            res.save()

    # 2. 자동 거절 처리 후, 여전히 대기 중인 예약만 가져와서 화면에 보여줌
    pending_reservations = Reservation.objects.filter(status='PENDING').order_by('date', 'start_time')
    
    return render(request, 'reservation/admin_pending.html', {'reservations': pending_reservations})

@user_passes_test(is_admin, login_url='/')
def admin_reservation_action(request, reservation_id, action):
    """
    관리자가 예약을 '승인' 또는 '거절'하는 기능을 처리합니다.
    """
    if request.method == 'POST':
        reservation = get_object_or_404(Reservation, id=reservation_id)
        
        if action == 'approve':
            # ✨ 핵심 추가: 하나를 승인하면 같은 시간/장소의 다른 대기 예약들을 자동으로 거절합니다.
            overlapping_others = Reservation.objects.filter(
                facility=reservation.facility,
                date=reservation.date,
                status='PENDING'
            ).filter(
                start_time__lt=reservation.end_time,
                end_time__gt=reservation.start_time
            ).exclude(id=reservation.id)

            for other in overlapping_others:
                other.status = 'REJECTED'
                other.reason = "(자동 거절: 동일 시간대에 다른 예약이 승인됨)"
                other.save()

            reservation.status = 'APPROVED'
            messages.success(request, f"{reservation.user.username}님의 예약을 승인했습니다. 겹치는 예약들은 자동 거절되었습니다.")
        elif action == 'reject':
            reservation.status = 'REJECTED'
            messages.warning(request, f"{reservation.user.username}님의 예약을 거절했습니다.")
            
        reservation.save()
        
    return redirect('reservation:admin_pending')