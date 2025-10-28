terraform {
  required_version = ">= 1.5.0"

  required_providers {
    supabase = {
      source  = "supabase/supabase"
      version = "~> 1.0"
    }

    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }

    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }
}

provider "supabase" {
  access_token    = var.supabase_access_token
  organization_id = var.supabase_organization_id
}

provider "aws" {
  region = var.aws_region
}

variable "supabase_access_token" {
  description = "Supabase personal access token used to manage infrastructure."
  type        = string
  sensitive   = true
}

variable "supabase_organization_id" {
  description = "Identifier of the Supabase organization that owns the project."
  type        = string
}

variable "aws_region" {
  description = "AWS region that will host compute and networking resources."
  type        = string
  default     = "us-east-1"
}
