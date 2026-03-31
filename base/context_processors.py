# base/context_processors.py

from django.core.cache import cache
from django.contrib.auth import get_user_model

# ✨ 안 읽은 쪽지 개수를 세기 위해 쪽지 모델을 가져옵니다.
from messenger.models import Message

# ✨ (추가됨) 시스템 알림 모델을 가져옵니다.
from .models import Notification

User = get_user_model()

def online_users_processor(request):
    """
    모든 페이지(base.html)의 사이드바에 현재 접속 중인 유저 목록과
    읽지 않은 쪽지 개수를 전달합니다.
    """
    # 로그인하지 않은 방문자에게는 기본 데이터를 보냅니다.
    if not request.user.is_authenticated:
        return {
            'online_users': [], 
            'online_count': 0,
            'unread_message_count': 0  # 로그인 안 했으면 0개
        }

    # 1. 온라인 유저 확인 로직 (기존 유지)
    online_users = []
    users = User.objects.filter(is_active=True).order_by('username')
    
    for user in users:
        # 우리가 세팅해둔 Redis 캐시에서 5분 이내 활동 기록이 있는지 확인합니다.
        if cache.get(f'seen_{user.username}'):
            online_users.append(user)

    # 2. 읽지 않은 쪽지 개수 확인
    # 받는 사람이 나(request.user)이고, 읽음 여부가 False인 쪽지만 필터링해서 개수를 셉니다.
    unread_count = Message.objects.filter(receiver=request.user, is_read=False).count()

    return {
        'online_users': online_users,
        'online_count': len(online_users),
        'unread_message_count': unread_count, # 템플릿에서 쓸 변수 이름
    }

# ==============================================================================
# ✨ (새로 추가됨) 읽지 않은 시스템 알림(Notification) 개수 전달
# ==============================================================================
def notification_count_processor(request):
    """
    모든 페이지 상단 종 모양 아이콘에 띄울 '읽지 않은 알림 개수'를 전달합니다.
    """
    if request.user.is_authenticated:
        # 내가 받은 알림 중 아직 안 읽은(is_read=False) 것들의 개수를 셉니다.
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return {'unread_notifications_count': count}
    
    # 비로그인 상태면 0개
    return {'unread_notifications_count': 0}