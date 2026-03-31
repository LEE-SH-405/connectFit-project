# security/permissions.py
from rest_framework import permissions

class BaseRolePermission(permissions.BasePermission):
    """모든 커스텀 권한의 뼈대가 되는 부모 클래스"""
    allowed_roles = [] # 자식 클래스에서 정의할 권한 목록

    def has_permission(self, request, view):
        user = request.user
        
        # 1. 로그인 안 된 유저는 가차 없이 차단
        if not user.is_authenticated:
            return False
            
        # 2. 시스템 관리자(superuser)이거나 총괄(SUPER)이면 무조건 프리패스! (마스터 키)
        if user.is_superuser or getattr(user, 'role', None) == 'SUPER':
            return True
            
        # 3. 일반 유저라면 자신의 부서(role)가 allowed_roles에 있는지 확인
        return getattr(user, 'role', None) in self.allowed_roles


class IsHRTeam(BaseRolePermission):
    """인사팀 권한: 계정 정보 및 ID/PW 관리"""
    allowed_roles = ['HR']

class IsSecurityTeam(BaseRolePermission):
    """보안팀 권한: 권한 관리 및 보안 로그 확인"""
    allowed_roles = ['SECURITY']

class IsAuditTeam(BaseRolePermission):
    """감사팀 권한: 모든 DB 관리 (메신저, 게시판, 파일 등)"""
    allowed_roles = ['AUDIT']