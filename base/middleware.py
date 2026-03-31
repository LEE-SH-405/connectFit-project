from django.core.cache import cache
from django.utils import timezone

class ActiveUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 1. 로그인한 유저가 사이트의 어떤 페이지든 돌아다니면 작동합니다.
        if request.user.is_authenticated:
            # 2. 캐시(임시 메모리)에 'seen_아이디' 라는 이름표로 현재 시간을 기록합니다.
            # 3. 300은 300초(5분)를 의미합니다. 5분 동안 아무것도 안 하면 이 기록은 자동으로 소멸됩니다!
            cache.set(f'seen_{request.user.username}', timezone.now(), 300)
            
        response = self.get_response(request)
        return response