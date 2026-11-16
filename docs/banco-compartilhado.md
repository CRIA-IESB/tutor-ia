# Banco compartilhado de desenvolvimento

> Banco SQL Server na Azure para o time trabalhar sobre os mesmos dados enquanto a reitoria não aprova o ambiente do IESB. É provisório: quando a TI entregar o servidor, as migrations rodam lá e este banco é apagado.
> Última atualização: 16/11/2026.

## Regras

1. **Só dados fictícios.** Nada de nome, matrícula, e-mail ou conversa de aluno de verdade (LGPD e termo com o IESB).
2. **Só o GitHub Actions muda o esquema.** Depois que o CI passa na `main`, o workflow [banco-compartilhado.yml](../.github/workflows/banco-compartilhado.yml) aplica as migrations. Ninguém roda `migrate` de casa neste banco; o usuário de cada pessoa nem tem permissão para isso.
3. **Cada pessoa usa o seu usuário.** Nada de compartilhar a senha do administrador.
4. **Desconecte ao terminar.** O plano gratuito dá 100 mil vCore-segundos por mês (cerca de 55 horas de banco ligado com 0,5 vCore). Conexão aberta impede o banco de pausar e gasta a cota. Se a cota acabar, o banco pausa até o mês seguinte, sem cobrança.

O desenvolvimento do dia a dia continua no SQL Server local do `docker compose`.

## Por que SQL Server na Azure

- É o mesmo banco da TI do IESB (SQL Server 2016) e do ambiente local. O banco é configurado com compatibilidade 130, então recusa o que a versão 2016 não tem.
- O código não muda: o Django já usa o `mssql-django`.
- O [plano gratuito do Azure SQL](https://learn.microsoft.com/azure/azure-sql/database/free-offer) não expira: 32 GB de dados, até 10 bancos por assinatura e pausa automática quando a cota do mês acaba. Não tem SLA, o que basta para desenvolvimento.

## 1. Criar o banco (uma vez, quem administra)

Use a conta institucional (`@iesb.edu.br`), como pede o termo com o IESB.

No [portal da Azure](https://portal.azure.com):

1. **Azure SQL > Criar > Banco de dados SQL**. Aceite a oferta gratuita no aviso do topo ("Aplicar oferta").
2. **Grupo de recursos:** novo, `Tutor-IESB`.
3. **Banco:** `tutor_iesb`.
4. **Servidor:** novo, `tutoriesb`, região **Brazil South**, autenticação **SQL e Microsoft Entra** (o Django e o time entram pelo login SQL). Guarde o login e a senha de administrador no cofre de senhas do time, não no repositório.
5. **Quando o limite gratuito acabar:** "Pausar automaticamente o banco até o próximo mês". Não escolha continuar com cobrança: segundo a documentação, essa escolha não tem volta.
6. **Rede:** ponto de extremidade público; "Permitir serviços do Azure" **desligado**; "Adicionar o IP do cliente atual" **ligado**. TLS mínimo 1.2.

## 2. Ajustar o banco e criar os usuários

No portal, abra o banco `tutor_iesb` > **Editor de consultas**, entre com o administrador e rode:

```sql
-- Mesmo nível do ambiente local e da TI (SQL Server 2016)
ALTER DATABASE tutor_iesb SET COMPATIBILITY_LEVEL = 130;

-- Usuário do GitHub Actions: o único que cria e altera tabelas
CREATE USER tutor_migracoes WITH PASSWORD = '<senha longa>';
ALTER ROLE db_owner ADD MEMBER tutor_migracoes;

-- Um por pessoa do time: lê e grava dados, mas não muda o esquema
CREATE USER <nome> WITH PASSWORD = '<senha longa>';
ALTER ROLE db_datareader ADD MEMBER <nome>;
ALTER ROLE db_datawriter ADD MEMBER <nome>;
```

Passe a senha de cada pessoa por um canal privado, nunca por grupo nem por commit.

## 3. Ligar ao GitHub

O workflow entra na Azure sem senha guardada (OIDC), só para abrir e fechar o firewall durante a execução. Com o [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) logado (`az login`):

```bash
# Aplicativo que representa o GitHub Actions na Azure
APP_ID=$(az ad app create --display-name tutor-ia-github --query appId -o tsv)
SP_ID=$(az ad sp create --id "$APP_ID" --query id -o tsv)

# Confia só no ambiente banco-dev deste repositório
az ad app federated-credential create --id "$APP_ID" --parameters '{
  "name": "tutor-ia-banco-dev",
  "issuer": "https://token.actions.githubusercontent.com",
  "subject": "repo:CRIA-IESB@340821395/tutor-ia@1444241667:environment:banco-dev",
  "audiences": ["api://AzureADTokenExchange"]
}'

# Permissão só para mexer no firewall deste servidor
SERVIDOR_ID=$(az sql server show -g Tutor-IESB -n tutoriesb --query id -o tsv)
az role assignment create --assignee-object-id "$SP_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "SQL Server Contributor" --scope "$SERVIDOR_ID"
```

O `subject` leva os números fixos da organização (`340821395`) e do repositório (`1444241667`), que é como o GitHub se identifica. Com só os nomes (`repo:CRIA-IESB/tutor-ia:...`), o login falha com o erro `AADSTS700213`. Para conferir o valor certo, veja a linha "subject claim" no passo "Entrar na Azure" de uma execução do workflow.

Se a conta não puder criar aplicativos no diretório do IESB, peça à TI. É a única parte que pode depender deles.

Depois, crie o ambiente `banco-dev` no GitHub e preencha as variáveis e o segredo:

```bash
gh api -X PUT repos/CRIA-IESB/tutor-ia/environments/banco-dev
gh variable set AZURE_CLIENT_ID       --env banco-dev --body "$APP_ID"
gh variable set AZURE_TENANT_ID       --env banco-dev --body "$(az account show --query tenantId -o tsv)"
gh variable set AZURE_SUBSCRIPTION_ID --env banco-dev --body "$(az account show --query id -o tsv)"
gh variable set AZURE_RESOURCE_GROUP  --env banco-dev --body Tutor-IESB
gh variable set AZURE_SQL_SERVER      --env banco-dev --body tutoriesb
gh variable set DB_NAME               --env banco-dev --body tutor_iesb
gh variable set DB_USER               --env banco-dev --body tutor_migracoes
gh secret set DB_PASSWORD             --env banco-dev   # pede a senha sem mostrar
```

Teste na aba **Actions > Banco compartilhado > Run workflow**. A primeira execução cria todas as tabelas.

## 4. Como o time acessa

Quem administra cria os usuários do time, libera os IPs e carrega os dados fictícios com os scripts de [docker/sqlserver/dados-ficticios](../docker/sqlserver/dados-ficticios/README.md).

1. Mande seu IP público (veja em https://ifconfig.me) a quem administra. Ele roda o `04_firewall_do_time.sql` ou adiciona o IP em **Servidor SQL > Rede > Regras de firewall**. Se o IP mudar, peça de novo.
2. Para ver e editar dados, use um cliente SQL: o DBeaver, a extensão SQL Server (mssql) do VS Code ou o SSMS no Windows. Servidor `tutoriesb.database.windows.net`, banco `tutor_iesb`, autenticação SQL com o seu usuário. Feche a conexão ao terminar.
3. Para rodar o backend local contra o banco compartilhado, descomente o bloco `DB_*` do `.env` (ver [.env.example](../.env.example)) e suba com `docker compose up -d`. Ao terminar, rode `docker compose stop backend worker` e comente o bloco de novo.

Se a primeira conexão do dia falhar, espere um minuto e tente de novo: o banco estava pausado e está voltando.

## Quando a TI liberar o ambiente

1. Apontar o workflow (ou o pipeline do GitLab, se for o caso) para o servidor da TI.
2. Rodar as migrations lá. Como os dados são fictícios, não há o que migrar.
3. Apagar o grupo de recursos `Tutor-IESB`, o aplicativo `tutor-ia-github` e o ambiente `banco-dev` do GitHub.
