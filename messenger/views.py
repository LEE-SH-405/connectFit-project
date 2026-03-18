from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model
# ✨ 파일 다운로드 및 복호화, 보안 차단을 위한 도구 추가
from django.http import HttpResponse, Http404, HttpResponseForbidden
import urllib.parse
import mimetypes

# 우리가 만든 쪽지 모델과 기존 파일 첨부 모델을 불러옵니다.
from .models import Message, MessageFile

# 현재 프로젝트의 유저 모델을 안전하게 가져옵니다.
User = get_user_model()


# ✨ login_url을 'base:login'으로 변경하여 NoReverseMatch 에러를 방지합니다.
@login_required(login_url='base:login')
def inbox(request):
    """
    ✨ 내가 받은 쪽지들을 보여주는 '받은 쪽지함' 메인 화면입니다.
    """
    # 내(request.user)가 '받는 사람(receiver)'으로 지정된 쪽지만 최신순으로 가져옵니다.
    msg_list = Message.objects.filter(receiver=request.user).order_by('-id')
    
    context = {
        # ✨ 핵심 수정: 장고 기본 알림과 겹치지 않게 이름을 변경했습니다.
        'received_messages': msg_list 
    }
    
    return render(request, 'messenger/inbox.html', context)


@login_required(login_url='base:login')
def send_message(request):
    """
    ✨ 새로운 쪽지를 작성해서 보내는 기능입니다.
    파일 첨부 기능이 업그레이드되어, 첨부파일이 있다면 함께 저장합니다.
    """
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver_id')
        content = request.POST.get('content')
        uploaded_file = request.FILES.get('attachment')

        if receiver_id and content:
            receiver = get_object_or_404(User, id=receiver_id)
            
            new_message = Message.objects.create(
                sender=request.user,
                receiver=receiver,
                content=content
            )
            
            if uploaded_file:
                MessageFile.objects.create(
                    message=new_message,
                    file=uploaded_file,
                    file_name=uploaded_file.name,
                    uploaded_by=request.user
                )

            messages.success(request, f"{receiver.username}님에게 쪽지를 보냈습니다.")
            return redirect('messenger:inbox')
        else:
            messages.error(request, "받는 사람과 내용을 모두 입력해 주세요.")

    target_user_id = request.GET.get('user')
    users = User.objects.filter(is_active=True).order_by('username')

    context = {
        'users': users,
        'target_user_id': int(target_user_id) if target_user_id else None
    }
    
    return render(request, 'messenger/send_message.html', context)


@login_required(login_url='base:login')
def read_message(request, message_id):
    """
    특정 쪽지를 클릭했을 때 내용을 보여주고, 첨부파일이 있다면 목록을 함께 불러옵니다.
    """
    message = get_object_or_404(Message, id=message_id, receiver=request.user)
    
    if not message.is_read:
        message.is_read = True
        message.save()
        
    attached_files = message.files.all()
        
    context = {
        'message': message,
        'files': attached_files
    }
    
    return render(request, 'messenger/read_message.html', context)


@login_required(login_url='base:login')
def delete_message(request, message_id):
    """
    쪽지를 삭제합니다. 보안을 위해 오직 '받는 사람(나)'만 삭제할 수 있습니다.
    """
    message = get_object_or_404(Message, id=message_id, receiver=request.user)
    message.delete()
    messages.success(request, "쪽지가 삭제되었습니다.")
    return redirect('messenger:inbox')


# ==============================================================================
# ✨ 쪽지 첨부파일 보안 다운로드 (복호화) 창구 추가!
# ==============================================================================
@login_required(login_url='base:login')
def secure_message_download(request, file_id):
    # 1. 요청받은 파일을 찾습니다.
    msg_file = get_object_or_404(MessageFile, id=file_id)

    # 2. ✨ 핵심 보안: 이 쪽지를 '보낸 사람'이거나 '받은 사람'이 아니면 가차 없이 쫓아냅니다.
    if request.user != msg_file.message.sender and request.user != msg_file.message.receiver:
        return HttpResponseForbidden("이 첨부파일을 열람할 권한이 없습니다.")

    if not msg_file.file:
        raise Http404("파일이 존재하지 않습니다.")

    # 3. 디스크에서 암호문을 꺼내어 메모리에서 마스터 키로 복호화합니다.
    file_obj = msg_file.file.open('rb')
    decrypted_data = file_obj.read()

    # 4. 파일 타입을 판별하고 다운로드 응답을 만듭니다.
    content_type, _ = mimetypes.guess_type(msg_file.file.name)
    response = HttpResponse(decrypted_data, content_type=content_type or 'application/octet-stream')

    # 5. 한글 파일명이 깨지지 않도록 예쁘게 인코딩합니다. (원래 파일명 사용)
    original_filename = msg_file.file_name or msg_file.file.name.split('/')[-1]
    encoded_filename = urllib.parse.quote(original_filename.encode('utf-8'))
    response['Content-Disposition'] = f'attachment; filename*=UTF-8\'\'{encoded_filename}'

    return response