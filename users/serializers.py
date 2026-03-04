from rest_framework import serializers
from .models import Device, User

class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    인사팀(HR) 전용: 사원 계정 생성 및 역할(Role) 할당
    """
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'role']

    def create(self, validated_data):
        # Django의 기본 유저 생성 방식을 따라 비밀번호를 해싱하여 저장합니다.
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            role=validated_data.get('role', 'USER') # 기본은 일반 유저
        )
        return user

class DeviceRegistrationSerializer(serializers.ModelSerializer):
    """
    기기 등록 신청: 함정을 제거하거나 보완한 버전
    """
    class Meta:
        model = Device
        fields = ['device_id']

    def validate_device_id(self, value):
        # [함정 해결] 중복 기기가 있어도 '에러'로 튕기지 않고 View로 넘깁니다.
        # 여기서 튕겨버리면 보안팀이 '누가 도용을 시도했는지' 알 기회가 사라지기 때문입니다.
        # 형식 검증(길이, 특수문자 등)만 수행하는 것이 아키텍처적으로 더 유리합니다.
        if len(value) < 4:
            raise serializers.ValidationError("유효하지 않은 기기 ID 형식입니다.")
        return value