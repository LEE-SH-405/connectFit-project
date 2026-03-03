from django.db import models
from django.conf import settings
# Create your models here.
# messenger/models.py
class MessageFile(models.Model):
    file_name = models.CharField(max_length=255)
    file_path = models.FilePathField(path="/path/to/secure/storage") # 실제 파일이 저장된 서버 내 경로
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)