-- Registros auxiliares que não possuem tabela tipada própria
-- (checklist do APOL, draft payload do Fable, conflitos entre fontes).
-- As demais entidades continuam nas tabelas tipadas de 0001_init.sql.

create table if not exists records (
    case_id text not null references cases(case_id),
    kind text not null,
    record_id text not null,
    record jsonb not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    primary key (case_id, kind, record_id)
);

create index if not exists records_case_kind_idx on records (case_id, kind);

alter table records enable row level security;
alter table records force row level security;

drop policy if exists records_select_authorized on records;
create policy records_select_authorized on records
    for select using (is_authorized());

drop policy if exists records_write_authorized on records;
create policy records_write_authorized on records
    for all using (is_authorized()) with check (is_authorized());
