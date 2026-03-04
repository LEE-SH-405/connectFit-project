"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # 향후 커뮤니티, 예약 기능 등의 URL을 연결할 준비가 되어 있습니다.
    path('', include('base.urls')), # 기존 랜딩/대시보드 화면
    # ✨ 새로 추가된 길: community/ 로 시작하는 주소는 community 앱으로 보내라!
    path('community/', include('community.urls')),
]

# 개발 모드(DEBUG = True)일 때, 사용자가 업로드한 미디어 파일을 서빙하기 위한 설정입니다.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)