import os
import csv
import html
import urllib.parse
import mimetypes

from django.utils.html import strip_tags
from django.utils.dateparse import parse_date
from django.http import HttpResponse, FileResponse, Http404
from django.shortcuts import render, get_object_or_404
from rest_framework import views
from rest_framework.response import Response

# 다른 앱에서 가져오는 필수 모델/함수들
from security.permissions import IsAuditTeam
from security.utils import record_audit_log
from community.models import Post
from messenger.models import Message, MessageFile
from .serializers import AuditPostSerializer, AuditMessageSerializer

# 1. 관제탑 화면 렌더링
class AuditDashboardView(views.APIView):
    permission_classes = [IsAuditTeam]

    def get(self, request):
        return render(request, 'audit/dashboard.html')

# 2. 게시판 데이터 JSON 제공 (화면 표 그리기용)
class AuditPostListView(views.APIView):
    permission_classes = [IsAuditTeam]

    def get(self, request):
        posts = Post.objects.all().order_by('-created_at')[:100]
        serializer = AuditPostSerializer(posts, many=True)
        return Response({"status": "success", "data": serializer.data})

# 3. 사내 메신저 데이터 JSON 제공 (화면 표 그리기용)
class AuditMessageListView(views.APIView):
    permission_classes = [IsAuditTeam]

    def get(self, request):
        messages = Message.objects.all().order_by('-sent_at')[:100]
        serializer = AuditMessageSerializer(messages, many=True)
        return Response({"status": "success", "data": serializer.data})

# 4. ✨ 데이터 CSV (엑셀) 다운로드 뷰
class AuditDataExportView(views.APIView):
    permission_classes = [IsAuditTeam]

    def get(self, request, data_type):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')

        if data_type == 'posts':
            response['Content-Disposition'] = 'attachment; filename="audit_posts.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', '카테고리', '제목', '내용', '작성자', '조회수', '작성일'])
            
            posts = Post.objects.all().order_by('-created_at')
            if start_date:
                posts = posts.filter(created_at__date__gte=parse_date(start_date))
            if end_date:
                posts = posts.filter(created_at__date__lte=parse_date(end_date))

            for post in posts:
                category_name = post.category.name if post.category else '일반'
                # ✨ HTML 태그 및 줄바꿈 기호 제거 (엑셀 깨짐 방지)
                clean_content = html.unescape(strip_tags(post.content)).replace('\r\n', ' ').replace('\n', ' ')
                
                writer.writerow([
                    post.id, category_name, post.title, clean_content,
                    post.author.username, post.views,
                    post.created_at.strftime('%Y-%m-%d %H:%M:%S')
                ])
                
            record_audit_log(request, action="EXPORT_AUDIT_POSTS", level="CRITICAL", details={"start": start_date, "end": end_date})

        elif data_type == 'messages':
            response['Content-Disposition'] = 'attachment; filename="audit_messages.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', '보낸사람', '받는사람', '내용', '읽음여부', '보낸시간'])
            
            messages = Message.objects.all().order_by('-sent_at')
            if start_date:
                messages = messages.filter(sent_at__date__gte=parse_date(start_date))
            if end_date:
                messages = messages.filter(sent_at__date__lte=parse_date(end_date))

            for msg in messages:
                clean_content = html.unescape(strip_tags(msg.content)).replace('\r\n', ' ').replace('\n', ' ')
                writer.writerow([
                    msg.id, msg.sender.username, msg.receiver.username,
                    clean_content, '읽음' if msg.is_read else '안 읽음',
                    msg.sent_at.strftime('%Y-%m-%d %H:%M:%S')
                ])
                
            record_audit_log(request, action="EXPORT_AUDIT_MESSAGES", level="CRITICAL", details={"start": start_date, "end": end_date})

        else:
            return HttpResponse("잘못된 요청입니다.", status=400)

        return response

# 5. ✨ 첨부파일 다운로드 (복호화) 뷰
class AuditFileDownloadView(views.APIView):
    permission_classes = [IsAuditTeam]

    def get(self, request, file_type, obj_id):
        # file_type 파라미터를 통해 게시판(post)인지 쪽지(message)인지 분기합니다.
        if file_type == 'post':
            obj = get_object_or_404(Post, id=obj_id)
            file_field = obj.file_upload
            file_name = os.path.basename(file_field.name) if file_field else ""
        elif file_type == 'message':
            obj = get_object_or_404(MessageFile, id=obj_id)
            file_field = obj.file
            file_name = obj.file_name
        else:
            return HttpResponse("잘못된 요청입니다.", status=400)

        if not file_field:
            raise Http404("파일이 존재하지 않습니다.")

        # 한글 파일명 세팅 및 파일 오픈
        encoded_file_name = urllib.parse.quote(file_name.encode('utf-8'))
        content_type, _ = mimetypes.guess_type(file_name)
        
        response = FileResponse(file_field.open('rb'), content_type=content_type or 'application/octet-stream')
        response['Content-Disposition'] = f"attachment; filename*=UTF-8''{encoded_file_name}"

        # 파일 열람 로그 기록
        record_audit_log(request, action=f"AUDIT_DOWNLOAD_{file_type.upper()}_FILE", level="CRITICAL", details={"file_id": obj_id, "file_name": file_name})

        return response