# Sustenta UFU — Dashboard de Gestão & Impacto

Dashboard em **Streamlit** para a empresa júnior Sustenta UFU, com dados no
**Supabase** e gráficos em **Plotly**.

## Funcionalidades

- Cadastro individual + login com e-mail e senha (hash SHA-256 no Supabase)
- Visão geral com totais, média financeira e meta mensal
- **Calendário interativo** de prazos na aba inicial
- **Notificações** de prazos vencidos/próximos e de meta atingida
- **Liv**, assistente virtual que responde perguntas sobre metas e demandas
- Demandas pendentes, concluídas e ideias/parcerias (CRUD)
- Lançamentos financeiros e histórico (CRUD)

## Cadastro e acesso

A senha mestre padrão da diretoria é **`Sustenta2026!`**.

1. Na tela inicial, abra a aba **Criar cadastro**.
2. Informe nome completo, e-mail individual e a senha mestre.
3. Depois, entre na aba **Entrar** usando o e-mail cadastrado e a senha mestre.

O cadastro grava o usuário na tabela `usuarios` do Supabase por meio da função
`cadastrar_usuario`. Por isso, rode o SQL atualizado antes de usar o cadastro:

> **Supabase → SQL Editor → cole o conteúdo de
> [`supabase/schema.sql`](supabase/schema.sql) → Run.**

Se o banco já estava configurado antes, basta rodar novamente o bloco
**Cadastro** do arquivo (a função `cadastrar_usuario`).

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

## Segurança

- `.streamlit/secrets.toml` e `venv/` estão no `.gitignore`.
- A tabela `usuarios` tem RLS habilitado e só é acessível pelas funções
  `autenticar` e `cadastrar_usuario` (`security definer`).
- A senha mestra é compartilhada pela diretoria; para uma segurança mais forte,
  migre o login para o **Supabase Auth** e use senhas individuais.
