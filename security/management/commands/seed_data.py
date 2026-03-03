from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model  # 수정: get_user_model 임포트
from security.models import AuditLog, ApprovalRequest
import random

# 현재 활성화된 유저 모델 가져오기
User = get_user_model()

class Command(BaseCommand):
    help = '테스트용 보안 감사 로그 및 승인 요청 데이터를 생성합니다.'

    def handle(self, *args, **kwargs):
        self.stdout.write("🏗️  테스트 데이터 생성을 시작합니다...")

        # 1. 관리자 계정 확인 (커스텀 유저 모델에서 찾음)
        admin_user = User.objects.filter(is_superuser=True).first()
        if not admin_user:
            self.stdout.write(self.style.ERROR("❌ 관리자 계정이 없습니다. 먼저 createsuperuser를 실행하세요."))
            return

        # ... (이하 로직은 동일합니다) ...
        # 2. 감사 로그 샘플 생성
        actions = ['LOGIN_SUCCESS', 'ACCESS_DENIED', 'POLICY_UPDATE', 'FILE_DOWNLOAD']
        levels = ['INFO', 'WARNING', 'CRITICAL']
        
        for i in range(20):
            AuditLog.objects.create(
                user=admin_user,
                action=random.choice(actions),
                level=random.choice(levels),
                ip_address=f"192.168.1.{random.randint(1, 255)}",
                details=f"테스트용 자동 생성 로그 #{i+1}"
            )

        # 3. 승인 요청 샘플 생성
        request_types = ['FIREWALL_OPEN', 'USER_PROMOTION', 'DATA_EXPORT']
        
        for i in range(5):
            ApprovalRequest.objects.create(
                maker=admin_user,
                action_type=random.choice(request_types),
                payload={"reason": f"긴급 보안 점검 #{i+1}", "target": "internal_server"},
                status='PENDING'
            )

        self.stdout.write(self.style.SUCCESS(f"✅ 완료: 감사 로그 20개, 승인 요청 5개가 생성되었습니다!"))