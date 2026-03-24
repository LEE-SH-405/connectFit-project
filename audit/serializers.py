# audit/serializers.py

from rest_framework import serializers
from community.models import Post, Comment

class AuditCommentSerializer(serializers.ModelSerializer):
    # 작성자 ID(숫자) 대신 실제 유저네임을 뽑아옵니다.
    author_name = serializers.CharField(source='author.username', read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'author_name', 'content', 'created_at']

class AuditPostSerializer(serializers.ModelSerializer):
    # FK로 연결된 데이터들을 읽기 편하게 글자로 변환
    author_name = serializers.CharField(source='author.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True, allow_null=True)
    
    # ✨ 핵심: 게시글을 조회할 때 그 밑에 달린 댓글들까지 한 번에 포장해서 보여줍니다.
    comments = AuditCommentSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        # 파일은 빼고 텍스트 데이터 위주로 모니터링할 수 있게 필드를 구성했습니다.
        fields = ['id', 'category_name', 'title', 'content', 'author_name', 'views', 'created_at', 'comments']

# audit/serializers.py 하단에 추가

from messenger.models import Message, MessageFile

class AuditMessageFileSerializer(serializers.ModelSerializer):
    """쪽지에 첨부된 파일 내역을 예쁘게 보여주는 포장지"""
    class Meta:
        model = MessageFile
        # 파일의 실제 경로는 보안상 숨기고, 어떤 파일명(file_name)이 언제 오갔는지만 보여줍니다.
        fields = ['id', 'file_name', 'created_at']

class AuditMessageSerializer(serializers.ModelSerializer):
    """사내 쪽지 전체 내용을 보여주는 포장지"""
    # FK로 연결된 보낸 사람/받는 사람을 숫자가 아닌 이름으로 변환합니다.
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    receiver_name = serializers.CharField(source='receiver.username', read_only=True)
    
    # ✨ 핵심: 쪽지에 연결된 파일 기록들을 한 번에 묶어서 보여줍니다.
    files = AuditMessageFileSerializer(many=True, read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'sender_name', 'receiver_name', 'content', 'sent_at', 'is_read', 'files']