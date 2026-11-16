-- Acessos do time ao banco compartilhado na Azure (banco tutor_iesb).
-- Rode conectado ao banco tutor_iesb com o administrador do servidor.
-- No DBeaver, selecione o script inteiro e execute como um comando só
-- (Ctrl+Enter).
--
-- Antes de rodar, troque cada <SENHA_...> por uma senha gerada no
-- gerenciador de senhas. A Azure exige 8+ caracteres com maiúsculas,
-- minúsculas, números e símbolos, e recusa senha que contenha o nome do
-- usuário. Evite $ (quebra no .env do Docker Compose) e aspas simples.
-- Não faça commit com as senhas preenchidas: preencha só na cópia aberta
-- no DBeaver.
--
-- Papéis:
--   time_dev      lê e grava dados; não cria nem altera tabelas
--                 (o esquema muda só pelo GitHub Actions, com tutor_migracoes)
--   time_leitura  só lê; para quem precisa consultar, como a PMO
--
-- Cada pessoa troca a própria senha no primeiro acesso:
--   ALTER USER <nome> WITH PASSWORD = N'<nova>' OLD_PASSWORD = N'<atual>';

SET NOCOUNT ON;

IF DATABASE_PRINCIPAL_ID(N'time_dev') IS NULL
    CREATE ROLE time_dev;
GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::dbo TO time_dev;
GRANT VIEW DEFINITION ON SCHEMA::dbo TO time_dev;

IF DATABASE_PRINCIPAL_ID(N'time_leitura') IS NULL
    CREATE ROLE time_leitura;
GRANT SELECT ON SCHEMA::dbo TO time_leitura;
GRANT VIEW DEFINITION ON SCHEMA::dbo TO time_leitura;

-- Desenvolvimento: lê e grava dados
IF DATABASE_PRINCIPAL_ID(N'gabriel_dev_back') IS NULL
    CREATE USER gabriel_dev_back WITH PASSWORD = N'<SENHA_GABRIEL>';
ALTER ROLE time_dev ADD MEMBER gabriel_dev_back;

IF DATABASE_PRINCIPAL_ID(N'sofia_dev_front') IS NULL
    CREATE USER sofia_dev_front WITH PASSWORD = N'<SENHA_SOFIA>';
ALTER ROLE time_dev ADD MEMBER sofia_dev_front;

-- PMO: só consulta
IF DATABASE_PRINCIPAL_ID(N'lara_pmo') IS NULL
    CREATE USER lara_pmo WITH PASSWORD = N'<SENHA_LARA>';
ALTER ROLE time_leitura ADD MEMBER lara_pmo;

-- Para incluir alguém, copie um bloco acima e troque o nome, a senha e o
-- papel. Para tirar o acesso de alguém:
-- DROP USER <nome>;

-- Conferência: quem está em cada papel
SELECT r.name AS papel, m.name AS pessoa
FROM sys.database_role_members rm
JOIN sys.database_principals r ON r.principal_id = rm.role_principal_id
JOIN sys.database_principals m ON m.principal_id = rm.member_principal_id
WHERE r.name IN (N'time_dev', N'time_leitura', N'db_owner')
ORDER BY r.name, m.name;
