from django.contrib import admin
from .models import Category, Post, Comment

# Register your models here.

# 1. 카테고리 관리자 설정
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    # 관리자 페이지에서 slug가 자동으로 생성되게 도와줍니다.
    prepopulated_fields = {'slug': ('name',)}

# 2. 게시글 관리자 설정
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    # 목록 화면에서 보여줄 항목들
    list_display = ['title', 'category', 'author', 'created_at', 'views']
    # 클릭하면 상세 페이지로 들어갈 항목들
    list_display_links = ['title']
    # 오른쪽 사이드바에 필터 추가
    list_filter = ['category', 'created_at']
    # 검색 기능 추가 (제목과 내용에서 검색)
    search_fields = ['title', 'content']

# 3. 댓글 관리자 설정
@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['post', 'author', 'content', 'created_at']