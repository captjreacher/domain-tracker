-- Schema definition for migrating DotcomSeekr local configuration into Supabase.
-- This file is consumed by Terraform and the Supabase migration CLI.

begin;

create extension if not exists "pgcrypto";

-- Core configuration reference tables ---------------------------------------------------------

create table if not exists public.registrars (
    id uuid primary key default gen_random_uuid(),
    external_id text not null unique,
    name text not null,
    search_url_template text,
    purchase_url_template text,
    metadata jsonb default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.tld_presets (
    id uuid primary key default gen_random_uuid(),
    external_id text not null unique,
    label text not null,
    tlds text[] not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.num_domain_presets (
    id uuid primary key default gen_random_uuid(),
    external_id text not null unique,
    label text not null,
    value integer not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.faqs (
    id uuid primary key default gen_random_uuid(),
    external_id text not null unique,
    question text not null,
    answer text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.user_profiles (
    id uuid primary key default gen_random_uuid(),
    external_id text not null unique,
    auth_user_id uuid references auth.users (id) on delete set null,
    role text not null default 'user',
    license_key text,
    default_tld_preset_id uuid references public.tld_presets (id) on delete set null,
    default_num_domain_preset_id uuid references public.num_domain_presets (id) on delete set null,
    demo_account boolean not null default false,
    metadata jsonb default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.registrar_credentials (
    id uuid primary key default gen_random_uuid(),
    user_profile_id uuid not null references public.user_profiles (id) on delete cascade,
    registrar_id uuid not null references public.registrars (id) on delete cascade,
    credentials jsonb not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_profile_id, registrar_id)
);

create table if not exists public.legacy_backfill_jobs (
    id uuid primary key default gen_random_uuid(),
    user_profile_id uuid not null references public.user_profiles (id) on delete cascade,
    payload jsonb not null,
    status text not null default 'pending',
    attempts integer not null default 0,
    last_error text,
    worker_id uuid,
    available_at timestamptz not null default now(),
    processed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint chk_legacy_backfill_status check (status in ('pending', 'processing', 'succeeded', 'failed', 'cancelled'))
);

-- Indexes for faster querying -----------------------------------------------------------------

create index if not exists idx_registrars_external_id on public.registrars (external_id);
create index if not exists idx_tld_presets_external_id on public.tld_presets (external_id);
create index if not exists idx_num_domain_presets_external_id on public.num_domain_presets (external_id);
create index if not exists idx_faqs_external_id on public.faqs (external_id);
create index if not exists idx_registrar_credentials_profile on public.registrar_credentials (user_profile_id);
create index if not exists idx_legacy_backfill_jobs_status on public.legacy_backfill_jobs (status, available_at);

-- Row Level Security --------------------------------------------------------------------------

alter table public.registrars enable row level security;
alter table public.tld_presets enable row level security;
alter table public.num_domain_presets enable row level security;
alter table public.faqs enable row level security;
alter table public.user_profiles enable row level security;
alter table public.registrar_credentials enable row level security;
alter table public.legacy_backfill_jobs enable row level security;

-- Policies will be added by environment-specific Terraform overlays.

commit;
