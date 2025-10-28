# Local-to-Cloud Migration Runbook

This runbook documents how to migrate a legacy DotcomSeekr desktop installation from the local `config.json` file into the new Supabase-backed architecture and keep clients in sync during the rollout.

## Prerequisites

1. **Infrastructure prepared**
   * Apply the Supabase Terraform module in `infra/terraform/modules/supabase/` to create the required tables, triggers, and RPC functions.
   * Ensure Supabase row-level security policies exist for the relevant tables (`registrars`, `tld_presets`, `num_domain_presets`, `faqs`, `user_profiles`, `registrar_credentials`, `legacy_backfill_jobs`).
2. **Access credentials**
   * Supabase project URL (e.g., `https://<project>.supabase.co`).
   * Supabase service role key.
   * SSH or console access to the workstation that hosts the legacy `config.json`.
3. **Dependencies installed**
   * Python ≥ 3.9 with `requests` available (already listed in `requirements.txt`).
   * Node.js ≥ 18 for the synchronization worker (uses built-in `fetch`).
   * Optional: `node-fetch` package if running on an older Node.js version.

## Phase 1 – Snapshot Local Configuration

1. On the legacy workstation, ensure the application is closed to avoid concurrent edits to `config.json`.
2. Copy the entire project directory (or at least `config.json` and `secrets.json` if present) to a controlled staging environment where the migration scripts can run.
3. Review `docs/local-storage-schema.md` to understand which values are in scope for the migration.

## Phase 2 – Provision Supabase Schema

1. From the repository root, apply the Terraform module or run the SQL statements manually:
   ```bash
   supabase db push --file infra/terraform/modules/supabase/schema.sql
   supabase db push --file infra/terraform/modules/supabase/functions.sql
   ```
2. Verify that the tables now exist:
   ```sql
   select table_name from information_schema.tables
   where table_schema = 'public'
     and table_name in ('registrars', 'tld_presets', 'num_domain_presets', 'faqs', 'user_profiles', 'registrar_credentials', 'legacy_backfill_jobs');
   ```
3. Create or update row-level security policies appropriate for your deployment (not included in the module because they are environment-specific).

## Phase 3 – Execute Data Migration

1. From the staging environment that hosts the copied `config.json`, run the migration script:
   ```bash
   python scripts/migrations/local_to_supabase.py \
     --config /path/to/config.json \
     --supabase-url https://<project>.supabase.co \
     --supabase-service-key <service-role-key>
   ```
   * Use `--dry-run` to inspect the JSON payload without writing to Supabase.
2. Confirm that the data landed in Supabase:
   * Query the `registrars`, `tld_presets`, `num_domain_presets`, and `faqs` tables.
   * Inspect `user_profiles` to ensure a `legacy-desktop-profile` row exists and the `registrar_credentials` table contains Namecheap credentials if present.
3. If any issues occur, fix the local `config.json` and rerun the script—`ON CONFLICT` handling makes the import idempotent.

## Phase 4 – Backfill Legacy Clients

1. Deploy the Node.js synchronisation worker on infrastructure that can reach both Supabase and the legacy desktop clients. Example command:
   ```bash
   SUPABASE_URL=https://<project>.supabase.co \
   SUPABASE_SERVICE_ROLE_KEY=<service-role-key> \
   node services/node-backend/scripts/legacy-sync-queue.js --mode file --outbox-dir /var/spool/dotcomseekr
   ```
2. Each job written to `/var/spool/dotcomseekr` contains the JSON payload required to update a legacy client. The desktop application (or an auxiliary agent) should poll this directory, apply updates, and report success back through your operational tooling.
3. Monitor Supabase for new rows in `legacy_backfill_jobs` (they are created when `import_legacy_configuration` runs or when additional clients enqueue work). Jobs transition through the following states: `pending → processing → succeeded/failed`.
4. When all clients acknowledge receipt, consider disabling the worker or reducing the poll interval.

## Verification

* **Schema validation:** `select count(*) from public.registrars;` should match the number of registrars defined locally.
* **Profile linkage:** `select * from public.user_profiles where external_id = 'legacy-desktop-profile';` should show the correct defaults.
* **Backfill queue:** `select status, count(*) from public.legacy_backfill_jobs group by status;` should report zero `pending` jobs after the worker drains the queue.

## Fallback and Rollback

1. If the Supabase migration fails, re-run the Python script with `--dry-run` to confirm the payload, adjust the Supabase schema, and retry.
2. Should production clients experience issues, pause the Node.js worker (CTRL+C) and revert them to the original `config.json` backup.
3. To roll back Supabase changes, delete rows inserted by the migration:
   ```sql
   delete from public.registrar_credentials where user_profile_id in (select id from public.user_profiles where external_id = 'legacy-desktop-profile');
   delete from public.user_profiles where external_id = 'legacy-desktop-profile';
   delete from public.legacy_backfill_jobs where true;
   delete from public.faqs where external_id like 'faq-%';
   delete from public.num_domain_presets where external_id like 'num-preset-%';
   delete from public.tld_presets where external_id like 'tld-preset-%';
   delete from public.registrars where external_id like 'registrar-%';
   ```
4. Restore the local `config.json` from backup and restart the legacy application.

## Operational Notes

* Run the migration in a maintenance window; the desktop application should not write to `config.json` while the migration is in progress.
* Store Supabase service keys securely—both the Python migration and Node.js worker require service-role access.
* After all clients run against Supabase, plan a follow-up project to retire local configuration writes and switch the GUI to call Supabase directly.
