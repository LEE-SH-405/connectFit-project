from django.db import models
from django.conf import settings
from security.storage import EncryptedFileSystemStorage
encrypted_storage = EncryptedFileSystemStorage()

# 0. 카테고리 모델 (게시판의 종류를 나눕니다)
class Category(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name="카테고리명")
    # URL에서 한글 대신 깔끔한 주소를 쓰기 위한 슬러그 필드입니다.
    slug = models.SlugField(max_length=50, unique=True, allow_unicode=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"

class Post(models.Model):
    # 0. 카테고리 연결 (어느 게시판에 속하는지 정합니다)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="카테고리")

    # 1. 제목 (최대 200자)
    title = models.CharField(max_length=200, verbose_name="제목")
    
    # 2. 내용 (길이 제한 없는 긴 텍스트) - ✨ 여기에 CKEditor 5가 적용될 거예요!
    content = models.TextField(verbose_name="내용")
    
    # 3. 작성자 (우리 시스템의 사용자 모델과 연결)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name="작성자"
    )

    # 6. 조회수 (누가 글을 읽을 때마다 올릴 숫자입니다)
    views = models.PositiveIntegerField(default=0, verbose_name="조회수")

    # 7. 좋아요 (다대다 관계)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_posts', blank=True, verbose_name="좋아요")
    
    # 9. 파일 업로드 (첨부파일 기능을 위한 필드)
    # ✨ upload_to 설정을 통해 서버에 날짜별로 깔끔하게 저장됩니다.
    file_upload = models.FileField(
        upload_to='community/files/%Y/%m/%d/', 
        storage=encrypted_storage, 
        blank=True, 
        verbose_name="첨부파일"
    )

    # 4. 작성일
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="작성일")
    
    # 5. 수정일
    updated_at = models.DateTimeField(auto_now=True, verbose_name="수정일")

    def __str__(self):
        return f"[{self.category}] {self.title}"

    class Meta:
        verbose_name = "게시글"
        verbose_name_plural = "게시글 목록"

# 8. 댓글 모델
class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments', verbose_name="게시글")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="작성자")
    content = models.TextField(verbose_name="댓글 내용")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="작성일")

    def __str__(self):
        return f"{self.author.username}의 댓글"