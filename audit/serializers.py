import os
from rest_framework import serializers
from community.models import Post, Comment
from messenger.models import Message, MessageFile

class AuditCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'author_name', 'content', 'created_at']

class AuditPostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True, allow_null=True)
    comments = AuditCommentSerializer(many=True, read_only=True)
    # ✨ 게시글 첨부파일 이름을 뽑아내는 필드
    file_name = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ['id', 'category_name', 'title', 'content', 'author_name', 'views', 'created_at', 'comments', 'file_name']

    def get_file_name(self, obj):
        if obj.file_upload:
            return os.path.basename(obj.file_upload.name)
        return None

class AuditMessageFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageFile
        fields = ['id', 'file_name', 'created_at']

class AuditMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    receiver_name = serializers.CharField(source='receiver.username', read_only=True)
    files = AuditMessageFileSerializer(many=True, read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'sender_name', 'receiver_name', 'content', 'sent_at', 'is_read', 'files']