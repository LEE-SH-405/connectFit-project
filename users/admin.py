from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm  # ✨ 핵심 수정: 최신 Admin 전용 폼으로 교체!
from .models import User

# 1. 최신 장고 버전에 맞춘 커스텀 유저 생성 폼
class CustomUserCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        # 장고의 기본 필드들에 우리가 만든 사번과 역할을 슬쩍 얹어줍니다.
        fields = AdminUserCreationForm.Meta.fields + ('employee_id', 'role')

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    
    # 2. 유저 추가(Add user) 화면에 칸 만들기
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('사원 추가 정보', {'fields': ('employee_id', 'role')}),
    )

    # 3. 유저 상세(수정) 화면
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('employee_id', 'role')}),
    )
    
    # 4. 목록 화면
    list_display = ['username', 'employee_id', 'email', 'role', 'is_staff']