from django.contrib import admin
from .models import Facility, Reservation

@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('facility', 'user', 'date', 'start_time', 'end_time', 'status')
    list_filter = ('status', 'facility', 'date')
    search_fields = ('user__username', 'reason')
    # 관리자가 승인 상태를 바로 변경할 수 있게 설정
    actions = ['approve_reservations']

    def approve_reservations(self, request, queryset):
        queryset.update(status='APPROVED')
    approve_reservations.short_description = "선택된 예약을 승인 완료로 변경"