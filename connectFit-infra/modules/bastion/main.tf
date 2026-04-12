# 1. 개인키 및 키 페어 생성 (기존 유지)
resource "tls_private_key" "pk" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

resource "aws_key_pair" "connectfit_key" {
  key_name   = "connectfit-key"
  public_key = tls_private_key.pk.public_key_openssh
}

resource "local_file" "ssh_key" {
  filename        = "${path.module}/connectfit-key.pem"
  content         = tls_private_key.pk.private_key_pem
  file_permission = "0400"
}

# 2. Ubuntu 22.04 AMI (기존 유지)
data "aws_ami" "ubuntu_22_04" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }
}

# 3. Bastion Host 리소스 수정
resource "aws_instance" "bastion" {
  ami           = data.aws_ami.ubuntu_22_04.id
  instance_type = "t3.micro"

  subnet_id                   = var.public_subnet_id
  vpc_security_group_ids      = [var.bastion_sg_id]
  associate_public_ip_address = true
  key_name                    = aws_key_pair.connectfit_key.key_name
  
  # IAM 프로파일 연결
  iam_instance_profile = var.bastion_instance_profile_name

  # [수정] ECS/Docker 중심의 User Data
  user_data = <<-EOF
              #!/bin/bash
              apt-get update -y
              apt-get install -y mysql-client unzip docker.io
              
              # Docker 활성화 및 권한 설정
              systemctl start docker
              systemctl enable docker
              usermod -aG docker ubuntu

              # AWS CLI v2 설치 (ECS 관리 필수)
              curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
              unzip awscliv2.zip
              ./aws/install

              # Session Manager Plugin 설치 (ECS Exec 사용용)
              curl "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o "session-manager-plugin.deb"
              dpkg -i session-manager-plugin.deb
              EOF

  tags = { Name = "connectfit-bastion" }
}
