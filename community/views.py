from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, HttpResponse, Http404 # ✨ HttpResponse, Http404 추가
from .models import Post, Category, Comment
import urllib.parse # ✨ 파일명 인코딩용 추가
import mimetypes    # ✨ 파일 타입 판별용 추가

# 1. 게시판 메인 화면 (전체 글 보기)
def community_main(request):
    # DB에서 모든 글을 최신순으로 가져옵니다.
    posts = Post.objects.all().order_by('-created_at')
    context = {'posts': posts}
    return render(request, 'community/community_main.html', context)

# 2. 글쓰기 기능
@login_required(login_url='base:login')
def community_write(request):
    if request.method == 'POST':
        title_input = request.POST.get('title')
        content_input = request.POST.get('content')
        category_id = request.POST.get('category')
        file_input = request.FILES.get('file_upload')

        category_obj = None
        if category_id:
            category_obj = Category.objects.get(id=category_id)

        Post.objects.create(
            title=title_input,
            content=content_input,
            category=category_obj,
            author=request.user,  # 현재 로그인한 사용자를 작성자로 지정
            file_upload=file_input
        )
        return redirect('community:community_main')

    categories = Category.objects.all()
    context = {'categories': categories}
    return render(request, 'community/community_write.html', context)

# 3. 글 상세 보기
def community_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)
    # 조회수를 1 올리고 저장합니다.
    post.views += 1
    post.save()
    context = {'post': post}
    return render(request, 'community/community_detail.html', context)

# 4. 글 수정하기
@login_required(login_url='base:login')
def community_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    
    # 작성자 본인인지 확인하는 보안 로직
    if request.user != post.author:
        return HttpResponseForbidden("수정 권한이 없습니다.")

    if request.method == 'POST':
        post.title = request.POST.get('title')
        post.content = request.POST.get('content')
        
        category_id = request.POST.get('category')
        if category_id:
            post.category = Category.objects.get(id=category_id)
        else:
            post.category = None
            
        file_input = request.FILES.get('file_upload')
        if file_input:
            post.file_upload = file_input

        post.save()
        return redirect('community:community_detail', pk=post.id)

    categories = Category.objects.all()
    context = {'post': post, 'categories': categories}
    return render(request, 'community/community_edit.html', context)

# 5. 글 삭제하기
@login_required(login_url='base:login')
def community_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    
    if request.user != post.author:
        return HttpResponseForbidden("삭제 권한이 없습니다.")
        
    if request.method == 'POST':
        post.delete()
        return redirect('community:community_main')
    
    return redirect('community:community_detail', pk=post.id)

# 6. 내가 쓴 글만 필터링해서 보기
@login_required(login_url='base:login')
def community_my_posts(request):
    # 로그인한 사용자(request.user)의 글만 가져옵니다.
    posts = Post.objects.filter(author=request.user).order_by('-created_at')
    context = {'posts': posts, 'is_my_posts': True}
    return render(request, 'community/community_main.html', context)


# ==============================================================================
# ✨ 7. 댓글 작성하기
# ==============================================================================
@login_required(login_url='base:login')
def comment_create(request, pk):
    # 댓글을 달 게시글을 먼저 찾습니다.
    post = get_object_or_404(Post, pk=pk)
    
    if request.method == 'POST':
        content_input = request.POST.get('content')
        # 내용이 비어있지 않을 때만 댓글을 생성합니다.
        if content_input:
            Comment.objects.create(
                post=post,
                author=request.user,
                content=content_input
            )
    # 댓글을 저장한 후, 다시 해당 게시글 상세 페이지로 돌아갑니다.
    return redirect('community:community_detail', pk=post.id)

# ==============================================================================
# ✨ 8. 댓글 삭제하기
# ==============================================================================
@login_required(login_url='base:login')
def comment_delete(request, comment_pk):
    # 지우려는 댓글을 찾습니다.
    comment = get_object_or_404(Comment, pk=comment_pk)
    # 삭제 후 원래 게시글로 돌아가기 위해 게시글 ID를 미리 기억해둡니다.
    post_id = comment.post.id
    
    # 댓글 작성자 본인만 삭제할 수 있도록 보안 처리합니다.
    if request.user == comment.author:
        if request.method == 'POST':
            comment.delete()
    else:
        return HttpResponseForbidden("댓글 삭제 권한이 없습니다.")
        
    return redirect('community:community_detail', pk=post_id)

# ==============================================================================
# ✨ 9. 첨부파일 보안 다운로드 (복호화) 창구 추가!
# ==============================================================================
@login_required(login_url='base:login')
def secure_post_download(request, post_id):
    # 1. 어떤 게시글의 파일인지 찾습니다.
    post = get_object_or_404(Post, id=post_id)
    
    if not post.file_upload:
        raise Http404("첨부파일이 존재하지 않습니다.")

    # 2. 핵심 로직: .open()을 호출하는 순간, 우리가 만든 암호화 스토리지의 _open()이 작동하며 '메모리상에서 복호화'가 일어납니다!
    file_obj = post.file_upload.open('rb')
    decrypted_data = file_obj.read()

    # 3. 브라우저가 파일 타입을 인식할 수 있게 해줍니다.
    content_type, _ = mimetypes.guess_type(post.file_upload.name)
    response = HttpResponse(decrypted_data, content_type=content_type or 'application/octet-stream')

    # 4. 다운로드될 원본 파일명을 예쁘게 뽑아냅니다. (한글 파일명 깨짐 방지 포함)
    original_filename = post.file_upload.name.split('/')[-1]
    encoded_filename = urllib.parse.quote(original_filename.encode('utf-8'))
    response['Content-Disposition'] = f'attachment; filename*=UTF-8\'\'{encoded_filename}'

    return response