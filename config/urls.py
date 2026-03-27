"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include

# --- 해준 님이 추가한 모듈 (정적/미디어 파일 서빙용) ---
from django.conf import settings
from django.conf.urls.static import static

# --- 팀원 분이 추가한 모듈 (API 문서화용) ---
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    # 1. 관리자 페이지
    path('admin/', admin.site.urls),
    
    # 2. 화면 및 핵심 기능 (해준 님 작업)
    path('', include('base.urls')),               # 기존 랜딩/대시보드 화면
    path('community/', include('community.urls')), # 커뮤니티 앱 화면
    path('reservation/', include('reservation.urls')), # ✨ 새로 추가된 시설 예약 화면
    
    # 3. API 및 보안 통신 (팀원 작업)
    path('health/', include('security.urls_health')),  # 건강 체크 엔드포인트
    path('api/users/', include('users.urls')),         # 유저 관련 API
    path('api/security/', include('security.urls')),   # 보안 관련 API
    # path('api/messenger/', include('messenger.urls')), # (현재 주석 처리됨)
    
    # 4. API 문서화 페이지 (Swagger / Redoc)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'), # 스키마 다운로드
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'), # Swagger UI
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),       # Redoc
    
    # ✨ message/ 로 시작하는 주소는 messenger 앱에서 처리하도록 넘깁니다!
    path('message/', include('messenger.urls')),

    # ✨ 방금 만든 management 앱의 주소록을 연결해 줍니다!
    path('management/', include('management.urls')),
    path('api/audit/', include('audit.urls')),
]

# 5. 미디어 파일 설정 (해준 님 작업)
# 개발 모드(DEBUG = True)일 때, 사용자가 업로드한 미디어 파일을 서빙하기 위한 설정입니다.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


# ==============================================================================
# ✨ [보안 피드백 반영] 커스텀 에러 핸들러 지정
# 에러 번호(403, 404 등)에 상관없이 모두 우리가 만든 통합 에러 뷰로 보냅니다.
# ==============================================================================
handler400 = 'base.views.generic_error_page'  # 잘못된 요청
handler403 = 'base.views.generic_error_page'  # 권한 없음
handler404 = 'base.views.generic_error_page'  # 페이지 찾을 수 없음
handler500 = 'base.views.server_error_page'   # 서버 내부 오류