-- Acessos do time ao banco compartilhado na Azure (banco tutor_iesb).
-- Rode conectado ao banco tutor_iesb com o administrador do servidor.
-- No DBeaver, selecione o script inteiro e execute como um comando só
-- (Ctrl+Enter).
--
-- Antes de rodar, troque cada <SENHA_...> por uma senha gerada no
-- gerenciador de senhas (8+ caracteres, com maiúsculas, minúsculas, números
-- e símbolos; sem aspas simples). Não faça commit com as senhas
-- preenchidas: preencha só na cópia aberta no DBeaver.
--
-- Papéis:
--   time_dev      lê e grava dados; não cria nem altera tabelas
--                 (o esquema muda só pelo GitHub Actions, com tutor_migracoes)
--   time_leitura  só lê; para quem precisa consultar, como a coordenação

SET NOCOUNT ON;

IF DATABASE_PRINCIPAL_ID(N'time_dev') IS NULL
    CREATE ROLE time_dev;
GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::dbo TO time_dev;
GRANT VIEW DEFINITION ON SCHEMA::dbo TO time_dev;

IF DATABASE_PRINCIPAL_ID(N'time_leitura') IS NULL
    CREATE ROLE time_leitura;
GRANT SELECT ON SCHEMA::dbo TO time_leitura;
GRANT VIEW DEFINITION ON SCHEMA::dbo TO time_leitura;

-- Uma linha por pessoa: o nome do usuário segue o login do GitHub.
-- Para incluir alguém, copie o bloco e troque o nome e a senha.
IF DATABASE_PRINCIPAL_ID(N'ghostopw') IS NULL
    CREATE USER ghostopw WITH PASSWORD = N'<SENHA_GHOSTOPW>';
ALTER ROLE time_dev ADD MEMBER ghostopw;

IF DATABASE_PRINCIPAL_ID(N'tempestagui') IS NULL
    CREATE USER tempestagui WITH PASSWORD = N'<SENHA_TEMPESTAGUI>';
ALTER ROLE time_dev ADD MEMBER tempestagui;

IF DATABASE_PRINCIPAL_ID(N'ljuliaads') IS NULL
    CREATE USER ljuliaads WITH PASSWORD = N'<SENHA_LJULIAADS>';
ALTER ROLE time_dev ADD MEMBER ljuliaads;

-- Para quem só consulta, use o papel time_leitura:
-- IF DATABASE_PRINCIPAL_ID(N'<nome>') IS NULL
--     CREATE USER <nome> WITH PASSWORD = N'<SENHA>';
-- ALTER ROLE time_leitura ADD MEMBER <nome>;

-- Para tirar o acesso de alguém:
-- DROP USER <nome>;

-- Conferência: quem está em cada papel
SELECT r.name AS papel, m.name AS pessoa
FROM sys.database_role_members rm
JOIN sys.database_principals r ON r.principal_id = rm.role_principal_id
JOIN sys.database_principals m ON m.principal_id = rm.member_principal_id
WHERE r.name IN (N'time_dev', N'time_leitura', N'db_owner')
ORDER BY r.name, m.name;
