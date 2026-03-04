from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from .models import Post, Category

# 1. 게시판 메인 화면 (전체 글 보기)
def community_main(request):
    # DB에서 모든 글을 최신순으로 가져옵니다.
    posts = Post.objects.all().order_by('-created_at')
    context = {'posts': posts}
    return render(request, 'community/community_main.html', context)

# 2. 글쓰기 기능
@login_required(login_url='login')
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
@login_required(login_url='login')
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
@login_required(login_url='login')
def community_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    
    if request.user != post.author:
        return HttpResponseForbidden("삭제 권한이 없습니다.")
        
    if request.method == 'POST':
        post.delete()
        return redirect('community:community_main')
    
    return redirect('community:community_detail', pk=post.id)

# 6. 내가 쓴 글만 필터링해서 보기
@login_required(login_url='login')
def community_my_posts(request):
    # 로그인한 사용자(request.user)의 글만 가져옵니다.
    posts = Post.objects.filter(author=request.user).order_by('-created_at')
    context = {'posts': posts, 'is_my_posts': True}
    return render(request, 'community/community_main.html', context)