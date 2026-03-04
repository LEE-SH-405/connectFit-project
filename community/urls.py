from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    path('', views.community_main, name='community_main'),
    path('write/', views.community_write, name='community_write'),
    
    # ✨ 새로 추가된 상세 보기 주소! (예: /community/1/ 이면 1번 글을 보여줍니다)
    path('<int:pk>/', views.community_detail, name='community_detail'),

    # ✨ 새로 추가된 수정, 삭제 주소!
    path('<int:pk>/edit/', views.community_edit, name='community_edit'),
    path('<int:pk>/delete/', views.community_delete, name='community_delete'),

    # ✨ 새로 추가된 내가 쓴 글 주소!
    path('my-posts/', views.community_my_posts, name='community_my_posts'),
]