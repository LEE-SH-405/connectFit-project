from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),      # 주소창이 비어있을 때 (랜딩 페이지)
    path('main/', views.main, name='main'),      # /main/ 주소로 들어올 때 (대시보드)
    path('login/', views.login_page, name='login'), # 로그인
    path('logout/', views.logout_user, name='logout'), # 로그아웃
    
    # ✨ (추가됨) 조직도 화면 접속 주소
    path('organization/', views.organization_chart, name='organization'), 
]