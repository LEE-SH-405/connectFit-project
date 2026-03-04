# 승인 후 실행될 로직들을 보관하는 지도
APPROVAL_HANDLERS = {}

def register_handler(action_type):
    """새로운 요청 타입(A, C, D...)이 스스로를 B에 등록하는 데코레이터"""
    def decorator(func):
        APPROVAL_HANDLERS[action_type] = func
        return func
    return decorator