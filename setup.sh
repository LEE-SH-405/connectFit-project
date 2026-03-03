#!/bin/bash

# 1. 환경 변수 체크 및 생성
if [ ! -f .env ]; then
    echo "⚠️  .env 파일이 없습니다. .env.example에서 복사하여 생성합니다."
    cp .env.example .env
    echo "📢 .env 파일의 비밀번호 등을 확인해 주세요."
fi

# 2. 도커 컨테이너 빌드 및 실행 (V2 표준 커맨드 사용)
echo "🚀 도커 컨테이너 빌드 및 실행을 시작합니다..."
docker compose up -d --build

# 3. 데이터베이스 준비 대기
echo "⏳ 데이터베이스가 준비될 때까지 대기합니다..."
until [ "$(docker inspect -f {{.State.Health.Status}} messenger_db)" == "healthy" ]; do
    printf "."
    sleep 2
done
echo -e "\n✅ 데이터베이스 연결 성공!"

# 4. 데이터베이스 마이그레이션
echo "📦 데이터베이스 마이그레이션을 진행합니다..."
docker compose exec web python manage.py migrate

# 5. 관리자 계정 생성 안내
echo "👤 관리자(Superuser) 계정을 생성하시겠습니까? (y/n)"
read -r answer
if [ "$answer" != "${answer#[Yy]}" ]; then
    docker compose exec web python manage.py createsuperuser
fi

# 6. 완료 메시지 및 접속 정보
echo "--------------------------------------------------"
echo "🎉 ConnectFit 설정이 완료되었습니다!"
echo "🌐 Health Check: http://localhost:8000/health/"
echo "📖 API Swagger: http://localhost:8000/api/docs/"
echo "--------------------------------------------------"
