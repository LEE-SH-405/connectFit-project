from rest_framework import serializers
from .models import Device

class DeviceRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ['device_id']

    def validate_device_id(self, value):
        # 이미 등록된 기기인지 확인
        if Device.objects.filter(device_id=value).exists():
            raise serializers.ValidationError("이미 등록 시도된 기기입니다. 승인을 기다려주세요.")
        return value