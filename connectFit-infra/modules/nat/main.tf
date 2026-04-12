# 1. 사용할 Ubuntu AMI 정보 정의 (에러 해결을 위해 반드시 필요!)
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical 공식 계정

  filter {
    name   = "name"
    # Ubuntu 22.04 LTS (Jammy) 기준 예시입니다.
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# 2. NAT 인스턴스 리소스
resource "aws_instance" "nat_instance" {
  ami           = data.aws_ami.ubuntu.id
  instance_type = "t3.micro"

  subnet_id                   = var.public_subnet_id
  vpc_security_group_ids      = [var.nat_sg_id]
  associate_public_ip_address = true
  key_name                    = var.key_name

  # [핵심] 출발지/목적지 확인 기능 해제
  source_dest_check = false

  # NAT 활성화 스크립트
  user_data = <<-EOF
              #!/bin/bash
              # 1. IP 포워딩 활성화
              echo "1" > /proc/sys/net/ipv4/ip_forward
              sed -i 's/#net.ipv4.ip_forward=1/net.ipv4.ip_forward=1/g' /etc/sysctl.conf

              # 2. 패키지 설치 (대화창 방지)
              export DEBIAN_FRONTEND=noninteractive
              apt-get update -y
              apt-get install -y iptables-persistent

              # 3. iptables 규칙 설정 (인터페이스 이름을 동적으로 잡는 것이 안전합니다)
              PRIMARY_IF=$(ip route | grep default | awk '{print $5}')
              iptables -t nat -A POSTROUTING -o $PRIMARY_IF -j MASQUERADE
              
              # 4. 설정 저장
              netfilter-persistent save
              EOF
              

  tags = { Name = "connectfit-nat" }
}

# 3. 라우팅 설정
resource "aws_route" "private_nat_route" {
  route_table_id         = var.private_route_table_id
  destination_cidr_block = "0.0.0.0/0"
  network_interface_id   = aws_instance.nat_instance.primary_network_interface_id
}
