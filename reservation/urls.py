from django.urls import path
from . import views

app_name = 'reservation'

urlpatterns = [
    path('', views.calendar_view, name='calendar'),
    path('create/', views.reserve_create, name='reserve_create'),
    # ✨ 수정 기능 주소
    path('edit/<int:reservation_id>/', views.reserve_edit, name='reserve_edit'), 
    path('detail/<int:year>/<int:month>/<int:day>/', views.daily_detail, name='daily_detail'),
    # ✨ 내 예약 및 취소 관련 주소
    path('mine/', views.my_reservations, name='my_reservations'),
    path('cancel/<int:reservation_id>/', views.cancel_reservation, name='cancel_reservation'),
    # ✨ 관리자 전용 승인 및 처리 주소
    path('admin/pending/', views.admin_pending_reservations, name='admin_pending'),
    path('admin/action/<int:reservation_id>/<str:action>/', views.admin_reservation_action, name='admin_action'),
]