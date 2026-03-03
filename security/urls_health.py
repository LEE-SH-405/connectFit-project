# security/urls_health.py
from django.urls import path
from . import views

urlpatterns = [
    # 최상위 경로(/health/)로 들어왔을 때 바로 실행
    path('', views.health_check, name='health_check'),
]