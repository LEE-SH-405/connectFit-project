from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),      # 주소창이 비어있을 때 (랜딩 페이지)
    path('main/', views.main, name='main'),      # /main/ 주소로 들어올 때
    path('login/', views.login_page, name='login'), # 이름(name)을 'login'으로 약속합니다!
    path('logout/', views.logout_user, name='logout'), # 이름(name)을 'logout'으로 약속합니다!
]