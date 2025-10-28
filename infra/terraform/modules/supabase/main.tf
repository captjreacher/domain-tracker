terraform {
  required_version = ">= 1.4.0"

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }
}

variable "project_ref" {
  type        = string
  description = "Supabase project reference (e.g., abcd1234)."
}

variable "database_password" {
  type        = string
  description = "Service role password used for applying SQL migrations."
  sensitive   = true
}

locals {
  schema_sql    = trimspace(file("${path.module}/schema.sql"))
  functions_sql = trimspace(file("${path.module}/functions.sql"))
}

# Placeholder null resources make it easy for the root module to trigger `supabase migration` runs
# while keeping the SQL artifacts co-located with infrastructure code.
resource "null_resource" "apply_schema" {
  triggers = {
    sql = local.schema_sql
  }
}

resource "null_resource" "apply_functions" {
  triggers = {
    sql = local.functions_sql
  }
}

output "schema_sql" {
  value       = local.schema_sql
  description = "DDL statements for the DotcomSeekr Supabase schema."
}

output "functions_sql" {
  value       = local.functions_sql
  description = "Trigger and RPC definitions for the DotcomSeekr Supabase schema."
}
