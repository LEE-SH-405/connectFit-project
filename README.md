실행 방법: 반드시 docker compose up --build (하이픈 없음) 사용.

본 보안 체계는 제로 트러스트(Zero Trust) 원칙을 기반으로 설계되었으며, 다음과 같은 다중 방어 체계를 갖추고 있습니다.

1. 제로 트러스트 IP 필터링 미들웨어
작동 원리: 모든 들어오는 요청의 IP 주소를 검사하여 settings.py의 ALLOWED_INTERNAL_IPS에 등록되지 않은 접근을 차단합니다.

차단 시나리오: Docker 브리지 네트워크나 허용되지 않은 외부 IP에서의 접근 시 403 Forbidden을 반환하고 즉시 CRITICAL 레벨의 로그를 생성합니다.

IP 추출: 프록시(NGINX 등) 환경을 고려하여 X-Forwarded-For 헤더에서 실제 클라이언트 IP를 식별하도록 설계되었습니다.

2. 실시간 보안 감사 로그 (Audit Logging)
기능: 시스템 내부에서 발생하는 모든 주요 보안 이벤트(로그인, 접근 거부, 정책 변경 등)를 실시간으로 기록합니다.

로그 레벨: 상황의 심각도에 따라 INFO, WARNING, CRITICAL로 분류하여 관리자가 위협 수준을 즉각 판단할 수 있게 합니다.

데이터 보존: 30GB의 넉넉한 인프라 공간을 확보하여 로그 누적으로 인한 시스템 중단(DoS)을 방지합니다.

3. 2인 승인 체계 (Maker-Checker Rule)
정의: 시스템의 민감한 변경 사항(방화벽 오픈, 권한 승격 등)은 반드시 두 명 이상의 관리자를 거쳐야 반영됩니다.

강제 로직: 요청자(Maker)와 승인자(Checker)가 동일인일 경우, 백엔드 로직에서 승인 처리를 물리적으로 차단하여 내부자에 의한 보안 사고를 방지합니다.

상태 관리: 모든 요청은 PENDING, APPROVED, REJECTED 상태로 엄격히 관리됩니다.

4. 인프라 및 접근 제어
커스텀 유저 모델: 기본 Django 유저 모델을 확장한 users.User를 사용하여 보안 필드 확장성을 확보했습니다.

API 문서 보안: Swagger(Spectacular)를 통해 API 명세를 제공하되, 인증된 관리자(IsAdminUser)만 접근 가능하도록 제한되어 있습니다.

자동화된 보안 환경: setup.sh를 통해 일관된 보안 설정(Docker V2, 환경 변수 격리 등)이 적용된 환경을 즉시 구축할 수 있습니다.

💡 테스트 방법 (Testing Security)
로그인 전 접근: /api/security/audit-logs/ 접속 시 403 Forbidden 발생 확인.

데이터 생성: docker compose exec web python manage.py seed_data 실행 후 관리자 페이지에서 생성된 보안 로그 확인.

셀프 승인 테스트: 관리자 계정으로 본인이 생성한 ApprovalRequest를 승인 시도 시 차단 로직 작동 확인.
