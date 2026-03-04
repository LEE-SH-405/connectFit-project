from security.registry import register_handler
from security.models import AllowedIP
from users.models import Device

@register_handler("DEVICE_REGISTRATION")
def handle_device_approval(is_approved, payload):
    """기기 승인/거부 처리"""
    if not is_approved:
        return True # 거부 자체는 로직 에러가 아니므로 성공 반환
    
    # 승인 시 실제 Device 모델의 is_approved를 True로 변경
    # payload에서 기기 식별 정보를 꺼냅니다.
    device_id = payload.get('device_id')
    user_id = payload.get('user_id')
    
    updated_count = Device.objects.filter(
        user_id=user_id, 
        device_id=device_id
    ).update(is_approved=True)
    
    return updated_count > 0

@register_handler("IP_REGISTRATION")
def handle_ip_approval(is_approved, payload):
    """IP 승인/거부 처리"""
    if not is_approved:
        return True

    ip_addr = payload.get('ip_address')
    user_id = payload.get('user_id')

    # AllowedIP 모델에 등록하고 활성화(is_active=True) 처리
    # 이미 존재한다면 업데이트, 없다면 새로 생성 (get_or_create)
    obj, created = AllowedIP.objects.update_or_create(
        user_id=user_id,
        ip_address=ip_addr,
        defaults={'is_active': True}
    )
    
    return True