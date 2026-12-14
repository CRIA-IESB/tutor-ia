-- Apaga os dados fictícios carregados por 01_dados_ficticios.sql:
-- usuários com e-mail @exemplo.test, matérias com código FIC-* e tudo
-- o que depende deles. Não mexe em nenhum outro dado.
--
-- No DBeaver, selecione o script inteiro e execute como um comando só
-- (Ctrl+Enter). Tudo roda numa transação: se algo falhar, nada é apagado.
-- Se um usuário fictício tiver revisado material de outra matéria, a
-- transação falha (a revisão é auditoria); resolva esse caso à mão.

SET NOCOUNT ON;
SET XACT_ABORT ON;
-- Exigidos pelo índice filtrado dos aceites; o DBeaver já liga, o sqlcmd não
SET QUOTED_IDENTIFIER ON;
SET ANSI_NULLS ON;

BEGIN TRANSACTION;

SELECT id INTO #usuarios FROM accounts_user
WHERE email LIKE N'%@exemplo.test';

SELECT id INTO #materias FROM materials_subject
WHERE code LIKE N'FIC-%';

SELECT id INTO #conversas FROM chat_conversation
WHERE subject_id IN (SELECT id FROM #materias)
   OR student_id IN (SELECT id FROM #usuarios);

SELECT id INTO #materiais FROM materials_material
WHERE subject_id IN (SELECT id FROM #materias)
   OR teacher_id IN (SELECT id FROM #usuarios);

DELETE FROM chat_conversationaccesslog
WHERE conversation_id IN (SELECT id FROM #conversas)
   OR viewer_id IN (SELECT id FROM #usuarios);
DELETE FROM chat_conversation WHERE id IN (SELECT id FROM #conversas);

DELETE FROM speech_transcription
WHERE material_id IN (SELECT id FROM #materiais);
DELETE FROM knowledge_ingestionjob
WHERE material_id IN (SELECT id FROM #materiais);
DELETE FROM materials_teachingguidance
WHERE material_id IN (SELECT id FROM #materiais);
DELETE FROM materials_material WHERE id IN (SELECT id FROM #materiais);
DELETE FROM materials_enrollment
WHERE student_id IN (SELECT id FROM #usuarios)
   OR classroom_id IN (
       SELECT id FROM materials_classroom
       WHERE subject_id IN (SELECT id FROM #materias)
          OR teacher_id IN (SELECT id FROM #usuarios)
   );
DELETE FROM materials_classroom
WHERE subject_id IN (SELECT id FROM #materias)
   OR teacher_id IN (SELECT id FROM #usuarios);
DELETE FROM materials_subject WHERE id IN (SELECT id FROM #materias);

DELETE FROM accounts_consent WHERE user_id IN (SELECT id FROM #usuarios);
DELETE FROM django_admin_log WHERE user_id IN (SELECT id FROM #usuarios);
DELETE FROM accounts_user_user_permissions
WHERE user_id IN (SELECT id FROM #usuarios);
DELETE FROM accounts_user_groups WHERE user_id IN (SELECT id FROM #usuarios);
DELETE FROM accounts_user WHERE id IN (SELECT id FROM #usuarios);

COMMIT TRANSACTION;

DROP TABLE #usuarios, #materias, #conversas, #materiais;

SELECT N'usuários fictícios restantes' AS item, COUNT(*) AS total
FROM accounts_user WHERE email LIKE N'%@exemplo.test'
UNION ALL
SELECT N'matérias fictícias restantes', COUNT(*)
FROM materials_subject WHERE code LIKE N'FIC-%';
