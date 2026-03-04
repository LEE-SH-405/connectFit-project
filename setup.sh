#!/bin/bash

# ConnectFit 인프라 자동 설정 스크립트
# 작성자: Cloud Architect (User)

echo "=================================================="
echo "🛡️  ConnectFit Security Core Setup 시작"
echo "=================================================="

# 1. 환경 변수 체크
if [ ! -f .env ]; then
    echo "⚠️  .env 파일이 없습니다. .env.example에서 복사합니다."
    cp .env.example .env
fi

# 2. 도커 컨테이너 빌드 및 실행 (Compose V2 표준 사용)
echo "🚀 컨테이너 빌드 및 백그라운드 실행..."
docker compose up -d --build

# 3. 데이터베이스 상태 확인 (PostgreSQL 가동 대기)
echo "⏳ 데이터베이스 응답 대기 중..."
until docker compose exec db pg_isready -U dev_user -d messenger_dev > /dev/null 2>&1; do
    printf "."
    sleep 2
done
echo -e "\n✅ DB 연결 준비 완료!"

# 4. 데이터베이스 마이그레이션
echo "📦 스키마 마이그레이션 진행 중..."
docker compose exec web python manage.py migrate

# 5. 관리자 계정 생성 (대화형)
echo "👤 관리자(Superuser) 계정을 생성하시겠습니까? (y/n)"
read -r admin_answer
if [ "$admin_answer" != "${admin_answer#[Yy]}" ]; then
    docker compose exec web python manage.py createsuperuser
fi

# 6. 테스트 데이터(Seed Data) 생성
echo "📊 테스트용 보안 로그 및 데이터를 생성하시겠습니까? (y/n)"
read -r seed_answer
if [ "$seed_answer" != "${seed_answer#[Yy]}" ]; then
    docker compose exec web python manage.py seed_data
fi

# 7. 최종 접속 정보 안내
echo "=================================================="
echo "✅ 모든 설정이 완료되었습니다!"
echo "🌐 서버 주소: http://localhost:8000"
echo "🏥 Health Check: /health/"
echo "📖 API Swagger: /api/docs/"
echo "⚙️  Admin Page: /admin/"
echo "⚠️  주의: 인프라 여유 공간 30GB 이상을 권장합니다."
echo "=================================================="