terraform {
  required_version = ">= 1.0.0"
}

provider "aws" {
  region = "us-east-1"
}

resource "aws_instance" "web" {
  ami           = "ami-1234567890abcdef0"
  instance_type = "t3.micro"

  root_block_device {
    volume_size = 20
    volume_type = "gp3"
  }

  tags = {
    Name = "web-1"
  }
}

resource "aws_ebs_volume" "data" {
  availability_zone = "us-east-1a"
  size = 100
  type = "gp3"
}

resource "aws_s3_bucket" "assets" {
  bucket = "example-assets-bucket"
  force_destroy = true
}

resource "aws_lb" "app" {
  name               = "app-alb"
  internal           = false
  load_balancer_type = "application"
}

resource "aws_db_instance" "db" {
  allocated_storage    = 20
  engine               = "mysql"
  instance_class       = "db.t3.micro"
  name                 = "appdb"
  username             = "admin"
  password             = "changeme123"
  skip_final_snapshot  = true
}

resource "aws_lambda_function" "fn" {
  function_name = "hello"
  role          = "arn:aws:iam::123456789012:role/lambda-role"
  handler       = "index.handler"
  runtime       = "python3.11"
  memory_size   = 512
  filename      = "lambda.zip"
}
