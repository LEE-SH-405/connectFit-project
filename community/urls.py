from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    # 기존 게시판 주소들
    path('', views.community_main, name='community_main'),
    path('write/', views.community_write, name='community_write'),
    path('<int:pk>/', views.community_detail, name='community_detail'),
    path('<int:pk>/edit/', views.community_edit, name='community_edit'),
    path('<int:pk>/delete/', views.community_delete, name='community_delete'),
    path('my-posts/', views.community_my_posts, name='community_my_posts'),
    
    # 댓글 작성 및 삭제 주소
    path('<int:pk>/comment/create/', views.comment_create, name='comment_create'),
    path('comment/<int:comment_pk>/delete/', views.comment_delete, name='comment_delete'),

    # ✨ (새로 추가됨) 첨부파일 보안 다운로드 전용 주소
    path('<int:post_id>/download/', views.secure_post_download, name='secure_download'),
]