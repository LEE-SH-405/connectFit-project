resource "aws_s3_bucket" "connectfit_bucket" {
  bucket = "connectfit-storage" # 버킷 이름은 전 세계 유일해야 함

  tags = {
    Name        = "connectfit-storage"
  }
}

# 퍼블릭 액세스 차단 설정 (보안 권장)
resource "aws_s3_bucket_public_access_block" "connectfit_bucket_pab" {
  bucket = aws_s3_bucket.connectfit_bucket.id

  block_public_acls       = false
  block_public_policy     = false
  ignore_public_acls      = false
  restrict_public_buckets = false
}

# 2. 정적 파일 읽기 전용 버킷 정책 추가
resource "aws_s3_bucket_policy" "allow_public_read_static" {
  bucket = aws_s3_bucket.connectfit_bucket.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "PublicReadGetObject"
        Effect    = "Allow"
        Principal = "*"
        Action    = "s3:GetObject"
        Resource  = "${aws_s3_bucket.connectfit_bucket.arn}/static/*"
      }
    ]
  })

  # 차단 설정이 먼저 완료된 후 정책이 적용되도록 설정
  depends_on = [aws_s3_bucket_public_access_block.connectfit_bucket_pab]
}

# 3. CORS(교차 출처 리소스 공유) 설정
# 브라우저가 다른 도메인(S3)에서 폰트나 스크립트를 정상적으로 불러올 수 있게 허용
resource "aws_s3_bucket_cors_configuration" "connectfit_cors" {
  bucket = aws_s3_bucket.connectfit_bucket.id

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "HEAD"]
    allowed_origins = ["*"] # 실제 운영 도메인이 확정되면 ["https://www.connectfit.com"] 등으로 제한하는 것이 좋습니다.
    expose_headers  = ["ETag"]
    max_age_seconds = 3000
  }
}
