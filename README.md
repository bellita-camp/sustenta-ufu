# Sustenta UFU — Dashboard de Gestão & Impacto

Dashboard em **Streamlit** para a empresa júnior Sustenta UFU, com dados no
**Supabase** e gráficos em **Plotly**.

## Funcionalidades

- Login de diretoria (Supabase + hash SHA-256)
- Visão geral com totais, média financeira e meta mensal
- Demandas pendentes, concluídas e ideias/parcerias (CRUD)
- Lançamentos financeiros e histórico (CRUD)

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
MASTER_SENHA = "uma-senha-forte"
MASTER_NOME = "Seu Nome"
```

Depois:

```bash
streamlit run app.py
```

O banco é criado com o SQL em [`supabase/schema.sql`](supabase/schema.sql).

## Deploy no Render

O arquivo [`render.yaml`](render.yaml) descreve o serviço. No Render:

1. **New → Blueprint** e conecte o repositório `bellita-camp/sustenta-ufu`.
2. Preencha as variáveis `SUPABASE_URL`, `SUPABASE_KEY`, `MASTER_EMAIL` e
   `MASTER_SENHA` (use **Environment Variables**, nunca commite).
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
- A tabela `usuarios` tem RLS habilitado e só é acessível pela função
  `autenticar` (`security definer`).
- Para produção madura, recomenda-se migrar o login para o **Supabase Auth**
  (hoje o hash SHA-256 é feito pela aplicação).
