# 1. 베이스 이미지 설정 (파이썬 3.12가 설치된 가벼운 리눅스 사용)
FROM python:3.12-slim

# 2. 파이썬 로그 설정 (터미널에 에러나 접속 로그가 지연 없이 바로 출력되도록 설정)
ENV PYTHONUNBUFFERED=1

# 3. 작업 디렉토리 설정 (컨테이너 안에서 우리가 작업할 기본 폴더를 생성하고 이동)
WORKDIR /app

# 4. 요구사항 파일 복사 (내 컴퓨터의 requirements.txt를 컨테이너 안의 /app으로 복사)
COPY requirements.txt /app/

# 5. 패키지 설치 (복사한 requirements.txt를 읽어들여 패키지들을 쫙 설치)
RUN pip install --no-cache-dir -r requirements.txt

# 6. 소스 코드 복사 (내 컴퓨터의 프로젝트 전체를 컨테이너 안으로 복사)
COPY . /app/

# 7. 포트 노출 (이 컨테이너는 8000번 포트를 사용할 것이라고 문서화 용도로 선언)
EXPOSE 8000

# 8. 실행 명령어 (컨테이너가 켜질 때 최종적으로 실행할 장고 서버 켜기 명령어)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]