# users/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User  # 본인의 Custom User 모델 임포트

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    # 어드민 상세 페이지에서 'role' 필드를 볼 수 있게 설정
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('role',)}),
    )
    # 목록 화면에서 role이 보이게 설정
    list_display = ['username', 'email', 'role', 'is_staff']