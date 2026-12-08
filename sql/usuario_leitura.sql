-- Permissões de um usuário SOMENTE LEITURA (rodado por src/usuario_leitura.py).
--
-- {usuario} é trocado pelo nome (ex.: leitor_professores, leitor_n8n). O usuário e a
-- senha são criados pelo script Python ANTES deste arquivo; aqui só entram as permissões.
-- Pode rodar quantas vezes quiser (idempotente): GRANT repetido não muda nada.
--
-- O que ele PODE: ver (USAGE) os schemas silver, gold, controle e historico e ler (SELECT) as tabelas.
-- O que ele NÃO pode: inserir, alterar, apagar ou criar tabelas (nada disso é concedido).

-- Ver os schemas da entrega
GRANT USAGE ON SCHEMA silver, gold, controle, historico TO {usuario};

-- Ler as tabelas que já existem
GRANT SELECT ON ALL TABLES IN SCHEMA silver, gold, controle, historico TO {usuario};

-- Ler também as tabelas criadas no futuro. Importante: a gold é APAGADA e recriada todo
-- dia pela rotina; sem esta linha, o leitor perderia o acesso a ela no dia seguinte.
-- Vale para as tabelas criadas pelo mesmo usuário que roda este script (o da rotina).
ALTER DEFAULT PRIVILEGES IN SCHEMA silver, gold, controle, historico GRANT SELECT ON TABLES TO {usuario};

-- Proteção extra: toda conexão dele já começa em modo "só leitura"
ALTER ROLE {usuario} SET default_transaction_read_only = on;

-- Um limite de tempo, para uma consulta pesada não travar o banco do plano gratuito
ALTER ROLE {usuario} SET statement_timeout = '60s'
