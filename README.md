# Sustenta UFU — Dashboard de Gestão & Impacto

Dashboard em **Streamlit** para a empresa júnior Sustenta UFU, com dados no
**Supabase** e gráficos em **Plotly**.

## Funcionalidades

- Cadastro individual com **acesso imediato** + login com e-mail e senha mestre
- Interface na identidade da Sustenta (verde escuro, verde claro e branco), com ícones vetoriais
- Visão geral com totais, média financeira e meta mensal
- **Calendário interativo** de prazos na aba inicial
- **Notificações** de prazos vencidos/próximos e de meta atingida
- **Liv**, assistente virtual com avatar próprio, que responde sobre metas, prazos, demandas, equipe e horas
- Demandas pendentes, concluídas e ideias/parcerias (CRUD)
- Lançamentos financeiros e histórico (CRUD)
- **Banco de Horas** editável por projeto e membro, com resumo por projeto, por pessoa e tabela cruzada
- Horas acumuladas aparecem nos cards de demandas e podem ser consultadas na Liv

## Cadastro e acesso

A senha mestre padrão da diretoria é **`Sustenta2026!`**.

1. Na tela inicial, abra a aba **Criar cadastro**.
2. Informe nome completo, e-mail individual e a senha mestre.
3. O acesso é liberado na hora.
4. Entre na aba **Entrar** com o e-mail e a senha mestre.

A conta inicial de administradora é criada pelo SQL:

- **E-mail:** `isabella.felipe@ufu.br`
- **Senha:** a senha mestre

Ela continua como administradora para poder editar as horas de toda a equipe
no Banco de Horas. Não existe mais etapa de aprovação de cadastros.

O cadastro grava o usuário na tabela `usuarios` do Supabase por meio da função
`cadastrar_usuario`. Por isso, rode o SQL atualizado antes de usar o cadastro:

> **Supabase → SQL Editor → cole o conteúdo de
> [`supabase/schema.sql`](supabase/schema.sql) → Run.**

Se o banco já estava configurado antes, rode novamente o arquivo inteiro: ele
mantém as colunas de controle e atualiza as funções de login/cadastro.

O **Banco de Horas** usa a tabela `banco_horas` com as colunas `projeto` e
`demanda_id`. Se você já tinha criado a versão inicial da tabela, rode
novamente o arquivo: o bloco do Banco de Horas adiciona as novas colunas sem
apagar os lançamentos existentes.

Cada lançamento de horas escolhe um projeto cadastrado em **Demandas**. A
página do Banco de Horas mostra a planilha editável, o total por projeto, o
total por membro e uma tabela cruzada membro × projeto. As horas do mês também
aparecem nos cards de demandas.

Para trocar a senha mestra, ajuste `SENHA_MESTRA_PADRAO` em `app.py` **e** o hash
dentro de `cadastrar_usuario` no `schema.sql`.

## Rodar localmente

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Crie `.streamlit/secrets.toml` (não versionado):

```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_KEY = "sb_publishable_..."

# Opcional: acesso de emergência da diretoria
MASTER_EMAIL = "seu.email@ufu.br"
MASTER_NOME = "Seu Nome"
```

Depois:

```bash
streamlit run app.py
```

O app abre em `http://localhost:8501`.

## Deploy no Render

O arquivo [`render.yaml`](render.yaml) descreve o serviço. No Render:

1. **New → Blueprint** e conecte o repositório `bellita-camp/sustenta-ufu`.
2. Preencha as variáveis `SUPABASE_URL` e `SUPABASE_KEY`.
3. Após o deploy, adicione o domínio `dashboard.sustentaconsultoria.com` em
   **Settings → Custom Domains**.
4. No DNS da Hostinger, crie um `CNAME` com nome `dashboard` apontando para o
   alvo informado pelo Render.

Comando de start usado no Render:

```bash
streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
```

### Manter o site acordado

O plano `free` do Render adormece o serviço após cerca de 15 minutos sem
tráfego (a primeira visita depois disso leva ~20 s para acordar), e o plano
`free` do Supabase pausa projetos após 7 dias sem atividade. O workflow
[`.github/workflows/keep-alive.yml`](.github/workflows/keep-alive.yml) faz um
ping em `/_stcore/health` e uma consulta leve na API do Supabase a cada 5
minutos para manter os dois ativos.

- Para testar manualmente: **GitHub → Actions → Manter site acordado → Run workflow**.
- O GitHub pausa workflows agendados após 60 dias sem atividade no repositório;
  se isso acontecer, basta rodar o workflow manualmente ou fazer um novo commit.
- Alternativa mais robusta (e recomendada): um monitor externo gratuito como
  UptimeRobot ou cron-job.org apontando para
  `https://dashboard.sustentaconsultoria.com/_stcore/health` a cada 5 minutos,
  ou migrar o serviço do Render para um plano pago, que não adormece.

## Segurança

- `.streamlit/secrets.toml` e `venv/` estão no `.gitignore`.
- A tabela `usuarios` tem RLS habilitado e só é acessível pelas funções
  `autenticar` e `cadastrar_usuario` (`security definer`).
- Todo cadastro novo entra **liberado**; a proteção é a senha mestre.
- A senha mestra é compartilhada pela diretoria; para uma segurança ainda mais
  forte, migre o login para o **Supabase Auth** e use senhas individuais.
