-- Helper functions and triggers supporting the DotcomSeekr Supabase schema.

begin;

create or replace function public.touch_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

-- Attach the touch_updated_at trigger to mutable tables.
create trigger trg_registrars_touch_updated_at
before update on public.registrars
for each row execute function public.touch_updated_at();

create trigger trg_tld_presets_touch_updated_at
before update on public.tld_presets
for each row execute function public.touch_updated_at();

create trigger trg_num_domain_presets_touch_updated_at
before update on public.num_domain_presets
for each row execute function public.touch_updated_at();

create trigger trg_faqs_touch_updated_at
before update on public.faqs
for each row execute function public.touch_updated_at();

create trigger trg_user_profiles_touch_updated_at
before update on public.user_profiles
for each row execute function public.touch_updated_at();

create trigger trg_registrar_credentials_touch_updated_at
before update on public.registrar_credentials
for each row execute function public.touch_updated_at();

create trigger trg_legacy_backfill_jobs_touch_updated_at
before update on public.legacy_backfill_jobs
for each row execute function public.touch_updated_at();

-- RPC entry point for ingesting a full legacy configuration payload.
create or replace function public.import_legacy_configuration(payload jsonb)
returns void
language plpgsql
as $$
declare
    registrar_record jsonb;
    tld_record jsonb;
    num_record jsonb;
    faq_record jsonb;
    profile jsonb;
    profile_id uuid;
    preset_id uuid;
    num_preset_id uuid;
    registrar_id uuid;
    credential_record jsonb;
begin
    if payload is null then
        raise exception 'import_legacy_configuration requires a payload';
    end if;

    -- Upsert registrars
    for registrar_record in
        select jsonb_array_elements(coalesce(payload -> 'registrars', '[]'::jsonb))
    loop
        insert into public.registrars (external_id, name, search_url_template, purchase_url_template, metadata)
        values (
            registrar_record ->> 'external_id',
            registrar_record ->> 'name',
            registrar_record ->> 'search_url_template',
            registrar_record ->> 'purchase_url_template',
            coalesce(registrar_record -> 'metadata', '{}'::jsonb)
        )
        on conflict (external_id) do update
        set name = excluded.name,
            search_url_template = excluded.search_url_template,
            purchase_url_template = excluded.purchase_url_template,
            metadata = excluded.metadata;
    end loop;

    -- Upsert TLD presets
    for tld_record in
        select jsonb_array_elements(coalesce(payload -> 'tld_presets', '[]'::jsonb))
    loop
        insert into public.tld_presets (external_id, label, tlds)
        values (
            tld_record ->> 'external_id',
            tld_record ->> 'label',
            array_remove(regexp_split_to_array(coalesce(tld_record ->> 'tlds_csv', ''), '\s*,\s*'), '')
        )
        on conflict (external_id) do update
        set label = excluded.label,
            tlds = excluded.tlds;
    end loop;

    -- Upsert numeric presets
    for num_record in
        select jsonb_array_elements(coalesce(payload -> 'num_domain_presets', '[]'::jsonb))
    loop
        insert into public.num_domain_presets (external_id, label, value)
        values (
            num_record ->> 'external_id',
            num_record ->> 'label',
            (num_record ->> 'value')::integer
        )
        on conflict (external_id) do update
        set label = excluded.label,
            value = excluded.value;
    end loop;

    -- Upsert FAQs
    for faq_record in
        select jsonb_array_elements(coalesce(payload -> 'faqs', '[]'::jsonb))
    loop
        insert into public.faqs (external_id, question, answer)
        values (
            faq_record ->> 'external_id',
            faq_record ->> 'question',
            faq_record ->> 'answer'
        )
        on conflict (external_id) do update
        set question = excluded.question,
            answer = excluded.answer;
    end loop;

    profile := payload -> 'user_profile';
    if profile is null then
        return;
    end if;

    -- Resolve preset references
    if profile ? 'default_tld_preset_external_id' then
        select id into preset_id from public.tld_presets where external_id = profile ->> 'default_tld_preset_external_id';
    end if;

    if profile ? 'default_num_domain_preset_external_id' then
        select id into num_preset_id from public.num_domain_presets where external_id = profile ->> 'default_num_domain_preset_external_id';
    end if;

    -- Upsert user profile
    insert into public.user_profiles (
        external_id,
        auth_user_id,
        role,
        license_key,
        default_tld_preset_id,
        default_num_domain_preset_id,
        demo_account,
        metadata
    )
    values (
        profile ->> 'external_id',
        nullif(profile ->> 'auth_user_id', '')::uuid,
        coalesce(profile ->> 'role', 'user'),
        profile ->> 'license_key',
        preset_id,
        num_preset_id,
        coalesce(nullif(profile ->> 'demo_account', '')::boolean, false),
        coalesce(profile -> 'metadata', '{}'::jsonb)
    )
    on conflict (external_id) do update
    set role = excluded.role,
        license_key = excluded.license_key,
        default_tld_preset_id = excluded.default_tld_preset_id,
        default_num_domain_preset_id = excluded.default_num_domain_preset_id,
        demo_account = excluded.demo_account,
        metadata = excluded.metadata
    returning id into profile_id;

    if profile_id is null then
        select id into profile_id from public.user_profiles where external_id = profile ->> 'external_id';
    end if;

    -- Upsert registrar credentials for the profile
    for credential_record in
        select jsonb_array_elements(coalesce(profile -> 'registrar_credentials', '[]'::jsonb))
    loop
        select id into registrar_id from public.registrars where external_id = credential_record ->> 'registrar_external_id';
        if registrar_id is null then
            raise warning 'Registrar % not found when importing credentials', credential_record ->> 'registrar_external_id';
            continue;
        end if;

        insert into public.registrar_credentials (
            user_profile_id,
            registrar_id,
            credentials
        )
        values (
            profile_id,
            registrar_id,
            coalesce(credential_record -> 'credentials', '{}'::jsonb)
        )
        on conflict (user_profile_id, registrar_id) do update
        set credentials = excluded.credentials;
    end loop;

    -- Optionally enqueue a backfill job if requested
    if profile ? 'enqueue_backfill' and (profile ->> 'enqueue_backfill')::boolean then
        insert into public.legacy_backfill_jobs (user_profile_id, payload)
        values (
            profile_id,
            profile
        )
        on conflict do nothing;
    end if;
end;
$$;

-- Claim a batch of legacy backfill jobs safely.
create or replace function public.claim_legacy_backfill_jobs(p_batch_size integer, p_worker_id uuid)
returns setof public.legacy_backfill_jobs
language plpgsql
as $$
begin
    return query
    with candidates as (
        select id
        from public.legacy_backfill_jobs
        where status = 'pending'
          and available_at <= now()
        order by available_at asc, created_at asc
        limit greatest(p_batch_size, 1)
        for update skip locked
    )
    update public.legacy_backfill_jobs j
    set status = 'processing',
        attempts = attempts + 1,
        worker_id = p_worker_id,
        updated_at = now()
    where j.id in (select id from candidates)
    returning j.*;
end;
$$;

-- Mark a legacy job as complete or failed.
create or replace function public.complete_legacy_backfill_job(p_job_id uuid, p_success boolean, p_error text default null, p_retry_in interval default '5 minutes')
returns public.legacy_backfill_jobs
language plpgsql
as $$
declare
    new_status text;
    next_available timestamptz;
    result public.legacy_backfill_jobs%rowtype;
begin
    if p_success then
        new_status := 'succeeded';
        next_available := null;
    else
        new_status := 'failed';
        next_available := now() + coalesce(p_retry_in, interval '5 minutes');
    end if;

    update public.legacy_backfill_jobs
    set status = new_status,
        last_error = p_error,
        available_at = coalesce(next_available, available_at),
        processed_at = case when p_success then now() else processed_at end,
        updated_at = now()
    where id = p_job_id
    returning * into strict result;

    return result;
end;
$$;

commit;
