# users/decorators.py

from django.core.exceptions import PermissionDenied
from functools import wraps

# ==============================================================================
# [ConnectFit 2nd] 커스텀 권한 검증 데코레이터
# ==============================================================================
def role_required(*allowed_roles):
    """
    뷰(View) 함수 위에 달아주면, 지정된 역할(allowed_roles)을 가진 
    사용자만 해당 페이지에 접근할 수 있도록 제한하는 데코레이터입니다.
    
    사용 예시: @role_required('HR', 'SUPER')
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            
            # 1. 로그인조차 안 한 사용자라면 접근 거부
            if not request.user.is_authenticated:
                raise PermissionDenied("로그인이 필요한 서비스입니다.")
                
            # 2. 총괄 관리자(SUPER) 또는 장고 최고 관리자(is_superuser)는 무조건 프리패스 통과!
            # getattr을 사용하여 user 객체에 role 속성이 없는 경우의 에러를 방지합니다.
            if getattr(request.user, 'role', '') == 'SUPER' or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
                
            # 3. 현재 사용자의 권한이 '허락된 명단(allowed_roles)'에 없다면 접근 거부
            if getattr(request.user, 'role', '') not in allowed_roles:
                raise PermissionDenied("이 페이지에 접근할 권한이 없습니다.")
                
            # 4. 모든 검사를 무사히 통과했다면, 원래 보여주려던 화면(view_func)을 보여줌
            return view_func(request, *args, **kwargs)
            
        return _wrapped_view
    return decorator