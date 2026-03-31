from django import forms
from .models import Reservation, Facility

# 00:00부터 23:30까지 30분 단위 선택지 생성
TIME_CHOICES = [(f"{h:02d}:{m:02d}", f"{h:02d}:{m:02d}") for h in range(24) for m in (0, 30)]

class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['facility', 'date', 'start_time', 'end_time', 'reason']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            # 시작/종료 시간을 Select(드롭다운)로 변경하여 'v' 버튼으로 설정 가능하게 수정
            'start_time': forms.Select(choices=TIME_CHOICES, attrs={'class': 'form-select'}),
            'end_time': forms.Select(choices=TIME_CHOICES, attrs={'class': 'form-select'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '사유를 입력하세요'}),
            'facility': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'facility': '예약 시설',
            'date': '예약 일자',
            'start_time': '시작 시간',
            'end_time': '종료 시간',
            'reason': '사용 사유',
        }