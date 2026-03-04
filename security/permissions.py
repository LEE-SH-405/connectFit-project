# security/permissions.py
from rest_framework import permissions

class IsHRTeam(permissions.BasePermission):
    """인사팀 권한: 계정 정보 및 ID/PW 관리"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.role == 'HR' or request.user.role == 'SUPER')

class IsSecurityTeam(permissions.BasePermission):
    """보안팀 권한: 권한 관리 및 보안 로그 확인"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.role == 'SECURITY' or request.user.role == 'SUPER')

class IsAuditTeam(permissions.BasePermission):
    """감사팀 권한: 메신저, 게시판, 파일, 로그 등 모든 DB 관리"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.role == 'AUDIT' or request.user.role == 'SUPER')