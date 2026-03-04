from rest_framework import serializers
from .models import Device, User

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        # 모델에 정의된 사번(employee_id)과 속성(attributes) 필드를 추가합니다.
        fields = ['username', 'email', 'password', 'role', 'employee_id', 'attributes']

    def create(self, validated_data):
        # 1. attributes 데이터 추출 (없을 경우 빈 딕셔너리)
        attributes = validated_data.pop('attributes', {})
        
        # 2. Django의 create_user를 사용하여 사번과 속성을 함께 저장
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            role=validated_data.get('role', 'USER'),
            employee_id=validated_data.get('employee_id'), # 필수 필드 반영
            attributes=attributes                          # ABAC를 위한 데이터 반영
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