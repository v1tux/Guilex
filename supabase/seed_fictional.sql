-- Seed EXCLUSIVAMENTE FICTÍCIO para desenvolvimento e testes.
-- Nenhum dado real de cliente, processo ou pessoa. Marcas, empresas e
-- números claramente inventados (prefixo FICT/999...).

insert into app_users (email, role, active) values
    ('legal.owner.teste@example.invalid', 'LEGAL_OWNER', true),
    ('admin.teste@example.invalid', 'SYSTEM_ADMIN', true)
on conflict (email) do nothing;

insert into cases (case_id, piece_type, state, intake, record) values (
    'CASE-FICT00000001',
    'MANIS',
    'RECEIVED',
    jsonb_build_object(
        'schema_version', '1.0.0',
        'piece_type', 'MANIS',
        'process_number', '999000001',
        'client_party_name', 'Empresa Alfa Fictícia Ltda',
        'client_role', 'OPOSTA',
        'objective', 'Manifestação à oposição fictícia para testes',
        'authorization_to_collect', true
    ),
    '{}'::jsonb
) on conflict (case_id) do nothing;
