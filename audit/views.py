# audit/views.py

from rest_framework import views
from rest_framework.response import Response
from django.shortcuts import render
from security.permissions import IsAuditTeam

from community.models import Post
from messenger.models import Message
from .serializers import AuditPostSerializer, AuditMessageSerializer

class AuditDashboardView(views.APIView):
    """
    ✨ 감사팀 관제탑 HTML 화면을 띄워주는 뷰 
    (UserRoleManagementView와 동일한 방식)
    """
    permission_classes = [IsAuditTeam]

    def get(self, request):
        return render(request, 'audit/dashboard.html')


class AuditPostListView(views.APIView):
    """
    ✨ 게시판 데이터 JSON 반환 API
    (AuditLogListView와 동일한 방식)
    """
    permission_classes = [IsAuditTeam]

    def get(self, request):
        # 최신글 100개만 먼저 가져와서 서버 부하를 줄입니다.
        posts = Post.objects.all().order_by('-created_at')[:100]
        serializer = AuditPostSerializer(posts, many=True)
        # security 앱처럼 {"status": "success", "data": ...} 형태로 통일합니다.
        return Response({"status": "success", "data": serializer.data})


class AuditMessageListView(views.APIView):
    """
    ✨ 메신저 데이터 JSON 반환 API
    """
    permission_classes = [IsAuditTeam]

    def get(self, request):
        messages = Message.objects.all().order_by('-sent_at')[:100]
        serializer = AuditMessageSerializer(messages, many=True)
        return Response({"status": "success", "data": serializer.data})
    

import csv
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from security.utils import record_audit_log
from rest_framework import views
from django.utils.html import strip_tags
import html

class AuditDataExportView(views.APIView):
    """
    ✨ 감사팀 전용 날짜별 데이터 CSV 다운로드 API
    """
    permission_classes = [IsAuditTeam]

    def get(self, request, data_type):
        # 1. 프론트엔드에서 보낸 시작일/종료일 파라미터를 받습니다.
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
                
                # ✨ [핵심 수정] HTML 태그를 모두 날려버리고, &nbsp; 같은 기호도 일반 공백으로 바꿉니다.
                clean_content = html.unescape(strip_tags(post.content))
                
                # (선택) 엔터(줄바꿈)가 많으면 엑셀 셀이 너무 길어질 수 있으니 띄어쓰기로 바꿀 수도 있습니다.
                # clean_content = clean_content.replace('\r\n', ' ').replace('\n', ' ')

                writer.writerow([
                    post.id, category_name, post.title, 
                    clean_content, # 👈 원본 post.content 대신 세탁된 텍스트를 넣습니다!
                    post.author.username, post.views,
                    post.created_at.strftime('%Y-%m-%d %H:%M:%S')
                ])
                
            record_audit_log(request, action="EXPORT_AUDIT_POSTS", level="CRITICAL", details={"start": start_date, "end": end_date})

        elif data_type == 'messages':
            response['Content-Disposition'] = 'attachment; filename="audit_messages.csv"'
            writer = csv.writer(response)
            writer.writerow(['ID', '보낸사람', '받는사람', '내용', '읽음여부', '보낸시간'])
            
            messages = Message.objects.all().order_by('-sent_at')
            
            # ✨ 쪽지 날짜 필터링 (sent_at 기준)
            if start_date:
                messages = messages.filter(sent_at__date__gte=parse_date(start_date))
            if end_date:
                messages = messages.filter(sent_at__date__lte=parse_date(end_date))

            for msg in messages:
                writer.writerow([
                    msg.id, msg.sender.username, msg.receiver.username,
                    msg.content, '읽음' if msg.is_read else '안 읽음',
                    msg.sent_at.strftime('%Y-%m-%d %H:%M:%S')
                ])
                
            record_audit_log(request, action="EXPORT_AUDIT_MESSAGES", level="CRITICAL", details={"start": start_date, "end": end_date})

        else:
            return HttpResponse("잘못된 요청입니다.", status=400)

        return response