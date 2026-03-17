from django.shortcuts import render, redirect, get_object_or_404
# 기존 login 옆에 logout 도구를 추가로 가져옵니다!
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages # 에러 메시지를 띄우기 위한 도구입니다.

# ✨ (추가됨) 조직도 조회를 위해 권한 확인 도구와 유저 모델 도구를 가져옵니다.
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model

# ✨ (추가됨) 유저의 온라인 상태를 확인하기 위해 캐시(단기 기억 메모리) 도구를 가져옵니다.
from django.core.cache import cache

# ✨ 날짜 확인 도구와 다른 앱(게시판, 예약)의 모델(DB)을 불러옵니다!
from django.utils import timezone
from community.models import Post
from reservation.models import Reservation

# ==============================================================================
# ✨ (새로 추가됨) 현재 앱(base)의 모델과 폼을 불러옵니다.
# ==============================================================================
from .models import ServiceRequest, Attendance
from .forms import ServiceRequestForm

# 현재 장고 프로젝트에 연결된 유저 모델(DB)을 안전하게 가져옵니다.
User = get_user_model()


def landing(request):
    # 첫 랜딩 페이지를 보여줍니다.
    return render(request, 'base/landing.html')

def main(request):
    """
    ✨ 여기가 바로 대시보드(로비) 역할을 하는 메인 뷰입니다!
    로그인 성공 시, 혹은 둘러보기를 눌렀을 때 갈 메인 페이지입니다.
    게시판 최신 글과 오늘의 예약 현황을 함께 보냅니다.
    """
    # 1. 현재 시간과 오늘 날짜 구하기 (✨ timezone.localtime()으로 한국 시간에 맞춥니다!)
    now = timezone.localtime()
    today = now.date()

    # 2. 게시판(Post)에서 최신 글 5개 가져오기
    recent_posts = Post.objects.all().order_by('-created_at')[:5]

    # 3. 예약(Reservation)에서 오늘 날짜의 예약만 시간 순으로 가져오기
    today_reservations = Reservation.objects.filter(date=today).order_by('start_time')

    # 4. 화면(main.html)으로 넘겨줄 데이터 꾸러미 만들기
    context = {
        'recent_posts': recent_posts,
        'today_reservations': today_reservations,
        'today': today,
    }

    # 완성된 데이터를 품고 base/main.html로 이동합니다!
    return render(request, 'base/main.html', context)


# --- 🚀 업그레이드된 로그인 백엔드 로직 ---
def login_page(request):
    # 1. 사용자가 아이디/비밀번호를 치고 '로그인 버튼(POST)'을 눌렀을 때 작동합니다.
    if request.method == 'POST':
        # HTML 폼에서 name="username"과 name="password"로 보낸 값을 가로챕니다.
        username_input = request.POST.get('username')
        password_input = request.POST.get('password')

        # 2. 장고의 authenticate 도구로 "이 아이디와 비밀번호가 DB에 있는 게 맞는지" 검사합니다.
        user = authenticate(request, username=username_input, password=password_input)

        if user is not None:
            # 3. 일치하는 유저가 있다면(성공), 진짜로 로그인 상태를 만들어 줍니다.
            login(request, user)
            # 4. 로그인이 완료되었으니 대시보드(main) 화면으로 보냅니다!
            # ✨ (수정됨) 네임스페이스 'base:'를 추가했습니다.
            return redirect('base:main')
        else:
            # 5. 아이디나 비밀번호가 틀렸다면(실패), 화면에 띄워줄 에러 메시지를 장전합니다.
            messages.error(request, '아이디 또는 비밀번호가 올바르지 않습니다.')

    # POST 요청이 아니거나(처음 접속했을 때), 로그인에 실패했을 때는 그냥 다시 로그인 화면을 보여줍니다.
    return render(request, 'base/login.html')

def logout_user(request):
    # 장고의 logout 도구를 사용해 현재 브라우저의 로그인 상태를 지워버립니다.
    logout(request)
    # 로그아웃이 완료되면 다시 첫 화면(랜딩 페이지)으로 돌려보냅니다.
    # ✨ (수정됨) 네임스페이스 'base:'를 추가했습니다.
    return redirect('base:landing')


# ==============================================================================
# ✨ (기존 유지) 조직도 화면 전용 뷰
# ==============================================================================
# ✨ (수정됨) 로그인 주소에 네임스페이스 'base:'를 추가했습니다.
@login_required(login_url='base:login')
def organization_chart(request):
    """
    프로젝트에 가입된 모든 유저 목록(조직도)을 보여줍니다.
    로그인한 사용자만 접근할 수 있습니다.
    """
    # DB에 있는 모든 유저를 가져오되, 관리자(superuser)는 제외하고 이름(username) 순으로 정렬합니다.
    org_users = User.objects.filter(is_active=True).order_by('username')
    
    # ✨ 각 유저별로 온라인 상태인지 오프라인 상태인지 짝지어서 리스트를 만듭니다.
    users_with_status = []
    
    for user in org_users:
        # 캐시에 'seen_아이디' 기록이 남아있다면 최근 5분 내에 활동한 것(온라인)입니다.
        is_online = cache.get(f'seen_{user.username}') is not None
        
        # 유저 정보와 온라인 여부를 하나의 세트로 묶어서 저장합니다.
        users_with_status.append({
            'user': user,
            'is_online': is_online
        })
    
    context = {
        'users_with_status': users_with_status
    }
    
    # 조직도 화면(HTML)으로 데이터를 넘겨줍니다.
    return render(request, 'base/organization.html', context)


# ==============================================================================
# ✨ (새로 추가됨) 인사팀 행정 요청 전용 뷰
# ==============================================================================
# ✨ (수정됨) 로그인 주소에 네임스페이스 'base:'를 추가했습니다.
@login_required(login_url='base:login')
def hr_request_list(request):
    """
    다른 팀 유저가 인사팀에 계정 생성 등 행정 처리를 요청하는 화면입니다.
    내가 보낸 요청 목록을 확인하고, 동시에 새로운 요청을 작성할 수 있습니다.
    """
    # 1. 내가(로그인한 유저) 보낸 요청들만 최신순으로 가져옵니다.
    my_requests = ServiceRequest.objects.filter(requester=request.user).order_by('-created_at')
    
    # 2. '요청 보내기' 버튼(POST)을 눌렀을 때의 처리
    if request.method == 'POST':
        form = ServiceRequestForm(request.POST)
        if form.is_valid():
            new_request = form.save(commit=False)
            new_request.requester = request.user  # 누가 요청했는지 현재 유저로 저장
            new_request.save()
            messages.success(request, "인사팀에 행정 요청이 성공적으로 접수되었습니다.")
            return redirect('base:hr_request_list')
    else:
        # 3. 처음 페이지에 들어왔을 때는 빈 입력창(Form)을 보여줍니다.
        form = ServiceRequestForm()

    context = {
        'my_requests': my_requests,
        'form': form
    }
    
    return render(request, 'base/hr_request.html', context)