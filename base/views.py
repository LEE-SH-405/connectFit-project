from django.shortcuts import render, redirect
# 기존 login 옆에 logout 도구를 추가로 가져옵니다!
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages # 에러 메시지를 띄우기 위한 도구입니다.

def landing(request):
    # 첫 랜딩 페이지를 보여줍니다.
    return render(request, 'base/landing.html')

def main(request):
    # 로그인 성공 시, 혹은 둘러보기를 눌렀을 때 갈 메인 페이지입니다.
    return render(request, 'base/main.html')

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
            return redirect('main')
        else:
            # 5. 아이디나 비밀번호가 틀렸다면(실패), 화면에 띄워줄 에러 메시지를 장전합니다.
            messages.error(request, '아이디 또는 비밀번호가 올바르지 않습니다.')

    # POST 요청이 아니거나(처음 접속했을 때), 로그인에 실패했을 때는 그냥 다시 로그인 화면을 보여줍니다.
    return render(request, 'base/login.html')
def logout_user(request):
    # 장고의 logout 도구를 사용해 현재 브라우저의 로그인 상태를 지워버립니다.
    logout(request)
    # 로그아웃이 완료되면 다시 첫 화면(랜딩 페이지)으로 돌려보냅니다.
    return redirect('landing')