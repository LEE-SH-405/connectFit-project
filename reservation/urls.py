from django.urls import path
from . import views

app_name = 'reservation'

urlpatterns = [
    path('', views.calendar_view, name='calendar'),
    path('create/', views.reserve_create, name='reserve_create'),
    # ✨ 특정 날짜의 예약 상세 페이지로 가는 주소 추가
    path('edit/<int:reservation_id>/', views.reserve_edit, name='reserve_edit'), # ✨ 수정 기능 추가
    path('detail/<int:year>/<int:month>/<int:day>/', views.daily_detail, name='daily_detail'),
    # ✨ 이번에 새로 추가되는 2줄입니다.
    path('mine/', views.my_reservations, name='my_reservations'),
    path('cancel/<int:reservation_id>/', views.cancel_reservation, name='cancel_reservation'),
    # ✨ 이번에 새로 추가되는 관리자 전용 2줄
    path('admin/pending/', views.admin_pending_reservations, name='admin_pending'),
    path('admin/action/<int:reservation_id>/<str:action>/', views.admin_reservation_action, name='admin_action'),
]