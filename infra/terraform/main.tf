locals {
  name_prefix = "domain-tracker"
}

variable "environment" {
  description = "Deployment environment identifier (e.g. dev, staging, prod)."
  type        = string
  default     = "dev"
}

variable "supabase_region" {
  description = "Supabase region used to provision the project."
  type        = string
  default     = "us-east-1"
}

variable "supabase_project_reference" {
  description = "Short, unique reference for the Supabase project."
  type        = string
  default     = "domain-tracker"
}

variable "api_image" {
  description = "Docker image (with tag) for the Node.js API."
  type        = string
}

variable "api_cpu" {
  description = "Fargate CPU units allocated to the Node.js task."
  type        = number
  default     = 512
}

variable "api_memory" {
  description = "Fargate memory (in MiB) allocated to the Node.js task."
  type        = number
  default     = 1024
}

variable "frontend_domain" {
  description = "Full domain name used to serve the static frontend."
  type        = string
}

variable "api_domain" {
  description = "Full domain name used for the API load balancer."
  type        = string
}

variable "route53_zone_id" {
  description = "Hosted zone ID that owns the public DNS records."
  type        = string
}

variable "acm_certificate_arn" {
  description = "ACM certificate ARN covering both the frontend and API domains."
  type        = string
}

variable "supabase_allowed_email_domains" {
  description = "List of email domains permitted to register in Supabase auth."
  type        = list(string)
  default     = []
}

variable "supabase_storage_buckets" {
  description = "Map of Supabase storage buckets to create and their public flags."
  type = map(object({
    public = bool
  }))
  default = {
    assets = {
      public = true
    }
    exports = {
      public = false
    }
  }
}

# --------------------------
# Supabase Control Plane
# --------------------------
resource "random_password" "supabase_db" {
  length  = 32
  special = true
}

resource "supabase_project" "app" {
  organization_id = var.supabase_organization_id
  name            = "${local.name_prefix}-${var.environment}"
  database_password = random_password.supabase_db.result
  region            = var.supabase_region
  reference_id      = var.supabase_project_reference
}

resource "supabase_auth_config" "app" {
  project_id = supabase_project.app.id

  email_signup              = true
  email_confirm             = true
  default_email_redirect_to = "https://${var.frontend_domain}/auth/callback"
  site_url                  = "https://${var.frontend_domain}"
  security_refresh_token_rotation_enabled = true
  email_domains                              = var.supabase_allowed_email_domains
}

resource "supabase_storage_bucket" "buckets" {
  for_each   = var.supabase_storage_buckets
  project_id = supabase_project.app.id
  name       = each.key
  public     = each.value.public
}

# --------------------------
# Networking for ECS
# --------------------------
resource "aws_vpc" "api" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_hostnames = true
  tags = {
    Name = "${local.name_prefix}-${var.environment}-vpc"
  }
}

resource "aws_internet_gateway" "api" {
  vpc_id = aws_vpc.api.id

  tags = {
    Name = "${local.name_prefix}-${var.environment}-igw"
  }
}

resource "aws_subnet" "public" {
  count                   = 2
  vpc_id                  = aws_vpc.api.id
  cidr_block              = cidrsubnet(aws_vpc.api.cidr_block, 4, count.index)
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = true

  tags = {
    Name = "${local.name_prefix}-${var.environment}-public-${count.index}"
  }
}

data "aws_availability_zones" "available" {}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.api.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.api.id
  }

  tags = {
    Name = "${local.name_prefix}-${var.environment}-public"
  }
}

resource "aws_route_table_association" "public" {
  count          = length(aws_subnet.public)
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_security_group" "api" {
  name   = "${local.name_prefix}-${var.environment}-api"
  vpc_id = aws_vpc.api.id

  ingress {
    description = "Allow HTTPS from the internet"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# --------------------------
# IAM + Secrets for ECS
# --------------------------
resource "aws_iam_role" "ecs_task_execution" {
  name = "${local.name_prefix}-${var.environment}-task-exec"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "ecs-tasks.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role" "ecs_task" {
  name = "${local.name_prefix}-${var.environment}-task"
  assume_role_policy = aws_iam_role.ecs_task_execution.assume_role_policy
}

resource "aws_iam_role_policy_attachment" "ecs_task_execution" {
  role       = aws_iam_role.ecs_task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy_attachment" "ecs_task_secrets" {
  role       = aws_iam_role.ecs_task.name
  policy_arn = "arn:aws:iam::aws:policy/SecretsManagerReadWrite"
}

resource "aws_secretsmanager_secret" "supabase_service_key" {
  name = "${local.name_prefix}-${var.environment}-supabase-service-key"
}

resource "aws_secretsmanager_secret_version" "supabase_service_key" {
  secret_id     = aws_secretsmanager_secret.supabase_service_key.id
  secret_string = supabase_project.app.service_role_key
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/ecs/${local.name_prefix}-${var.environment}"
  retention_in_days = 30
}

resource "aws_ecs_cluster" "api" {
  name = "${local.name_prefix}-${var.environment}"
}

resource "aws_lb" "api" {
  name               = "${local.name_prefix}-${var.environment}"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.api.id]
  subnets            = aws_subnet.public[*].id
}

resource "aws_lb_target_group" "api" {
  name     = "${local.name_prefix}-${var.environment}"
  port     = 3000
  protocol = "HTTP"
  vpc_id   = aws_vpc.api.id
  target_type = "ip"

  health_check {
    path                = "/healthz"
    healthy_threshold   = 3
    unhealthy_threshold = 3
    interval            = 30
    matcher             = "200-399"
  }
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.api.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.acm_certificate_arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api.arn
  }
}

resource "aws_ecs_task_definition" "api" {
  family                   = "${local.name_prefix}-${var.environment}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.api_cpu
  memory                   = var.api_memory
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  task_role_arn            = aws_iam_role.ecs_task.arn

  container_definitions = jsonencode([
    {
      name      = "api"
      image     = var.api_image
      essential = true
      portMappings = [
        {
          containerPort = 3000
          hostPort      = 3000
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.api.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = "api"
        }
      }
      environment = [
        {
          name  = "NODE_ENV"
          value = var.environment
        },
        {
          name  = "SUPABASE_URL"
          value = supabase_project.app.rest_url
        },
        {
          name  = "SUPABASE_ANON_KEY"
          value = supabase_project.app.anon_key
        }
      ]
      secrets = [
        {
          name      = "SUPABASE_SERVICE_KEY"
          valueFrom = aws_secretsmanager_secret.supabase_service_key.arn
        }
      ]
    }
  ])
}

resource "aws_ecs_service" "api" {
  name            = "${local.name_prefix}-${var.environment}"
  cluster         = aws_ecs_cluster.api.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    assign_public_ip = true
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.api.id]
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "api"
    container_port   = 3000
  }

  lifecycle {
    ignore_changes = [desired_count]
  }
}

# --------------------------
# DNS for API
# --------------------------
resource "aws_route53_record" "api" {
  zone_id = var.route53_zone_id
  name    = var.api_domain
  type    = "A"

  alias {
    name                   = aws_lb.api.dns_name
    zone_id                = aws_lb.api.zone_id
    evaluate_target_health = true
  }
}

# --------------------------
# Static Frontend Hosting
# --------------------------
resource "aws_s3_bucket" "frontend" {
  bucket = "${local.name_prefix}-${var.environment}-frontend"
  acl    = "private"

  tags = {
    Environment = var.environment
  }
}

resource "aws_s3_bucket_policy" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  policy = data.aws_iam_policy_document.frontend_cloudfront.json
}

data "aws_iam_policy_document" "frontend_cloudfront" {
  statement {
    actions = ["s3:GetObject"]

    resources = [
      "${aws_s3_bucket.frontend.arn}/*"
    ]

    principals {
      type        = "AWS"
      identifiers = [aws_cloudfront_origin_access_identity.frontend.iam_arn]
    }
  }
}

resource "aws_cloudfront_origin_access_identity" "frontend" {
  comment = "Access identity for ${local.name_prefix}-${var.environment} frontend"
}

resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  is_ipv6_enabled     = true
  default_root_object = "index.html"

  origin {
    domain_name = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id   = "frontend"

    s3_origin_config {
      origin_access_identity = aws_cloudfront_origin_access_identity.frontend.cloudfront_access_identity_path
    }
  }

  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD", "OPTIONS"]
    cached_methods   = ["GET", "HEAD"]
    target_origin_id = "frontend"

    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }

    viewer_protocol_policy = "redirect-to-https"
  }

  price_class = "PriceClass_100"

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    acm_certificate_arn            = var.acm_certificate_arn
    ssl_support_method             = "sni-only"
    minimum_protocol_version       = "TLSv1.2_2019"
  }

  aliases = [var.frontend_domain]
}

resource "aws_route53_record" "frontend" {
  zone_id = var.route53_zone_id
  name    = var.frontend_domain
  type    = "A"

  alias {
    name                   = aws_cloudfront_distribution.frontend.domain_name
    zone_id                = aws_cloudfront_distribution.frontend.hosted_zone_id
    evaluate_target_health = false
  }
}
