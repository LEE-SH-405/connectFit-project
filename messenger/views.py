from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model

# 우리가 만든 쪽지 모델과 기존 파일 첨부 모델을 불러옵니다.
from .models import Message, MessageFile

# 현재 프로젝트의 유저 모델을 안전하게 가져옵니다.
User = get_user_model()


# ✨ (수정됨) login_url을 'base:login'으로 변경하여 NoReverseMatch 에러를 방지합니다.
@login_required(login_url='base:login')
def inbox(request):
    """
    ✨ 내가 받은 쪽지들을 보여주는 '받은 쪽지함' 메인 화면입니다.
    """
    # 내(request.user)가 '받는 사람(receiver)'으로 지정된 쪽지만 최신순으로 가져옵니다.
    # ✨ (참고) order_by('-created_at') 등을 추가하면 최신순 정렬이 더 확실해집니다.
    msg_list = Message.objects.filter(receiver=request.user).order_by('-id')
    
    context = {
        # ✨ 핵심 수정: 장고 기본 알림과 겹치지 않게 이름을 변경했습니다.
        'received_messages': msg_list 
    }
    
    return render(request, 'messenger/inbox.html', context)


# ✨ (수정됨) login_url을 'base:login'으로 변경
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


# ✨ (수정됨) login_url을 'base:login'으로 변경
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


# ✨ (수정됨) login_url을 'base:login'으로 변경
@login_required(login_url='base:login')
def delete_message(request, message_id):
    """
    쪽지를 삭제합니다. 보안을 위해 오직 '받는 사람(나)'만 삭제할 수 있습니다.
    """
    message = get_object_or_404(Message, id=message_id, receiver=request.user)
    message.delete()
    messages.success(request, "쪽지가 삭제되었습니다.")
    return redirect('messenger:inbox')