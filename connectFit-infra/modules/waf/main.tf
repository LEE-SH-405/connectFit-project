resource "aws_wafv2_web_acl" "this" {
  name  = "connectfit-web-acl"
  scope = "REGIONAL"

  default_action {
    allow {}
  }

  # ✨ [추가] 1순위: 쪽지 보내기(파일 업로드) 경로 예외 처리 규칙
  rule {
    name     = "AllowMessageSendUploads"
    priority = 0 # 기존 규칙(1)보다 무조건 먼저 검사하도록 0으로 설정

    action {
      allow {} # 이 URL로 들어오면 뒤에 있는 깐깐한 검사를 무시하고 통과시킴
    }

    statement {
      byte_match_statement {
        search_string = "/message/send/" # 쪽지를 보내는 프론트엔드/API URL
        field_to_match {
          uri_path {}
        }
        text_transformation {
          priority = 0
          type     = "NONE"
        }
        positional_constraint = "CONTAINS" # URL에 해당 문자가 포함되어 있으면 허용
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "AllowMessageSendUploads"
      sampled_requests_enabled   = true
    }
  }

  # 🛡️ 2순위: 기존 AWS 관리형 보안 규칙 (쪽지 보내기가 아닌 다른 모든 요청은 여기서 검사받음)
  rule {
    name     = "AWSManagedRulesCommonRuleSet"
    priority = 1

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesCommonRuleSet"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "common-rules"
      sampled_requests_enabled   = true
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "connectfit-waf"
    sampled_requests_enabled   = true
  }
}

resource "aws_wafv2_web_acl_association" "alb" {
  resource_arn = var.alb_arn
  web_acl_arn  = aws_wafv2_web_acl.this.arn
}
