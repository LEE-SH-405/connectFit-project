# security/storage.py

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.files.base import ContentFile
from cryptography.fernet import Fernet
import logging

logger = logging.getLogger(__name__)

class EncryptedFileSystemStorage(FileSystemStorage):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # settings.py에서 마스터 키를 가져와 암호화/복호화 엔진(Fernet) 장착
        if not settings.FILE_ENCRYPTION_KEY:
            raise ValueError("FILE_ENCRYPTION_KEY가 설정되지 않았습니다. .env 파일을 확인하세요.")
        self.fernet = Fernet(settings.FILE_ENCRYPTION_KEY.encode())

    def _save(self, name, content):
        """
        파일이 하드디스크에 저장되기 '직전'에 가로채서 암호화합니다.
        """
        # 1. 사용자가 올린 원본 데이터를 읽어들입니다.
        original_data = content.read()
        
        # 2. 마스터 키를 이용해 데이터를 갈아버립니다 (암호화).
        encrypted_data = self.fernet.encrypt(original_data)
        
        # 3. 암호화된 쓰레기(?) 데이터로 새로운 파일 객체를 만듭니다.
        encrypted_file = ContentFile(encrypted_data)
        
        # 4. 부모 클래스(장고 기본 엔진)에게 암호화된 파일을 넘겨 실제 디스크에 저장하게 합니다.
        return super()._save(name, encrypted_file)

    def _open(self, name, mode='rb'):
        """
        서버에서 파일을 읽어올 때 디스크의 암호문을 원본으로 복구합니다.
        """
        # 1. 디스크에서 암호화된 파일을 읽어옵니다.
        file_obj = super()._open(name, mode)
        encrypted_data = file_obj.read()
        
        try:
            # 2. 메모리 상에서 복호화하여 깨끗한 원본 데이터를 살려냅니다.
            decrypted_data = self.fernet.decrypt(encrypted_data)
            return ContentFile(decrypted_data)
        except Exception as e:
            # 암호화되기 전의 옛날 파일이거나 마스터 키가 안 맞으면 에러 로그를 남깁니다.
            logger.error(f"파일 복호화 실패 (키 불일치 또는 비암호화 파일): {name}")
            file_obj.seek(0)
            return file_obj # 에러 방지를 위해 원본 그대로 반환