resource "aws_efs_file_system" "efs" {
  creation_token = "connectfit-efs"
  # ✨ 팁: 데이터 암호화를 위해 가급적 추가해 주는 것이 좋습니다.
  encrypted      = true 
}

resource "aws_efs_mount_target" "efs_mt" {
  count           = length(var.private_subnet_ids) 
  file_system_id  = aws_efs_file_system.efs.id
  subnet_id       = var.private_subnet_ids[count.index]
  # 여기를 변수로 변경!
  security_groups = [var.efs_sg_id] 
}
