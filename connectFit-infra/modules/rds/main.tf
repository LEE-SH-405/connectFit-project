# 1. DB 서브넷 그룹 생성 (프라이빗 서브넷 연결)
resource "aws_db_subnet_group" "connectfit_rds_sg_group" {
  name       = "connectfit-rds-subnet-group"
  subnet_ids = var.private_subnet_ids # VPC 모듈에서 받아온 프라이빗 서브넷 ID 리스트

  tags = {
    Name = "connectfit-rds-subnet-group"
  }
}

# 2. RDS 인스턴스 설정
resource "aws_db_instance" "connectfitdb" {
  identifier           = "connectfitdb"
  allocated_storage    = 20
  engine               = "postgres"           
  engine_version       = "16"
  instance_class       = "db.t3.micro"
  db_name              = "connectfitdb"
  username             = "cf_deployer"
  password             = var.db_password # 변수로 처리 권장
  db_subnet_group_name   = aws_db_subnet_group.connectfit_rds_sg_group.name
  vpc_security_group_ids = [var.rds_sg_id]
  skip_final_snapshot  = true
  multi_az             = true # 가용성 확보
  port                 = 5432
  tags = {
    Name = "connectfit-rds"
  }
}

# Secrets Manager에 비밀번호 저장 리소스
resource "aws_secretsmanager_secret" "db_pass" {
  # 1. timestamp() 제거: 매번 바뀌지 않도록 이름을 딱 고정합니다.
  # (기존에 지워진 찌꺼기 이름들과 충돌하지 않도록 뒤에 -v1을 붙여주는 것이 안전합니다)
  name = "connectfit/rds/password-v1" 

  # 2. ✨ 핵심 옵션 추가: 앞으로 이 시크릿을 지울 때는 30일 대기 없이 '즉시 삭제' 됩니다.
  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "db_pass_val" {
  secret_id     = aws_secretsmanager_secret.db_pass.id
  secret_string = var.db_password # root/variables.tf의 "connectfit1234"가 저장됨
}
