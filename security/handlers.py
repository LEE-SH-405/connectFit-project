from security.registry import register_handler
from security.models import AllowedIP
# [삭제] from users.models import Device - 더 이상 사용하지 않으므로 제거합니다.

# (참고) DEVICE_REGISTRATION 핸들러는 당장 쓰지 않더라도 나중을 위해 남겨두거나 삭제하셔도 무방합니다.
# 코드를 최대한 가볍게 유지하고 싶다면 해당 블록을 지우시는 것을 추천합니다.

@register_handler("IP_REGISTRATION")
def handle_ip_approval(is_approved, payload):
    """단일 IP 승인/거부 처리"""
    if not is_approved:
        return True

    ip_addr = payload.get('ip_address')
    user_id = payload.get('user_id')

    if ip_addr and user_id:
        AllowedIP.objects.update_or_create(
            user_id=user_id,
            ip_address=ip_addr,
            defaults={'is_active': True}
        )
    return True

@register_handler("UNAUTHORIZED_ACCESS") 
def handle_unauthorized_access(is_approved, payload):
    """미등록 환경 접속 시도 통합 처리 (IP 단일 검증으로 변경됨)"""
    if not is_approved:
        return True

    ip_addr = payload.get('ip_address')
    user_id = payload.get('user_id') 

    # [수정] 기기(Device) 관련 로직을 전부 삭제하고 IP만 깔끔하게 등록합니다.
    # 단, 이전 에러에서 확인했듯 AllowedIP 모델은 user_id를 필수로 요구합니다.
    if ip_addr and user_id:
        AllowedIP.objects.update_or_create(
            user_id=user_id,
            ip_address=ip_addr,
            defaults={'is_active': True}
        )
    elif ip_addr and not user_id:
        # [주의] 로그인하지 않은 익명 사용자가 차단되어 승인 요청이 올라온 경우입니다.
        # DB 제약 조건(user_id NOT NULL) 때문에 일단 무시하고 성공(True) 처리하여
        # 승인 대기열에서 사라지게만 만듭니다.
        print(f"⚠️ 경고: 익명 사용자(user_id=None)의 IP({ip_addr}) 승인 시도는 DB에 등록할 수 없습니다.")

    return True