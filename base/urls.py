from django.urls import path
from . import views

# ✨ (중요) 앱의 이름표를 'base'라고 붙여줍니다. 
# 이렇게 해야 {% url 'base:hr_request_list' %} 처럼 다른 앱과 헷갈리지 않게 부를 수 있습니다.
app_name = 'base'

urlpatterns = [
    path('', views.landing, name='landing'),      # 주소창이 비어있을 때 (랜딩 페이지)
    path('main/', views.main, name='main'),      # /main/ 주소로 들어올 때 (대시보드)
    path('login/', views.login_page, name='login'), # 로그인
    path('logout/', views.logout_user, name='logout'), # 로그아웃
    
    # ✨ (기존) 조직도 화면 접속 주소
    path('organization/', views.organization_chart, name='organization'), 

    # ==============================================================================
    # ✨ (새로 추가됨) 인사팀 행정 요청 페이지 주소
    # ==============================================================================
    path('hr-request/', views.hr_request_list, name='hr_request_list'),
]