from django.urls import path
from . import views

# 이 앱의 이름을 지정해두면 html에서 {% url 'messenger:inbox' %} 처럼 쉽게 부를 수 있습니다.
app_name = 'messenger'

urlpatterns = [
    # ✨ 받은 쪽지함 메인 화면
    path('inbox/', views.inbox, name='inbox'),
    
    # ✨ 쪽지 보내기 기능
    path('send/', views.send_message, name='send_message'),
    
    # ✨ 쪽지 상세 보기 및 읽음 처리 기능
    path('read/<int:message_id>/', views.read_message, name='read_message'),

    # ✨ 쪽지 삭제 기능
    path('delete/<int:message_id>/', views.delete_message, name='delete_message'),

    # ✨ (새로 추가됨) 쪽지 첨부파일 보안 다운로드 전용 주소
    path('download/<int:file_id>/', views.secure_message_download, name='secure_download'),
]