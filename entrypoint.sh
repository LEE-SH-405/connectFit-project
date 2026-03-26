#!/bin/bash

# 에러 발생 시 즉시 중단
set -e

echo "=================================================="
echo "🚀 connectFit Production Environment Starting..."
echo "=================================================="

# 1. 데이터베이스 연결 대기 (setup.sh의 pg_isready 로직 반영)
# RDS 엔드포인트를 사용하므로 $DB_HOST와 $DB_PORT(기본 5432)가 필요합니다.
echo "⏳ PostgreSQL($DB_HOST) 응답 대기 중..."
until nc -z -v -w30 $DB_HOST ${DB_PORT:-5432}; do
  echo "⚠️  DB가 아직 준비되지 않았습니다. 1초 후 재시도합니다..."
  sleep 1
done
echo "✅ PostgreSQL 연결 확인 완료!"

# 2. 정적 파일 수집 (ECS 배포 시 필수)
# setup.sh에는 없지만, Nginx와 연동되는 배포 환경에선 필수입니다.
echo "📦 정적 파일 수집(collectstatic) 진행 중..."
python manage.py collectstatic --noinput

# 3. 데이터베이스 마이그레이션 (setup.sh 로직)
echo "📦 데이터베이스 스키마 마이그레이션 진행 중..."
python manage.py migrate --noinput

# 4. 슈퍼유저 자동 생성 (기존 로직 유지)
if [ "$DJANGO_SUPERUSER_USERNAME" ]; then
    echo "👤 슈퍼유저 상태 확인 및 생성 중..."
    python manage.py shell << END
from django.contrib.auth import get_user_model
import os
User = get_user_model()
username = os.getenv('DJANGO_SUPERUSER_USERNAME')
email = os.getenv('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
password = os.getenv('DJANGO_SUPERUSER_PASSWORD')

if not User.objects.filter(username=username).exists():
    print(f"Creating superuser: {username}")
    User.objects.create_superuser(username, email, password)
else:
    print(f"Superuser {username} already exists.")
END
fi

# 5. 테스트 데이터(Seed Data) 생성 (setup.sh 로직 반영)
# ECS에서는 환경 변수 RUN_SEED_DATA가 'true'일 때만 실행되도록 자동화합니다.
if [ "$RUN_SEED_DATA" = "true" ]; then
    echo "📊 테스트용 보안 로그 및 시드 데이터 생성 중..."
    python manage.py seed_data
fi

echo "=================================================="
echo "✅ 인프라 설정 완료! 서버를 실행합니다."
echo "🏥 Health Check Path: /health/"
echo "=================================================="

# 6. 서버 실행 (Django running command)
exec "$@"
