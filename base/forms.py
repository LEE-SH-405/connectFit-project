from django import forms
from .models import ServiceRequest

class ServiceRequestForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        # 사용자가 직접 입력할 항목만 지정 (status, requester 등은 제외)
        fields = ['category', 'title', 'content']
        
        # 부트스트랩 디자인 적용을 위한 위젯 설정
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '제목을 입력하세요'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': '상세 요청 내용을 입력하세요'}),
        }