from django.db import models
from django.conf import settings

# ✨ 1. 우리가 만든 암호화 스토리지 엔진을 불러옵니다.
from security.storage import EncryptedFileSystemStorage

# ✨ 2. 엔진 인스턴스를 하나 만들어 줍니다.
encrypted_storage = EncryptedFileSystemStorage()

# Create your models here.
# messenger/models.py

# ==============================================================================
# ✨ 쪽지에 첨부되는 파일을 관리하는 모델입니다.
# 기존 FilePathField를 실제 업로드가 가능한 FileField로 개선하고 쪽지 모델과 연결했습니다.
# ==============================================================================
class MessageFile(models.Model):
    # 1. 어떤 쪽지에 포함된 파일인지 연결합니다. (Message 모델과 연결)
    # 쪽지가 삭제되면 첨부파일 기록도 함께 삭제되도록(CASCADE) 설정했습니다.
    message = models.ForeignKey(
        'Message', 
        on_delete=models.CASCADE, 
        related_name='files', 
        verbose_name="연결된 쪽지", 
        null=True, 
        blank=True
    )

    # 2. 파일 이름 (기존 유지)
    file_name = models.CharField(max_length=255)

    # 3. 실제 파일 저장소
    # ✨ 3. [핵심] storage 옵션에 방금 만든 암호화 엔진을 장착해줍니다!
    file = models.FileField(
        upload_to='messenger/%Y/%m/%d/', 
        storage=encrypted_storage, 
        verbose_name="실제 파일", 
        null=True
    )

    # 4. 업로드한 사람 및 시간 (기존 유지)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "첨부파일"
        verbose_name_plural = "첨부파일들"


# ==============================================================================
# ✨ 유저 간 실시간 쪽지를 주고받기 위한 핵심 모델입니다.
# ==============================================================================
class Message(models.Model):
    # 1. 보낸 사람
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='sent_messages', # 내가 보낸 쪽지들을 역추적할 때 쓰는 이름
        verbose_name="보낸 사람"
    )
    
    # 2. 받는 사람
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='received_messages', # 내가 받은 쪽지들을 역추적할 때 쓰는 이름
        verbose_name="받는 사람"
    )
    
    # 3. 쪽지 내용
    content = models.TextField(verbose_name="내용")
    
    # 4. 보낸 시간 (쪽지가 생성될 때의 현재 시간이 자동으로 찍힘)
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="보낸 시간")
    
    # 5. 읽음 여부 (처음 보냈을 때는 당연히 안 읽었으므로 기본값은 False)
    is_read = models.BooleanField(default=False, verbose_name="읽음 여부")

    class Meta:
        # 데이터베이스에서 쪽지를 가져올 때, 기본적으로 '최신순(보낸 시간 역순)'으로 정렬합니다.
        ordering = ['-sent_at']
        verbose_name = "쪽지"
        verbose_name_plural = "쪽지함"

    def __str__(self):
        # 관리자 페이지 등에서 이 쪽지를 목록으로 볼 때 보여줄 텍스트입니다.
        return f"{self.sender.username}님이 {self.receiver.username}님에게 보낸 쪽지"