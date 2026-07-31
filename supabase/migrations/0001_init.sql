-- Fable + MANIS Cloud — migration inicial
-- Projeto Supabase SEPARADO do Axis (nenhuma tabela/chave compartilhada).
-- Todas as tabelas com RLS ativo. Papéis: LEGAL_OWNER (Guilherme — único
-- aprovador jurídico) e SYSTEM_ADMIN (administração técnica).

-- ===== usuários e papéis =====================================================
create table if not exists app_users (
    user_id uuid primary key default gen_random_uuid(),
    auth_uid uuid unique,                -- vínculo com auth.users
    email text not null unique,
    role text not null check (role in ('LEGAL_OWNER', 'SYSTEM_ADMIN')),
    active boolean not null default true,
    created_at timestamptz not null default now()
);

-- helper: papel do usuário autenticado
create or replace function current_app_role() returns text
language sql stable security definer set search_path = public as $$
    select role from app_users
    where auth_uid = auth.uid() and active
    limit 1
$$;

create or replace function is_authorized() returns boolean
language sql stable security definer set search_path = public as $$
    select exists (
        select 1 from app_users where auth_uid = auth.uid() and active
    )
$$;

-- ===== casos =================================================================
create table if not exists cases (
    case_id text primary key,
    piece_type text not null,
    state text not null,
    intake jsonb not null,
    record jsonb not null,
    current_artifact_version int not null default 0,
    deadline_confirmed_by_human boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists parties (
    party_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

create table if not exists marks (
    mark_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

create table if not exists procedural_events (
    event_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

-- ===== jobs retomáveis =======================================================
create table if not exists jobs (
    job_id text primary key,
    case_id text not null references cases(case_id),
    kind text not null,
    status text not null default 'RUNNING',
    idempotency_key text unique,
    checkpoint jsonb not null default '{}'::jsonb,
    progress text,
    error jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists transitions (
    id bigint generated always as identity primary key,
    case_id text not null references cases(case_id),
    job_id text,
    previous_state text,
    next_state text not null,
    occurred_at timestamptz not null default now(),
    actor text not null,
    summary_redacted text not null,
    files_produced jsonb not null default '[]'::jsonb,
    error jsonb
);

-- ===== fontes, evidências, fatos, comparações, findings ======================
create table if not exists sources (
    source_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

create table if not exists evidence_items (
    evidence_id text primary key,
    case_id text not null references cases(case_id),
    sha256 text not null,
    drive_file_id text,          -- binário no Drive dedicado, nunca aqui
    record jsonb not null
);

create table if not exists facts (
    fact_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

create table if not exists comparisons (
    comparison_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

create table if not exists validation_findings (
    finding_id text primary key,
    case_id text not null references cases(case_id),
    severity text not null,
    record jsonb not null,
    created_at timestamptz not null default now()
);

-- ===== artefatos versionados =================================================
create table if not exists artifacts (
    artifact_id text primary key,
    case_id text not null references cases(case_id),
    kind text not null,
    version int not null,
    status text not null,
    sha256 text not null,
    drive_file_id text,
    record jsonb not null,
    created_at timestamptz not null default now()
);

-- ===== aprovações, correções, auditoria, export ==============================
create table if not exists human_approvals (
    approval_id text primary key,
    case_id text not null references cases(case_id),
    user_email text not null,
    user_role text not null,
    decision text not null,
    artifact_version int not null,
    notes text,
    decided_at timestamptz not null default now()
);

create table if not exists corrections (
    correction_id text primary key,
    case_id text not null references cases(case_id),
    record jsonb not null
);

create table if not exists audit_events (
    audit_id bigint generated always as identity primary key,
    case_id text,
    actor text not null,
    action text not null,
    detail_redacted text,
    occurred_at timestamptz not null default now()
);

create table if not exists closed_case_exports (
    case_id text primary key references cases(case_id),
    exported_json jsonb not null,   -- pacote exportável do caso encerrado
    created_at timestamptz not null default now()
);

-- ===== trigger: aprovação jurídica é exclusiva do LEGAL_OWNER ================
create or replace function enforce_legal_owner_approval() returns trigger
language plpgsql security definer set search_path = public as $$
begin
    if new.user_role <> 'LEGAL_OWNER' then
        raise exception
            'Somente LEGAL_OWNER pode registrar decisão jurídica';
    end if;
    return new;
end $$;

drop trigger if exists trg_legal_owner_approval on human_approvals;
create trigger trg_legal_owner_approval
    before insert on human_approvals
    for each row execute function enforce_legal_owner_approval();

-- ===== RLS ===================================================================
-- Ativa RLS em todas as tabelas; acesso somente a usuários autorizados
-- (LEGAL_OWNER ou SYSTEM_ADMIN ativos). Escrita de aprovações restrita a
-- LEGAL_OWNER. service_role (backend) bypassa RLS por design do Supabase e
-- vive exclusivamente no gerenciador de segredos do backend.

do $$
declare t text;
begin
    foreach t in array array[
        'app_users','cases','parties','marks','procedural_events','jobs',
        'transitions','sources','evidence_items','facts','comparisons',
        'validation_findings','artifacts','human_approvals','corrections',
        'audit_events','closed_case_exports'
    ] loop
        execute format('alter table %I enable row level security', t);
        execute format('alter table %I force row level security', t);
        -- leitura: qualquer usuário autorizado ativo
        execute format(
            'drop policy if exists %I on %I',
            t || '_select_authorized', t);
        execute format(
            'create policy %I on %I for select using (is_authorized())',
            t || '_select_authorized', t);
    end loop;
end $$;

-- escrita geral: usuários autorizados (backend usa service_role)
do $$
declare t text;
begin
    foreach t in array array[
        'cases','parties','marks','procedural_events','jobs','transitions',
        'sources','evidence_items','facts','comparisons',
        'validation_findings','artifacts','corrections','audit_events'
    ] loop
        execute format(
            'drop policy if exists %I on %I', t || '_write_authorized', t);
        execute format(
            'create policy %I on %I for all using (is_authorized()) '
            'with check (is_authorized())',
            t || '_write_authorized', t);
    end loop;
end $$;

-- aprovações: INSERT somente LEGAL_OWNER; sem UPDATE/DELETE (imutáveis)
drop policy if exists human_approvals_insert_legal_owner on human_approvals;
create policy human_approvals_insert_legal_owner on human_approvals
    for insert with check (current_app_role() = 'LEGAL_OWNER');

-- app_users: administração somente SYSTEM_ADMIN ou LEGAL_OWNER
drop policy if exists app_users_admin_write on app_users;
create policy app_users_admin_write on app_users
    for all using (current_app_role() in ('LEGAL_OWNER','SYSTEM_ADMIN'))
    with check (current_app_role() in ('LEGAL_OWNER','SYSTEM_ADMIN'));

-- exports de casos encerrados: escrita apenas backend/admins
drop policy if exists closed_exports_write on closed_case_exports;
create policy closed_exports_write on closed_case_exports
    for insert with check (
        current_app_role() in ('LEGAL_OWNER','SYSTEM_ADMIN'));
