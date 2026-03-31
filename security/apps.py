# security/apps.py

from django.apps import AppConfig

class SecurityConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'security'

    def ready(self):
        # [핵심] 앱이 로드될 때 핸들러를 임포트하여 데코레이터가 실행되게 합니다.
        import security.handlers