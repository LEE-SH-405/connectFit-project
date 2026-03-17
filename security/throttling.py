from rest_framework.throttling import UserRateThrottle
from .utils import record_audit_log

class GlobalDDoSThrottle(UserRateThrottle):
    scope = 'org_chart'
    rate = '10/minute'
    def allow_request(self, request, view):
        allowed = super().allow_request(request, view)
        
        # 제한을 초과한 경우 (비정상 조회 감지)
        if not allowed:
            record_audit_log(
                request, 
                action="ABNORMAL_ORG_CHART_ACCESS", 
                level="CRITICAL",
                details={"reason": "Rate limit exceeded"}
            )
            # 필요 시 여기서 request.user.is_active = False 로 계정 차단 가능 
        return allowed