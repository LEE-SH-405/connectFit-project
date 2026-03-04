# 1. 베이스 이미지 설정 (파이썬 3.12가 설치된 가벼운 리눅스 사용)
FROM python:3.12-slim

# 2. 파이썬 환경 변수 설정
# - PYTHONDONTWRITEBYTECODE: 파이썬이 불필요한 캐시 파일(.pyc)을 만들지 않도록 방지
# - PYTHONUNBUFFERED: 터미널에 에러나 로그가 지연 없이 바로 출력되도록 설정
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. 작업 디렉토리 설정 (컨테이너 안에서 우리가 작업할 기본 폴더)
WORKDIR /app

# 4. 데이터베이스 연결을 위한 시스템 라이브러리 설치 (팀원 세팅 반영)
# ⚠️ 주의: 팀원 분이 PostgreSQL 연결용(libpq-dev)으로 세팅하셨습니다.
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 5. 요구사항 파일 복사 및 패키지 설치
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# 6. 소스 코드 복사 (내 컴퓨터의 프로젝트 전체를 컨테이너 안으로 복사)
COPY . /app/

# 7. 포트 노출 (이 컨테이너는 8000번 포트를 사용할 것이라고 문서화 용도로 선언)
EXPOSE 8000

# 8. 실행 명령어 (팀원 세팅 반영: 배포용 WAS 적용)
# 단순 테스트용인 runserver 대신, 실제 서비스 운영을 위해 훨씬 안정적인 gunicorn으로 실행합니다.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "config.wsgi:application"]