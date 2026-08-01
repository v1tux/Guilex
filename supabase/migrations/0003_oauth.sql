-- Estado do OAuth 2.1 do Remote MCP (clientes registrados dinamicamente,
-- códigos de autorização e tokens).
--
-- Precisa ser persistido: o provedor cloud hiberna o serviço, e um
-- registro de cliente perdido quebraria o conector já configurado no
-- Claude Web, obrigando a refazer a conexão.

create table if not exists oauth_records (
    kind text not null check (kind in ('client', 'pending', 'code',
                                       'access', 'refresh')),
    key text not null,
    record jsonb not null,
    expires_at timestamptz,
    created_at timestamptz not null default now(),
    primary key (kind, key)
);

create index if not exists oauth_records_expiry_idx
    on oauth_records (expires_at);

alter table oauth_records enable row level security;
alter table oauth_records force row level security;

-- Somente o backend (service_role) manipula estes registros; nenhuma
-- política para usuários autenticados é criada de propósito.
drop policy if exists oauth_records_no_public_access on oauth_records;
create policy oauth_records_no_public_access on oauth_records
    for all using (false) with check (false);
