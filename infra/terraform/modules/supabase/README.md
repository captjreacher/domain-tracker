# Supabase Schema Module

This module packages the SQL artifacts required to run DotcomSeekr in Supabase. The SQL files are surfaced via Terraform outputs so that higher-level stacks can feed them into the Supabase CLI or a database migration runner.

## Contents

| File | Purpose |
| --- | --- |
| `schema.sql` | Defines core tables (`registrars`, `tld_presets`, `num_domain_presets`, `faqs`, `user_profiles`, `registrar_credentials`, `legacy_backfill_jobs`) and enables row-level security. |
| `functions.sql` | Adds triggers for `updated_at`, an RPC (`import_legacy_configuration`) used by migration tooling, and helper functions for queue-based backfill workers. |
| `main.tf` | Exposes SQL artifacts as Terraform outputs and provides change detection hooks for automated deployment pipelines. |

## Usage

```hcl
module "supabase" {
  source            = "./infra/terraform/modules/supabase"
  project_ref       = var.supabase_project_ref
  database_password = var.supabase_db_password
}

# Example of wiring the SQL into a Supabase migration command
resource "null_resource" "run_supabase_migrations" {
  triggers = {
    schema_hash    = sha256(module.supabase.schema_sql)
    functions_hash = sha256(module.supabase.functions_sql)
  }

  provisioner "local-exec" {
    when    = create
    command = <<EOT
supabase db push --project-ref ${var.supabase_project_ref} \
  --password ${var.supabase_db_password} \
  --file <(cat <<'SQL'
${module.supabase.schema_sql};
${module.supabase.functions_sql};
SQL
)
EOT
  }
}
```

The SQL is idempotent and can be applied multiple times without changing data thanks to `create table if not exists` and `on conflict` clauses.
