-- Cria o banco da aplicação, se ainda não existir.
-- O nome vem da variável DB_NAME, passada pelo compose (SQLSERVER_DATABASE no .env).
IF DB_ID(N'$(DB_NAME)') IS NULL
    CREATE DATABASE [$(DB_NAME)];
GO

-- Nível 130 = SQL Server 2016, a versão de produção da TI do IESB.
-- Assim o ambiente local recusa recursos de T-SQL que a 2016 não tem.
ALTER DATABASE [$(DB_NAME)] SET COMPATIBILITY_LEVEL = 130;
GO

PRINT 'Banco $(DB_NAME) pronto (compatibilidade 130 / SQL Server 2016).';
GO
