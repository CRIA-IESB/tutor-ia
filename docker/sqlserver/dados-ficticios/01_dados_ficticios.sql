-- Dados fictícios para o banco do Tutor IA (SQL Server).
-- Gerado para o piloto: 3 matérias (uma turma em cada), 3 professores,
-- 90 alunos (30 matriculados por matéria) e 2 pessoas da coordenação.
-- Nenhum dado é real.
--
-- Como rodar: ver README.md desta pasta. No DBeaver, selecione o script
-- inteiro e execute como um comando só (Ctrl+Enter), não com Alt+X.
-- Para apagar tudo depois: 02_limpar_dados_ficticios.sql.
--
-- Senha de todos os usuários fictícios: ver README.md desta pasta.
-- Arquivos dos materiais: os caminhos são fictícios, os arquivos não
-- existem no armazenamento. Mensagens das conversas ficam no MongoDB e
-- não fazem parte deste script.

SET NOCOUNT ON;
SET XACT_ABORT ON;
-- Exigidos pelo índice filtrado dos aceites; o DBeaver já liga, o sqlcmd não
SET QUOTED_IDENTIFIER ON;
SET ANSI_NULLS ON;

IF EXISTS (SELECT 1 FROM accounts_user WHERE email LIKE N'%@exemplo.test')
    THROW 50001, N'Os dados fictícios já foram carregados. Rode 02_limpar_dados_ficticios.sql antes de carregar de novo.', 1;

BEGIN TRANSACTION;

DECLARE @agora DATETIME2 = SYSUTCDATETIME();
DECLARE @senha NVARCHAR(128) = N'pbkdf2_sha256$1000000$tutorficticio2026$RW/20vJM0BuC8AMYOdhboG40Hl06nwWxIfFOTgsKaAo=';

-- 1. Pessoas: usuário, nome, sobrenome, e-mail, acessa o painel, grupo,
--    dias desde o cadastro
CREATE TABLE #pessoas (
    username NVARCHAR(150), first_name NVARCHAR(150),
    last_name NVARCHAR(150), email NVARCHAR(254), is_staff BIT,
    grupo NVARCHAR(150), dias INT
);
INSERT INTO #pessoas VALUES
    (N'coord.marina', N'Marina', N'Albuquerque', N'coord.marina@exemplo.test', 1, N'Administrador', 120),
    (N'coord.rafael', N'Rafael', N'Teixeira', N'coord.rafael@exemplo.test', 1, N'Administrador', 120),
    (N'prof.helena', N'Helena', N'Vasconcelos', N'prof.helena@exemplo.test', 0, N'Professor', 90),
    (N'prof.otavio', N'Otávio', N'Rezende', N'prof.otavio@exemplo.test', 0, N'Professor', 90),
    (N'prof.beatriz', N'Beatriz', N'Monteiro', N'prof.beatriz@exemplo.test', 0, N'Professor', 90),
    (N'aluno001', N'Ana', N'Almeida', N'aluno001@exemplo.test', 0, N'Aluno', 59),
    (N'aluno002', N'Bruno', N'Almeida', N'aluno002@exemplo.test', 0, N'Aluno', 58),
    (N'aluno003', N'Carla', N'Almeida', N'aluno003@exemplo.test', 0, N'Aluno', 57),
    (N'aluno004', N'Diego', N'Almeida', N'aluno004@exemplo.test', 0, N'Aluno', 56),
    (N'aluno005', N'Elisa', N'Almeida', N'aluno005@exemplo.test', 0, N'Aluno', 55),
    (N'aluno006', N'Felipe', N'Almeida', N'aluno006@exemplo.test', 0, N'Aluno', 54),
    (N'aluno007', N'Gabriela', N'Almeida', N'aluno007@exemplo.test', 0, N'Aluno', 53),
    (N'aluno008', N'Heitor', N'Almeida', N'aluno008@exemplo.test', 0, N'Aluno', 52),
    (N'aluno009', N'Isabela', N'Almeida', N'aluno009@exemplo.test', 0, N'Aluno', 51),
    (N'aluno010', N'João', N'Almeida', N'aluno010@exemplo.test', 0, N'Aluno', 50),
    (N'aluno011', N'Karina', N'Almeida', N'aluno011@exemplo.test', 0, N'Aluno', 49),
    (N'aluno012', N'Lucas', N'Almeida', N'aluno012@exemplo.test', 0, N'Aluno', 48),
    (N'aluno013', N'Mariana', N'Almeida', N'aluno013@exemplo.test', 0, N'Aluno', 47),
    (N'aluno014', N'Nicolas', N'Almeida', N'aluno014@exemplo.test', 0, N'Aluno', 46),
    (N'aluno015', N'Olívia', N'Almeida', N'aluno015@exemplo.test', 0, N'Aluno', 45),
    (N'aluno016', N'Paulo', N'Almeida', N'aluno016@exemplo.test', 0, N'Aluno', 44),
    (N'aluno017', N'Rafaela', N'Almeida', N'aluno017@exemplo.test', 0, N'Aluno', 43),
    (N'aluno018', N'Samuel', N'Almeida', N'aluno018@exemplo.test', 0, N'Aluno', 42),
    (N'aluno019', N'Tatiane', N'Almeida', N'aluno019@exemplo.test', 0, N'Aluno', 41),
    (N'aluno020', N'Vinícius', N'Almeida', N'aluno020@exemplo.test', 0, N'Aluno', 60),
    (N'aluno021', N'Yasmin', N'Almeida', N'aluno021@exemplo.test', 0, N'Aluno', 59),
    (N'aluno022', N'Caio', N'Almeida', N'aluno022@exemplo.test', 0, N'Aluno', 58),
    (N'aluno023', N'Débora', N'Almeida', N'aluno023@exemplo.test', 0, N'Aluno', 57),
    (N'aluno024', N'Eduardo', N'Almeida', N'aluno024@exemplo.test', 0, N'Aluno', 56),
    (N'aluno025', N'Fernanda', N'Almeida', N'aluno025@exemplo.test', 0, N'Aluno', 55),
    (N'aluno026', N'Gustavo', N'Almeida', N'aluno026@exemplo.test', 0, N'Aluno', 54),
    (N'aluno027', N'Helena', N'Almeida', N'aluno027@exemplo.test', 0, N'Aluno', 53),
    (N'aluno028', N'Igor', N'Almeida', N'aluno028@exemplo.test', 0, N'Aluno', 52),
    (N'aluno029', N'Júlia', N'Almeida', N'aluno029@exemplo.test', 0, N'Aluno', 51),
    (N'aluno030', N'Leonardo', N'Almeida', N'aluno030@exemplo.test', 0, N'Aluno', 50),
    (N'aluno031', N'Ana', N'Barros', N'aluno031@exemplo.test', 0, N'Aluno', 49),
    (N'aluno032', N'Bruno', N'Barros', N'aluno032@exemplo.test', 0, N'Aluno', 48),
    (N'aluno033', N'Carla', N'Barros', N'aluno033@exemplo.test', 0, N'Aluno', 47),
    (N'aluno034', N'Diego', N'Barros', N'aluno034@exemplo.test', 0, N'Aluno', 46),
    (N'aluno035', N'Elisa', N'Barros', N'aluno035@exemplo.test', 0, N'Aluno', 45),
    (N'aluno036', N'Felipe', N'Barros', N'aluno036@exemplo.test', 0, N'Aluno', 44),
    (N'aluno037', N'Gabriela', N'Barros', N'aluno037@exemplo.test', 0, N'Aluno', 43),
    (N'aluno038', N'Heitor', N'Barros', N'aluno038@exemplo.test', 0, N'Aluno', 42),
    (N'aluno039', N'Isabela', N'Barros', N'aluno039@exemplo.test', 0, N'Aluno', 41),
    (N'aluno040', N'João', N'Barros', N'aluno040@exemplo.test', 0, N'Aluno', 60),
    (N'aluno041', N'Karina', N'Barros', N'aluno041@exemplo.test', 0, N'Aluno', 59),
    (N'aluno042', N'Lucas', N'Barros', N'aluno042@exemplo.test', 0, N'Aluno', 58),
    (N'aluno043', N'Mariana', N'Barros', N'aluno043@exemplo.test', 0, N'Aluno', 57),
    (N'aluno044', N'Nicolas', N'Barros', N'aluno044@exemplo.test', 0, N'Aluno', 56),
    (N'aluno045', N'Olívia', N'Barros', N'aluno045@exemplo.test', 0, N'Aluno', 55),
    (N'aluno046', N'Paulo', N'Barros', N'aluno046@exemplo.test', 0, N'Aluno', 54),
    (N'aluno047', N'Rafaela', N'Barros', N'aluno047@exemplo.test', 0, N'Aluno', 53),
    (N'aluno048', N'Samuel', N'Barros', N'aluno048@exemplo.test', 0, N'Aluno', 52),
    (N'aluno049', N'Tatiane', N'Barros', N'aluno049@exemplo.test', 0, N'Aluno', 51),
    (N'aluno050', N'Vinícius', N'Barros', N'aluno050@exemplo.test', 0, N'Aluno', 50),
    (N'aluno051', N'Yasmin', N'Barros', N'aluno051@exemplo.test', 0, N'Aluno', 49),
    (N'aluno052', N'Caio', N'Barros', N'aluno052@exemplo.test', 0, N'Aluno', 48),
    (N'aluno053', N'Débora', N'Barros', N'aluno053@exemplo.test', 0, N'Aluno', 47),
    (N'aluno054', N'Eduardo', N'Barros', N'aluno054@exemplo.test', 0, N'Aluno', 46),
    (N'aluno055', N'Fernanda', N'Barros', N'aluno055@exemplo.test', 0, N'Aluno', 45),
    (N'aluno056', N'Gustavo', N'Barros', N'aluno056@exemplo.test', 0, N'Aluno', 44),
    (N'aluno057', N'Helena', N'Barros', N'aluno057@exemplo.test', 0, N'Aluno', 43),
    (N'aluno058', N'Igor', N'Barros', N'aluno058@exemplo.test', 0, N'Aluno', 42),
    (N'aluno059', N'Júlia', N'Barros', N'aluno059@exemplo.test', 0, N'Aluno', 41),
    (N'aluno060', N'Leonardo', N'Barros', N'aluno060@exemplo.test', 0, N'Aluno', 60),
    (N'aluno061', N'Ana', N'Cardoso', N'aluno061@exemplo.test', 0, N'Aluno', 59),
    (N'aluno062', N'Bruno', N'Cardoso', N'aluno062@exemplo.test', 0, N'Aluno', 58),
    (N'aluno063', N'Carla', N'Cardoso', N'aluno063@exemplo.test', 0, N'Aluno', 57),
    (N'aluno064', N'Diego', N'Cardoso', N'aluno064@exemplo.test', 0, N'Aluno', 56),
    (N'aluno065', N'Elisa', N'Cardoso', N'aluno065@exemplo.test', 0, N'Aluno', 55),
    (N'aluno066', N'Felipe', N'Cardoso', N'aluno066@exemplo.test', 0, N'Aluno', 54),
    (N'aluno067', N'Gabriela', N'Cardoso', N'aluno067@exemplo.test', 0, N'Aluno', 53),
    (N'aluno068', N'Heitor', N'Cardoso', N'aluno068@exemplo.test', 0, N'Aluno', 52),
    (N'aluno069', N'Isabela', N'Cardoso', N'aluno069@exemplo.test', 0, N'Aluno', 51),
    (N'aluno070', N'João', N'Cardoso', N'aluno070@exemplo.test', 0, N'Aluno', 50),
    (N'aluno071', N'Karina', N'Cardoso', N'aluno071@exemplo.test', 0, N'Aluno', 49),
    (N'aluno072', N'Lucas', N'Cardoso', N'aluno072@exemplo.test', 0, N'Aluno', 48),
    (N'aluno073', N'Mariana', N'Cardoso', N'aluno073@exemplo.test', 0, N'Aluno', 47),
    (N'aluno074', N'Nicolas', N'Cardoso', N'aluno074@exemplo.test', 0, N'Aluno', 46),
    (N'aluno075', N'Olívia', N'Cardoso', N'aluno075@exemplo.test', 0, N'Aluno', 45),
    (N'aluno076', N'Paulo', N'Cardoso', N'aluno076@exemplo.test', 0, N'Aluno', 44),
    (N'aluno077', N'Rafaela', N'Cardoso', N'aluno077@exemplo.test', 0, N'Aluno', 43),
    (N'aluno078', N'Samuel', N'Cardoso', N'aluno078@exemplo.test', 0, N'Aluno', 42),
    (N'aluno079', N'Tatiane', N'Cardoso', N'aluno079@exemplo.test', 0, N'Aluno', 41),
    (N'aluno080', N'Vinícius', N'Cardoso', N'aluno080@exemplo.test', 0, N'Aluno', 60),
    (N'aluno081', N'Yasmin', N'Cardoso', N'aluno081@exemplo.test', 0, N'Aluno', 59),
    (N'aluno082', N'Caio', N'Cardoso', N'aluno082@exemplo.test', 0, N'Aluno', 58),
    (N'aluno083', N'Débora', N'Cardoso', N'aluno083@exemplo.test', 0, N'Aluno', 57),
    (N'aluno084', N'Eduardo', N'Cardoso', N'aluno084@exemplo.test', 0, N'Aluno', 56),
    (N'aluno085', N'Fernanda', N'Cardoso', N'aluno085@exemplo.test', 0, N'Aluno', 55),
    (N'aluno086', N'Gustavo', N'Cardoso', N'aluno086@exemplo.test', 0, N'Aluno', 54),
    (N'aluno087', N'Helena', N'Cardoso', N'aluno087@exemplo.test', 0, N'Aluno', 53),
    (N'aluno088', N'Igor', N'Cardoso', N'aluno088@exemplo.test', 0, N'Aluno', 52),
    (N'aluno089', N'Júlia', N'Cardoso', N'aluno089@exemplo.test', 0, N'Aluno', 51),
    (N'aluno090', N'Leonardo', N'Cardoso', N'aluno090@exemplo.test', 0, N'Aluno', 50);

INSERT INTO accounts_user (password, last_login, is_superuser, username,
    first_name, last_name, email, is_staff, is_active, date_joined)
SELECT @senha, NULL, 0, username, first_name, last_name, email, is_staff, 1,
    DATEADD(DAY, -dias, @agora)
FROM #pessoas;

INSERT INTO accounts_user_groups (user_id, group_id)
SELECT u.id, g.id
FROM #pessoas p
JOIN accounts_user u ON u.username = p.username
JOIN auth_group g ON g.name = p.grupo;

-- 2. Aceites (LGPD): todos os alunos aceitaram o uso do tutor; um em cada
--    três aceitou o refinamento do modelo; aluno030 e aluno060 aceitaram e
--    depois revogaram o refinamento
INSERT INTO accounts_consent (user_id, purpose, terms_version, accepted_at,
    revoked_at)
SELECT u.id, N'service_use', N'1.0', u.date_joined, NULL
FROM accounts_user u JOIN #pessoas p ON p.username = u.username
WHERE p.grupo = N'Aluno';

INSERT INTO accounts_consent (user_id, purpose, terms_version, accepted_at,
    revoked_at)
SELECT u.id, N'model_training', N'1.0', u.date_joined,
    CASE WHEN u.username IN (N'aluno030', N'aluno060')
         THEN DATEADD(DAY, 10, u.date_joined) END
FROM accounts_user u JOIN #pessoas p ON p.username = u.username
WHERE p.grupo = N'Aluno'
  AND TRY_CAST(RIGHT(u.username, 3) AS INT) % 3 = 0;

-- 3. Matérias e professor responsável
CREATE TABLE #materias (
    code NVARCHAR(30), name NVARCHAR(200), professor NVARCHAR(150)
);
INSERT INTO #materias VALUES
    (N'FIC-LGPD101', N'Proteção de Dados e LGPD', N'prof.helena'),
    (N'FIC-ALG101', N'Algoritmos e Programação', N'prof.otavio'),
    (N'FIC-EST101', N'Estatística Aplicada', N'prof.beatriz');

INSERT INTO materials_subject (code, name)
SELECT code, name FROM #materias;

-- 3b. Turmas e matrículas: uma turma por matéria (2026.2, turma A), com
--     todos os objetivos e o modo Socrático, e 30 alunos em cada uma
--     (001-030 LGPD, 031-060 Algoritmos, 061-090 Estatística)
INSERT INTO materials_classroom (subject_id, teacher_id, period, code,
    enabled_objectives, enabled_modes, created_at, updated_at)
SELECT s.id, u.id, N'2026.2', N'A',
    N'["ask_questions", "learn_from_scratch", "test_knowledge", "prepare_presentation", "study_plan", "generate_prompts"]',
    N'["socratic"]', @agora, @agora
FROM #materias m
JOIN materials_subject s ON s.code = m.code
JOIN accounts_user u ON u.username = m.professor;

INSERT INTO materials_enrollment (classroom_id, student_id, created_at)
SELECT c.id, u.id, @agora
FROM #pessoas p
JOIN accounts_user u ON u.username = p.username
JOIN materials_subject s ON s.code = CASE
    WHEN TRY_CAST(RIGHT(p.username, 3) AS INT) <= 30 THEN N'FIC-LGPD101'
    WHEN TRY_CAST(RIGHT(p.username, 3) AS INT) <= 60 THEN N'FIC-ALG101'
    ELSE N'FIC-EST101' END
JOIN materials_classroom c ON c.subject_id = s.id
    AND c.period = N'2026.2' AND c.code = N'A'
WHERE p.grupo = N'Aluno';

-- 4. Materiais: matéria, título, tipo, status, arquivo, motivo da recusa,
--    status da indexação, nº de trechos, erro da indexação, dias atrás
CREATE TABLE #materiais (
    code NVARCHAR(30), title NVARCHAR(200), kind NVARCHAR(30),
    status NVARCHAR(20), arquivo NVARCHAR(100), motivo NVARCHAR(MAX),
    indexacao NVARCHAR(20), trechos INT, erro NVARCHAR(MAX), dias INT
);
INSERT INTO #materiais VALUES
    (N'FIC-LGPD101', N'Aula 1 - Introdução à LGPD', N'slides', N'approved', N'materials/2026/11/lgpd-aula1-slides.pdf', N'', N'indexed', 42, N'', 30),
    (N'FIC-LGPD101', N'Apostila - Bases legais', N'document', N'approved', N'materials/2026/11/lgpd-apostila-bases-legais.pdf', N'', N'indexed', 118, N'', 29),
    (N'FIC-LGPD101', N'Atividade 1 - Casos de tratamento', N'activity', N'approved', N'materials/2026/11/lgpd-atividade1.docx', N'', N'indexed', 15, N'', 28),
    (N'FIC-LGPD101', N'Gravação - Aula 2 (direitos do titular)', N'lecture_recording', N'approved', N'materials/2026/11/lgpd-aula2-gravacao.m4a', N'', N'indexed', 37, N'', 27),
    (N'FIC-LGPD101', N'Prova 1 - 2026/2', N'exam', N'pending', N'materials/2026/11/lgpd-prova1.pdf', N'', NULL, 0, N'', 26),
    (N'FIC-ALG101', N'Aula 1 - Variáveis e tipos', N'slides', N'approved', N'materials/2026/11/alg-aula1-slides.pptx', N'', N'indexed', 28, N'', 25),
    (N'FIC-ALG101', N'Lista de exercícios 1', N'activity', N'approved', N'materials/2026/11/alg-lista1.pdf', N'', N'indexed', 12, N'', 24),
    (N'FIC-ALG101', N'Apostila - Estruturas de repetição', N'document', N'approved', N'materials/2026/11/alg-apostila-repeticao.pdf', N'', N'failed', 0, N'Arquivo protegido por senha: não foi possível extrair o texto.', 23),
    (N'FIC-ALG101', N'Foto do quadro - aula 3', N'document', N'rejected', N'materials/2026/11/alg-foto-quadro.jpg', N'Imagem ilegível. Envie o conteúdo em PDF.', NULL, 0, N'', 22),
    (N'FIC-ALG101', N'Prova 1 - 2026/2', N'exam', N'pending', N'materials/2026/11/alg-prova1.pdf', N'', NULL, 0, N'', 21),
    (N'FIC-EST101', N'Aula 1 - Estatística descritiva', N'slides', N'approved', N'materials/2026/11/est-aula1-slides.pdf', N'', N'indexed', 31, N'', 20),
    (N'FIC-EST101', N'Apostila - Probabilidade', N'document', N'approved', N'materials/2026/11/est-apostila-probabilidade.pdf', N'', N'indexed', 96, N'', 19),
    (N'FIC-EST101', N'Gravação - Aula 2 (distribuição normal)', N'lecture_recording', N'approved', N'materials/2026/11/est-aula2-gravacao.m4a', N'', N'indexed', 29, N'', 18),
    (N'FIC-EST101', N'Atividade 1 - Medidas de dispersão', N'activity', N'pending', N'materials/2026/11/est-atividade1.pdf', N'', NULL, 0, N'', 17);

INSERT INTO materials_material (subject_id, teacher_id, title, kind, [file],
    status, reviewed_by_id, reviewed_at, rejection_reason, created_at,
    updated_at)
SELECT s.id, prof.id, m.title, m.kind, m.arquivo, m.status,
    CASE WHEN m.status = N'pending' THEN NULL ELSE coord.id END,
    CASE WHEN m.status = N'pending' THEN NULL
         ELSE DATEADD(DAY, -m.dias + 1, @agora) END,
    m.motivo, DATEADD(DAY, -m.dias, @agora), DATEADD(DAY, -m.dias, @agora)
FROM #materiais m
JOIN #materias mt ON mt.code = m.code
JOIN materials_subject s ON s.code = m.code
JOIN accounts_user prof ON prof.username = mt.professor
JOIN accounts_user coord ON coord.username = N'coord.marina';

-- 5. Orientação do professor nos materiais aprovados que não são gravação
CREATE TABLE #orientacoes (
    code NVARCHAR(30), skills NVARCHAR(MAX), personality NVARCHAR(MAX)
);
INSERT INTO #orientacoes VALUES
    (N'FIC-LGPD101', N'Identificar a base legal adequada para cada tratamento de dados.', N'Didático e próximo, com exemplos do dia a dia de uma faculdade.'),
    (N'FIC-ALG101', N'Escrever e depurar programas simples passo a passo.', N'Paciente; faz perguntas antes de dar a resposta pronta.'),
    (N'FIC-EST101', N'Interpretar medidas estatísticas em situações reais.', N'Objetivo, sempre com um exemplo numérico curto.');

INSERT INTO materials_teachingguidance (material_id, skills, personality,
    created_at, updated_at)
SELECT mat.id, o.skills, o.personality, mat.reviewed_at, mat.reviewed_at
FROM materials_material mat
JOIN materials_subject s ON s.id = mat.subject_id
JOIN #orientacoes o ON o.code = s.code
WHERE mat.status = N'approved' AND mat.kind <> N'lecture_recording';

-- 6. Indexação no RAG dos materiais aprovados. Os trechos não existem no
--    Qdrant: para testar a busca, envie um material de verdade pelo sistema.
INSERT INTO knowledge_ingestionjob (material_id, status, chunk_count, error,
    created_at, updated_at, finished_at)
SELECT mat.id, m.indexacao, m.trechos, m.erro, mat.reviewed_at,
    mat.reviewed_at, mat.reviewed_at
FROM materials_material mat
JOIN materials_subject s ON s.id = mat.subject_id
JOIN #materiais m ON m.code = s.code AND m.title = mat.title
WHERE m.indexacao IS NOT NULL;

-- 7. Transcrição das gravações de aula aprovadas
INSERT INTO speech_transcription (material_id, status, text, model_name,
    duration_seconds, error, created_at, updated_at, finished_at)
SELECT mat.id, N'done',
    N'Transcrição fictícia: ' + mat.title
        + N'. Texto de exemplo para testar a tela e a busca.',
    N'whisper-small', 2700, N'', mat.reviewed_at, mat.reviewed_at,
    mat.reviewed_at
FROM materials_material mat
JOIN materials_subject s ON s.id = mat.subject_id
WHERE s.code LIKE N'FIC-%' AND mat.kind = N'lecture_recording'
  AND mat.status = N'approved';

-- 8. Conversas dos alunos (as mensagens ficam no MongoDB)
CREATE TABLE #conversas (
    username NVARCHAR(150), code NVARCHAR(30), title NVARCHAR(200), dias INT
);
INSERT INTO #conversas VALUES
    (N'aluno001', N'FIC-LGPD101', N'Direitos do titular', 3),
    (N'aluno002', N'FIC-LGPD101', N'Dado pessoal sensível', 6),
    (N'aluno002', N'FIC-LGPD101', N'Papel do encarregado de dados', 13),
    (N'aluno003', N'FIC-LGPD101', N'Papel do encarregado de dados', 9),
    (N'aluno003', N'FIC-LGPD101', N'Incidentes de segurança', 16),
    (N'aluno003', N'FIC-LGPD101', N'Bases legais do tratamento', 23),
    (N'aluno005', N'FIC-LGPD101', N'Bases legais do tratamento', 15),
    (N'aluno006', N'FIC-LGPD101', N'Direitos do titular', 18),
    (N'aluno006', N'FIC-LGPD101', N'Dado pessoal sensível', 25),
    (N'aluno007', N'FIC-LGPD101', N'Dado pessoal sensível', 21),
    (N'aluno007', N'FIC-LGPD101', N'Papel do encarregado de dados', 28),
    (N'aluno007', N'FIC-LGPD101', N'Incidentes de segurança', 5),
    (N'aluno009', N'FIC-LGPD101', N'Incidentes de segurança', 27),
    (N'aluno010', N'FIC-LGPD101', N'Bases legais do tratamento', 0),
    (N'aluno010', N'FIC-LGPD101', N'Direitos do titular', 7),
    (N'aluno011', N'FIC-LGPD101', N'Direitos do titular', 3),
    (N'aluno011', N'FIC-LGPD101', N'Dado pessoal sensível', 10),
    (N'aluno011', N'FIC-LGPD101', N'Papel do encarregado de dados', 17),
    (N'aluno013', N'FIC-LGPD101', N'Papel do encarregado de dados', 9),
    (N'aluno014', N'FIC-LGPD101', N'Incidentes de segurança', 12),
    (N'aluno014', N'FIC-LGPD101', N'Bases legais do tratamento', 19),
    (N'aluno015', N'FIC-LGPD101', N'Bases legais do tratamento', 15),
    (N'aluno015', N'FIC-LGPD101', N'Direitos do titular', 22),
    (N'aluno015', N'FIC-LGPD101', N'Dado pessoal sensível', 29),
    (N'aluno017', N'FIC-LGPD101', N'Dado pessoal sensível', 21),
    (N'aluno018', N'FIC-LGPD101', N'Papel do encarregado de dados', 24),
    (N'aluno018', N'FIC-LGPD101', N'Incidentes de segurança', 1),
    (N'aluno019', N'FIC-LGPD101', N'Incidentes de segurança', 27),
    (N'aluno019', N'FIC-LGPD101', N'Bases legais do tratamento', 4),
    (N'aluno019', N'FIC-LGPD101', N'Direitos do titular', 11),
    (N'aluno021', N'FIC-LGPD101', N'Direitos do titular', 3),
    (N'aluno022', N'FIC-LGPD101', N'Dado pessoal sensível', 6),
    (N'aluno022', N'FIC-LGPD101', N'Papel do encarregado de dados', 13),
    (N'aluno023', N'FIC-LGPD101', N'Papel do encarregado de dados', 9),
    (N'aluno023', N'FIC-LGPD101', N'Incidentes de segurança', 16),
    (N'aluno023', N'FIC-LGPD101', N'Bases legais do tratamento', 23),
    (N'aluno025', N'FIC-LGPD101', N'Bases legais do tratamento', 15),
    (N'aluno026', N'FIC-LGPD101', N'Direitos do titular', 18),
    (N'aluno026', N'FIC-LGPD101', N'Dado pessoal sensível', 25),
    (N'aluno027', N'FIC-LGPD101', N'Dado pessoal sensível', 21),
    (N'aluno027', N'FIC-LGPD101', N'Papel do encarregado de dados', 28),
    (N'aluno027', N'FIC-LGPD101', N'Incidentes de segurança', 5),
    (N'aluno029', N'FIC-LGPD101', N'Incidentes de segurança', 27),
    (N'aluno030', N'FIC-LGPD101', N'Bases legais do tratamento', 0),
    (N'aluno030', N'FIC-LGPD101', N'Direitos do titular', 7),
    (N'aluno031', N'FIC-ALG101', N'Funções e parâmetros', 3),
    (N'aluno031', N'FIC-ALG101', N'Listas e vetores', 10),
    (N'aluno031', N'FIC-ALG101', N'Recursão', 17),
    (N'aluno033', N'FIC-ALG101', N'Recursão', 9),
    (N'aluno034', N'FIC-ALG101', N'Busca binária', 12),
    (N'aluno034', N'FIC-ALG101', N'Laços de repetição', 19),
    (N'aluno035', N'FIC-ALG101', N'Laços de repetição', 15),
    (N'aluno035', N'FIC-ALG101', N'Funções e parâmetros', 22),
    (N'aluno035', N'FIC-ALG101', N'Listas e vetores', 29),
    (N'aluno037', N'FIC-ALG101', N'Listas e vetores', 21),
    (N'aluno038', N'FIC-ALG101', N'Recursão', 24),
    (N'aluno038', N'FIC-ALG101', N'Busca binária', 1),
    (N'aluno039', N'FIC-ALG101', N'Busca binária', 27),
    (N'aluno039', N'FIC-ALG101', N'Laços de repetição', 4),
    (N'aluno039', N'FIC-ALG101', N'Funções e parâmetros', 11),
    (N'aluno041', N'FIC-ALG101', N'Funções e parâmetros', 3),
    (N'aluno042', N'FIC-ALG101', N'Listas e vetores', 6),
    (N'aluno042', N'FIC-ALG101', N'Recursão', 13),
    (N'aluno043', N'FIC-ALG101', N'Recursão', 9),
    (N'aluno043', N'FIC-ALG101', N'Busca binária', 16),
    (N'aluno043', N'FIC-ALG101', N'Laços de repetição', 23),
    (N'aluno045', N'FIC-ALG101', N'Laços de repetição', 15),
    (N'aluno046', N'FIC-ALG101', N'Funções e parâmetros', 18),
    (N'aluno046', N'FIC-ALG101', N'Listas e vetores', 25),
    (N'aluno047', N'FIC-ALG101', N'Listas e vetores', 21),
    (N'aluno047', N'FIC-ALG101', N'Recursão', 28),
    (N'aluno047', N'FIC-ALG101', N'Busca binária', 5),
    (N'aluno049', N'FIC-ALG101', N'Busca binária', 27),
    (N'aluno050', N'FIC-ALG101', N'Laços de repetição', 0),
    (N'aluno050', N'FIC-ALG101', N'Funções e parâmetros', 7),
    (N'aluno051', N'FIC-ALG101', N'Funções e parâmetros', 3),
    (N'aluno051', N'FIC-ALG101', N'Listas e vetores', 10),
    (N'aluno051', N'FIC-ALG101', N'Recursão', 17),
    (N'aluno053', N'FIC-ALG101', N'Recursão', 9),
    (N'aluno054', N'FIC-ALG101', N'Busca binária', 12),
    (N'aluno054', N'FIC-ALG101', N'Laços de repetição', 19),
    (N'aluno055', N'FIC-ALG101', N'Laços de repetição', 15),
    (N'aluno055', N'FIC-ALG101', N'Funções e parâmetros', 22),
    (N'aluno055', N'FIC-ALG101', N'Listas e vetores', 29),
    (N'aluno057', N'FIC-ALG101', N'Listas e vetores', 21),
    (N'aluno058', N'FIC-ALG101', N'Recursão', 24),
    (N'aluno058', N'FIC-ALG101', N'Busca binária', 1),
    (N'aluno059', N'FIC-ALG101', N'Busca binária', 27),
    (N'aluno059', N'FIC-ALG101', N'Laços de repetição', 4),
    (N'aluno059', N'FIC-ALG101', N'Funções e parâmetros', 11),
    (N'aluno061', N'FIC-EST101', N'Desvio padrão', 3),
    (N'aluno062', N'FIC-EST101', N'Distribuição normal', 6),
    (N'aluno062', N'FIC-EST101', N'Intervalo de confiança', 13),
    (N'aluno063', N'FIC-EST101', N'Intervalo de confiança', 9),
    (N'aluno063', N'FIC-EST101', N'Correlação', 16),
    (N'aluno063', N'FIC-EST101', N'Média, mediana e moda', 23),
    (N'aluno065', N'FIC-EST101', N'Média, mediana e moda', 15),
    (N'aluno066', N'FIC-EST101', N'Desvio padrão', 18),
    (N'aluno066', N'FIC-EST101', N'Distribuição normal', 25),
    (N'aluno067', N'FIC-EST101', N'Distribuição normal', 21),
    (N'aluno067', N'FIC-EST101', N'Intervalo de confiança', 28),
    (N'aluno067', N'FIC-EST101', N'Correlação', 5),
    (N'aluno069', N'FIC-EST101', N'Correlação', 27),
    (N'aluno070', N'FIC-EST101', N'Média, mediana e moda', 0),
    (N'aluno070', N'FIC-EST101', N'Desvio padrão', 7),
    (N'aluno071', N'FIC-EST101', N'Desvio padrão', 3),
    (N'aluno071', N'FIC-EST101', N'Distribuição normal', 10),
    (N'aluno071', N'FIC-EST101', N'Intervalo de confiança', 17),
    (N'aluno073', N'FIC-EST101', N'Intervalo de confiança', 9),
    (N'aluno074', N'FIC-EST101', N'Correlação', 12),
    (N'aluno074', N'FIC-EST101', N'Média, mediana e moda', 19),
    (N'aluno075', N'FIC-EST101', N'Média, mediana e moda', 15),
    (N'aluno075', N'FIC-EST101', N'Desvio padrão', 22),
    (N'aluno075', N'FIC-EST101', N'Distribuição normal', 29),
    (N'aluno077', N'FIC-EST101', N'Distribuição normal', 21),
    (N'aluno078', N'FIC-EST101', N'Intervalo de confiança', 24),
    (N'aluno078', N'FIC-EST101', N'Correlação', 1),
    (N'aluno079', N'FIC-EST101', N'Correlação', 27),
    (N'aluno079', N'FIC-EST101', N'Média, mediana e moda', 4),
    (N'aluno079', N'FIC-EST101', N'Desvio padrão', 11),
    (N'aluno081', N'FIC-EST101', N'Desvio padrão', 3),
    (N'aluno082', N'FIC-EST101', N'Distribuição normal', 6),
    (N'aluno082', N'FIC-EST101', N'Intervalo de confiança', 13),
    (N'aluno083', N'FIC-EST101', N'Intervalo de confiança', 9),
    (N'aluno083', N'FIC-EST101', N'Correlação', 16),
    (N'aluno083', N'FIC-EST101', N'Média, mediana e moda', 23),
    (N'aluno085', N'FIC-EST101', N'Média, mediana e moda', 15),
    (N'aluno086', N'FIC-EST101', N'Desvio padrão', 18),
    (N'aluno086', N'FIC-EST101', N'Distribuição normal', 25),
    (N'aluno087', N'FIC-EST101', N'Distribuição normal', 21),
    (N'aluno087', N'FIC-EST101', N'Intervalo de confiança', 28),
    (N'aluno087', N'FIC-EST101', N'Correlação', 5),
    (N'aluno089', N'FIC-EST101', N'Correlação', 27),
    (N'aluno090', N'FIC-EST101', N'Média, mediana e moda', 0),
    (N'aluno090', N'FIC-EST101', N'Desvio padrão', 7);

INSERT INTO chat_conversation (student_id, subject_id, title, created_at,
    updated_at)
SELECT u.id, s.id, c.title, DATEADD(DAY, -c.dias, @agora),
    DATEADD(HOUR, 1, DATEADD(DAY, -c.dias, @agora))
FROM #conversas c
JOIN accounts_user u ON u.username = c.username
JOIN materials_subject s ON s.code = c.code;

-- 9. Rastro de acesso às conversas (LGPD): cada professor abriu as 3
--    conversas mais recentes da sua matéria; a coordenação abriu 2
INSERT INTO chat_conversationaccesslog (conversation_id, viewer_id,
    viewed_at)
SELECT c.id, prof.id, DATEADD(HOUR, 2, c.updated_at)
FROM (
    SELECT conv.id, conv.subject_id, conv.updated_at,
        ROW_NUMBER() OVER (PARTITION BY conv.subject_id
                           ORDER BY conv.updated_at DESC, conv.id) AS ordem
    FROM chat_conversation conv
    JOIN materials_subject s ON s.id = conv.subject_id
    WHERE s.code LIKE N'FIC-%'
) c
JOIN materials_subject s ON s.id = c.subject_id
JOIN #materias mt ON mt.code = s.code
JOIN accounts_user prof ON prof.username = mt.professor
WHERE c.ordem <= 3;

INSERT INTO chat_conversationaccesslog (conversation_id, viewer_id,
    viewed_at)
SELECT TOP 2 conv.id, coord.id, DATEADD(HOUR, 3, conv.updated_at)
FROM chat_conversation conv
JOIN materials_subject s ON s.id = conv.subject_id
JOIN accounts_user coord ON coord.username = N'coord.marina'
WHERE s.code LIKE N'FIC-%'
ORDER BY conv.updated_at DESC, conv.id;

COMMIT TRANSACTION;

DROP TABLE #pessoas, #materias, #materiais, #orientacoes, #conversas;

-- Resumo do que foi carregado
SELECT N'usuários' AS item, COUNT(*) AS total FROM accounts_user
    WHERE email LIKE N'%@exemplo.test'
UNION ALL SELECT N'aceites', COUNT(*) FROM accounts_consent c
    JOIN accounts_user u ON u.id = c.user_id
    WHERE u.email LIKE N'%@exemplo.test'
UNION ALL SELECT N'matérias', COUNT(*) FROM materials_subject
    WHERE code LIKE N'FIC-%'
UNION ALL SELECT N'turmas', COUNT(*) FROM materials_classroom c
    JOIN materials_subject s ON s.id = c.subject_id WHERE s.code LIKE N'FIC-%'
UNION ALL SELECT N'matrículas', COUNT(*) FROM materials_enrollment e
    JOIN materials_classroom c ON c.id = e.classroom_id
    JOIN materials_subject s ON s.id = c.subject_id WHERE s.code LIKE N'FIC-%'
UNION ALL SELECT N'materiais', COUNT(*) FROM materials_material m
    JOIN materials_subject s ON s.id = m.subject_id WHERE s.code LIKE N'FIC-%'
UNION ALL SELECT N'conversas', COUNT(*) FROM chat_conversation c
    JOIN materials_subject s ON s.id = c.subject_id WHERE s.code LIKE N'FIC-%'
UNION ALL SELECT N'acessos a conversas', COUNT(*)
    FROM chat_conversationaccesslog l
    JOIN chat_conversation c ON c.id = l.conversation_id
    JOIN materials_subject s ON s.id = c.subject_id WHERE s.code LIKE N'FIC-%';
