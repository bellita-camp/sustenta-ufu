import hashlib
import html as html_lib
import os
import re
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from supabase import Client, create_client

from calendario import render_calendario
from comum import (
    LIMITE_DIAS_ALERTA,
    calcular_alertas,
    calcular_resumo,
    formatar_data,
    formatar_moeda,
    para_data,
)
from liv import render_liv

st.set_page_config(
    page_title="Sustenta UFU | Gestão & Impacto", page_icon="🌱", layout="wide"
)

# Senha única usada por toda a diretoria. Para trocar, atualize também o
# hash dentro da função cadastrar_usuario em supabase/schema.sql.
SENHA_MESTRA_PADRAO = "Sustenta2026!"

st.markdown(
    """
<style>
    div[data-testid="stMetric"] {
        background-color: #132119;
        border: 1px solid #1F3A2B;
        padding: 18px;
        border-radius: 14px;
    }
    div[data-testid="stForm"] {
        background-color: #132119;
        border: 1px solid #1F3A2B;
        border-radius: 14px;
        padding: 20px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #1F3A2B;
    }
    .card-item {
        background-color: #132119;
        border-left: 5px solid #10B981;
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 12px;
        border: 1px solid #1F3A2B;
    }
    .badge {
        background-color: #064E3B;
        color: #6EE7B7;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: bold;
    }
    .badge-atraso { background-color: #7F1D1D; color: #FECACA; }
    .badge-hoje { background-color: #78350F; color: #FDE68A; }
    .badge-ok { background-color: #064E3B; color: #6EE7B7; }

    .alerta {
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
        border: 1px solid #1F3A2B;
        background: #132119;
        border-left-width: 5px;
    }
    .alerta h4 { margin: 0 0 6px 0; font-size: 16px; }
    .alerta p { margin: 0; color: #A7F3D0; font-size: 13px; }
    .alerta .tag {
        display: inline-block;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: .5px;
        text-transform: uppercase;
        padding: 2px 8px;
        border-radius: 999px;
        margin-bottom: 7px;
    }
    .alerta-alta { border-left-color: #EF4444; }
    .alerta-alta .tag { background: #7F1D1D; color: #FECACA; }
    .alerta-media { border-left-color: #F59E0B; }
    .alerta-media .tag { background: #78350F; color: #FDE68A; }
    .alerta-baixa { border-left-color: #38BDF8; }
    .alerta-baixa .tag { background: #0C4A6E; color: #BAE6FD; }
    .alerta-sucesso { border-left-color: #10B981; }
    .alerta-sucesso .tag { background: #064E3B; color: #6EE7B7; }
    .alerta-vazio {
        background: #0F2A1D;
        border: 1px solid #10B98155;
        border-radius: 12px;
        padding: 18px;
        color: #A7F3D0;
    }
    .liv-status {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 12px;
        color: #6EE7B7;
        background: #064E3B;
        border-radius: 999px;
        padding: 4px 10px;
    }
</style>
""",
    unsafe_allow_html=True,
)


def get_secret(nome: str) -> str:
    """Lê de .streamlit/secrets.toml (local) ou de variáveis de ambiente (deploy)."""
    try:
        return st.secrets[nome]
    except Exception:
        return os.environ.get(nome, "")


@st.cache_resource
def init_connection() -> Client:
    return create_client(get_secret("SUPABASE_URL"), get_secret("SUPABASE_KEY"))


supabase = init_connection()


def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode()).hexdigest()


def email_valido(email: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email or ""))


def entrar(email: str, nome: str, admin: bool = False, senha_hash: str = "") -> None:
    st.session_state.logado = True
    st.session_state.usuario_nome = nome
    st.session_state.usuario_email = email
    st.session_state.usuario_admin = bool(admin)
    st.session_state.usuario_hash = senha_hash
    st.session_state.pop("liv_historico", None)
    st.rerun()


if "logado" not in st.session_state:
    st.session_state.logado = False
    st.session_state.usuario_nome = ""
    st.session_state.usuario_email = ""
if "usuario_admin" not in st.session_state:
    st.session_state.usuario_admin = False
if "usuario_hash" not in st.session_state:
    st.session_state.usuario_hash = ""


def tela_autenticacao():
    # Valores preparados por uma ação anterior (antes dos widgets existirem).
    if "pending_login_email" in st.session_state:
        st.session_state.login_email = st.session_state.pop("pending_login_email")
    if st.session_state.pop("forcar_tab_login", False):
        st.session_state["auth_tab_default"] = "Entrar"
        st.session_state["auth_version"] = (
            st.session_state.get("auth_version", 0) + 1
        )

    _, col2, _ = st.columns([1, 1.4, 1])
    with col2:
        st.markdown("## 🌱 Sustenta — Empresa Júnior UFU")
        st.caption(
            "Cada pessoa usa o **próprio e-mail** com a **senha mestre da diretoria**. "
            "Primeiro acesso? Crie seu cadastro na aba ao lado."
        )

        if st.session_state.get("flash_auth"):
            st.success(st.session_state.pop("flash_auth"))

        master_senha = SENHA_MESTRA_PADRAO

        aba_entrar, aba_cadastro = st.tabs(
            ["Entrar", "Criar cadastro"],
            key=f"tabs_auth_{st.session_state.get('auth_version', 0)}",
            default=st.session_state.get("auth_tab_default", "Entrar"),
        )

        with aba_entrar:
            with st.form("form_login"):
                email = st.text_input(
                    "E-mail",
                    key="login_email",
                    placeholder="seu.email@ufu.br",
                )
                senha = st.text_input("Senha", type="password", key="login_senha")

                if st.form_submit_button("Entrar", use_container_width=True):
                    email_limpo = email.strip().lower()

                    if not email_valido(email_limpo):
                        st.error(
                            "Informe um e-mail válido, por exemplo: nome@ufu.br."
                        )
                    elif not senha:
                        st.error("Informe sua senha.")
                    else:
                        senha_hash = hash_senha(senha)

                        # Acesso de emergência da diretoria (opcional, via secrets).
                        master_email = (get_secret("MASTER_EMAIL") or "").strip().lower()
                        if (
                            master_email
                            and email_limpo == master_email
                            and senha == master_senha
                        ):
                            entrar(
                                email_limpo,
                                get_secret("MASTER_NOME") or "Diretoria",
                                admin=True,
                                senha_hash=senha_hash,
                            )

                        try:
                            res = supabase.rpc(
                                "autenticar",
                                {
                                    "p_email": email_limpo,
                                    "p_senha_hash": senha_hash,
                                },
                            ).execute()
                            if res.data:
                                usuario = res.data[0]
                                if usuario.get("aprovado"):
                                    entrar(
                                        email_limpo,
                                        usuario["nome"],
                                        admin=bool(usuario.get("admin")),
                                        senha_hash=senha_hash,
                                    )
                                else:
                                    st.warning(
                                        "Seu cadastro foi criado, mas ainda está "
                                        "**aguardando a aprovação** de um administrador."
                                    )
                            else:
                                st.error(
                                    "E-mail ou senha incorretos. Se ainda não tem "
                                    "cadastro, crie seu acesso na aba **Criar cadastro**."
                                )
                        except Exception:
                            st.error(
                                "Não foi possível entrar agora. Verifique a conexão "
                                "e tente novamente."
                            )

        with aba_cadastro:
            st.markdown(
                "Crie seu acesso individual. O cadastro fica **pendente** até "
                "a aprovação de um administrador."
            )
            with st.form("form_cadastro", clear_on_submit=True):
                nome = st.text_input("Nome completo *", placeholder="Seu nome")
                email_novo = st.text_input(
                    "E-mail individual *", placeholder="seu.email@ufu.br"
                )
                senha_mestre = st.text_input(
                    "Senha mestre *", type="password"
                )

                if st.form_submit_button("Criar cadastro", use_container_width=True):
                    nome_limpo = nome.strip()
                    email_novo_limpo = email_novo.strip().lower()

                    if len(nome_limpo) < 2:
                        st.error("Informe seu nome completo.")
                    elif not email_valido(email_novo_limpo):
                        st.error(
                            "Informe um e-mail válido, por exemplo: nome@ufu.br."
                        )
                    elif senha_mestre != master_senha:
                        st.error("Senha mestre incorreta.")
                    else:
                        try:
                            supabase.rpc(
                                "cadastrar_usuario",
                                {
                                    "p_nome": nome_limpo,
                                    "p_email": email_novo_limpo,
                                    "p_senha_hash": hash_senha(senha_mestre),
                                },
                            ).execute()
                            st.session_state.flash_auth = (
                                f"Cadastro de **{nome_limpo}** enviado! "
                                "Aguarde a aprovação de um administrador para entrar."
                            )
                            st.session_state.pending_login_email = email_novo_limpo
                            st.session_state.forcar_tab_login = True
                            st.rerun()
                        except Exception as exc:
                            mensagem = str(exc).lower()
                            if (
                                "cadastrado" in mensagem
                                and ("já" in mensagem or "ja" in mensagem)
                            ) or "duplicate" in mensagem:
                                st.error(
                                    "Este e-mail já está cadastrado. "
                                    "Use a aba **Entrar**."
                                )
                            elif (
                                "could not find the function" in mensagem
                                or "pgrst202" in mensagem
                                or "schema cache" in mensagem
                                or "permission denied" in mensagem
                            ):
                                st.error(
                                    "O cadastro ainda não está ativo no banco. "
                                    "Execute o bloco **Cadastro** do arquivo "
                                    "`supabase/schema.sql` no SQL Editor do Supabase "
                                    "e tente novamente."
                                )
                            else:
                                st.error(f"Não foi possível concluir o cadastro: {exc}")


def carregar_dados():
    erro = ""
    try:
        demandas_data = (
            supabase.table("demandas").select("*").order("prazo").execute().data
        )
        fin_data = (
            supabase.table("financeiro")
            .select("*")
            .order("data_registro")
            .execute()
            .data
        )
    except Exception as exc:
        demandas_data, fin_data = [], []
        erro = str(exc)

    df_demandas = pd.DataFrame(demandas_data) if demandas_data else pd.DataFrame()
    df_fin = pd.DataFrame(fin_data) if fin_data else pd.DataFrame()
    return df_demandas, df_fin, erro


def _status_prazo(item: dict) -> tuple[str, str]:
    if item["categoria"] == "Concluída":
        return "Concluída", "badge-ok"
    dias = item["dias"]
    if dias is None:
        return "Sem prazo", "badge"
    if dias < 0:
        return f"Atrasada há {abs(dias)}d", "badge-atraso"
    if dias == 0:
        return "Vence hoje", "badge-hoje"
    if dias <= LIMITE_DIAS_ALERTA:
        return f"Vence em {dias}d", "badge-hoje"
    return f"em {dias}d", "badge"


def _card_alerta(alerta: dict) -> str:
    return f"""
    <div class="alerta alerta-{alerta['severidade']}">
        <span class="tag">{alerta['icone']} {html_lib.escape(alerta['tipo'])}</span>
        <h4>{html_lib.escape(alerta['titulo'])}</h4>
        <p>{html_lib.escape(alerta['mensagem'])}</p>
    </div>"""


def render_equipe():
    st.title("👥 Equipe & Aprovações")
    st.caption(
        "Novos cadastros entram como pendentes. Aprove apenas pessoas da equipe "
        "Sustenta. A aprovação libera o acesso ao dashboard."
    )

    token = (get_secret("ADMIN_TOKEN") or "").strip()
    if not token:
        st.error(
            "O token de administrador não está configurado. Defina a variável "
            "`ADMIN_TOKEN` no Render (ou no secrets.toml local)."
        )
        return

    try:
        resposta = supabase.rpc("listar_usuarios", {"p_token": token}).execute()
        usuarios = resposta.data or []
    except Exception as exc:
        st.error(f"Não foi possível carregar a equipe: {exc}")
        return

    pendentes = [u for u in usuarios if not u.get("aprovado")]
    aprovados = [u for u in usuarios if u.get("aprovado")]

    c1, c2, c3 = st.columns(3)
    c1.metric("⏳ Aguardando aprovação", len(pendentes))
    c2.metric("✅ Equipe aprovada", len(aprovados))
    c3.metric(
        "👑 Administradores",
        sum(1 for u in usuarios if u.get("admin")),
    )

    st.markdown("### ⏳ Cadastros pendentes")
    if not pendentes:
        st.success("Nenhum cadastro pendente no momento. 🌿")
    else:
        for usuario in pendentes:
            with st.container(border=True):
                info, aprovar, recusar = st.columns([4, 1, 1])
                with info:
                    st.markdown(
                        f"**{html_lib.escape(usuario['nome'])}**  \n"
                        f"✉️ {html_lib.escape(usuario['email'])}  \n"
                        f"📅 Solicitado em {formatar_data(usuario.get('criado_em'))}"
                    )
                if aprovar.button(
                    "✔ Aprovar",
                    key=f"aprovar_{usuario['id']}",
                    use_container_width=True,
                ):
                    try:
                        supabase.rpc(
                            "aprovar_usuario",
                            {"p_token": token, "p_usuario_id": usuario["id"]},
                        ).execute()
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao aprovar: {exc}")
                if recusar.button(
                    "🗑️ Recusar",
                    key=f"recusar_{usuario['id']}",
                    use_container_width=True,
                ):
                    try:
                        supabase.rpc(
                            "excluir_usuario",
                            {"p_token": token, "p_usuario_id": usuario["id"]},
                        ).execute()
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao recusar: {exc}")

    st.markdown("### ✅ Equipe com acesso")
    if not aprovados:
        st.caption("Nenhum usuário aprovado ainda.")
    else:
        for usuario in aprovados:
            papel = "👑 Administrador" if usuario.get("admin") else "🌱 Equipe"
            classe = "badge-atraso" if usuario.get("admin") else "badge"
            st.markdown(
                f"""
                <div class="card-item">
                    <span class="badge {classe}">{papel}</span>
                    <h4 style="margin: 8px 0 4px 0;">{html_lib.escape(usuario['nome'])}</h4>
                    <p style="margin: 0; color: #A7F3D0;">✉️ {html_lib.escape(usuario['email'])}</p>
                </div>""",
                unsafe_allow_html=True,
            )


def dashboard_principal():
    df_demandas, df_fin, erro_dados = carregar_dados()
    resumo = calcular_resumo(df_demandas, df_fin)
    alertas = calcular_alertas(resumo)

    with st.sidebar:
        st.markdown("## 🌿 Sustenta UFU")
        st.caption(f"Olá, **{st.session_state.usuario_nome}**")
        if st.session_state.get("usuario_email"):
            st.caption(f"✉️ {st.session_state.usuario_email}")
        if st.session_state.usuario_admin:
            st.caption("👑 Administrador(a)")
        st.divider()

        opcoes_menu = [
            "📊 Visão Geral & Metas",
            "🔔 Notificações",
            "⏳ Demandas Pendentes",
            "✅ Demandas Concluídas",
            "🤝 Ideias & Parcerias",
            "💰 Gestão Financeira",
            "🤖 Liv — Assistente",
        ]
        if st.session_state.usuario_admin:
            opcoes_menu.append("👥 Equipe & Aprovações")

        menu = st.radio(
            "Navegação",
            opcoes_menu,
            key="menu_principal",
        )
        if alertas:
            st.warning(
                f"🔔 **{len(alertas)}** alerta(s) ativo(s). "
                "Veja na aba **Notificações**."
            )
        st.divider()
        if st.button("🔄 Atualizar dados", use_container_width=True):
            st.rerun()
        if st.button("🚪 Sair", use_container_width=True):
            st.session_state.logado = False
            st.session_state.usuario_nome = ""
            st.session_state.usuario_email = ""
            st.session_state.usuario_admin = False
            st.session_state.usuario_hash = ""
            st.session_state.pop("liv_historico", None)
            st.rerun()

    if erro_dados:
        with st.sidebar.expander("⚠️ Falha ao carregar dados"):
            st.caption(erro_dados)

    if menu == "📊 Visão Geral & Metas":
        st.title("Painel de Controle — Sustenta UFU")
        st.caption(
            f"Hoje é {formatar_data(resumo['hoje'])}. "
            "Acompanhe metas, prazos e o impacto da empresa júnior."
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("⏳ Pendentes", len(resumo["pendentes"]))
        c2.metric("✅ Concluídos", len(resumo["concluidas"]))
        c3.metric("🤝 Ideias & Parcerias", len(resumo["parcerias"]))
        c4.metric(
            "💵 Caixa Total",
            formatar_moeda(resumo["total_caixa"]),
            f"Média: {formatar_moeda(resumo['media'])}",
        )

        if resumo["atrasadas"]:
            st.error(
                f"🚨 **{len(resumo['atrasadas'])} demanda(s) atrasada(s).** "
                f"Mais urgente: {resumo['atrasadas'][0]['titulo']} "
                f"({formatar_data(resumo['atrasadas'][0]['prazo'])})."
            )
        elif resumo["vencendo"]:
            st.warning(
                f"⏰ **{len(resumo['vencendo'])} demanda(s) vencem em até "
                f"{LIMITE_DIAS_ALERTA} dias.** Confira a aba Notificações."
            )
        if resumo["meta_atingida"]:
            st.success(
                f"🎉 **Meta atingida!** Caixa de {formatar_moeda(resumo['total_caixa'])} "
                f"contra a meta de {formatar_moeda(resumo['meta'])}."
            )

        st.markdown("### 📅 Calendário interativo de prazos")
        st.caption(
            "Clique em um dia para ver as demandas e lançamentos. "
            "Use ‹ › para navegar entre os meses."
        )
        render_calendario(df_demandas, df_fin)

        st.markdown("### 📈 Desempenho Financeiro & Progresso da Meta")
        col_g1, col_g2 = st.columns([1.6, 1])

        with col_g1:
            if (
                not df_fin.empty
                and "descricao" in df_fin.columns
                and "valor" in df_fin.columns
            ):
                fig_bar = px.bar(
                    df_fin,
                    x="descricao",
                    y="valor",
                    title="Entradas vs. Média dos Valores",
                    color_discrete_sequence=["#10B981"],
                )
                fig_bar.add_hline(
                    y=resumo["media"],
                    line_dash="dash",
                    line_color="#A7F3D0",
                    annotation_text=f"Média: {formatar_moeda(resumo['media'])}",
                )
                fig_bar.update_layout(
                    paper_bgcolor="#132119",
                    plot_bgcolor="#132119",
                    font_color="#ECFDF5",
                )
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.info("Adicione valores em 'Gestão Financeira' para ver o gráfico.")

        with col_g2:
            fig_gauge = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=resumo["percentual"],
                    number={"suffix": "%"},
                    title={
                        "text": f"Meta: {formatar_moeda(resumo['meta'])}",
                        "font": {"size": 16},
                    },
                    gauge={
                        "axis": {"range": [0, 100]},
                        "bar": {"color": "#10B981"},
                        "bgcolor": "#0B130E",
                    },
                )
            )
            fig_gauge.update_layout(
                paper_bgcolor="#132119", font_color="#ECFDF5", height=350
            )
            st.plotly_chart(fig_gauge, use_container_width=True)

    elif menu == "🔔 Notificações":
        st.title("🔔 Notificações")
        st.caption(
            "Avisos automáticos de prazos vencidos, entregas próximas e metas "
            "atingidas. Os dados são recalculados a cada atualização."
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("🚨 Prazos vencidos", len(resumo["atrasadas"]))
        m2.metric(
            f"⏰ Vencendo em até {LIMITE_DIAS_ALERTA} dias", len(resumo["vencendo"])
        )
        m3.metric(
            "🎯 Meta",
            "Atingida" if resumo["meta_atingida"] else f"{resumo['percentual']:.0f}%",
        )
        if not resumo["meta_atingida"]:
            m3.caption(f"Faltam {formatar_moeda(resumo['falta'])} para a meta.")

        if alertas:
            filtro = st.radio(
                "Filtrar notificações",
                ["Todas", "Prazos", "Metas"],
                horizontal=True,
            )
            if filtro == "Prazos":
                exibidos = [a for a in alertas if a["tipo"] == "Prazo"]
            elif filtro == "Metas":
                exibidos = [a for a in alertas if a["tipo"] == "Meta"]
            else:
                exibidos = alertas

            st.markdown("")
            for alerta in exibidos:
                st.markdown(_card_alerta(alerta), unsafe_allow_html=True)

            if not exibidos:
                st.info("Nenhuma notificação neste filtro.")
        else:
            st.markdown(
                '<div class="alerta-vazio">🌿 <b>Tudo em ordem!</b><br>'
                "Nenhum prazo vencendo e a meta ainda está em andamento. "
                "Novos avisos aparecerão aqui automaticamente.</div>",
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("#### ⏭️ Próximos prazos")
        if resumo["proximas"]:
            for item in resumo["proximas"][:8]:
                st.markdown(
                    _card_alerta(
                        {
                            "tipo": item["categoria"],
                            "severidade": "alta"
                            if (item["dias"] or 0) < 0
                            else "media"
                            if (item["dias"] or 99) <= 3
                            else "baixa",
                            "icone": "📌",
                            "titulo": item["titulo"] or "Demanda",
                            "mensagem": (
                                f"{formatar_data(item['prazo'])} • "
                                f"{item['responsavel'] or 'sem responsável'}"
                            ),
                        }
                    ),
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Nenhuma demanda em aberto com prazo cadastrado.")

    elif menu in [
        "⏳ Demandas Pendentes",
        "✅ Demandas Concluídas",
        "🤝 Ideias & Parcerias",
    ]:
        mapa = {
            "⏳ Demandas Pendentes": "Pendente",
            "✅ Demandas Concluídas": "Concluída",
            "🤝 Ideias & Parcerias": "Ideia/Parceria",
        }
        cat = mapa[menu]
        st.title(menu)

        with st.form(f"form_{cat}"):
            col_a, col_b = st.columns([2, 1])
            titulo = col_a.text_input("Título / Empresa Parceira *")
            responsavel = col_b.text_input(
                "Nome do Usuário *", value=st.session_state.usuario_nome
            )
            col_c, col_d = st.columns([2, 1])
            descricao = col_c.text_input("Detalhes")
            prazo = col_d.date_input("Prazo *", min_value=date(2025, 1, 1))

            if st.form_submit_button("Salvar"):
                if not titulo.strip() or not responsavel.strip():
                    st.error("Preencha Título, Nome do Usuário e Prazo.")
                else:
                    try:
                        supabase.table("demandas").insert(
                            {
                                "categoria": cat,
                                "titulo": titulo.strip(),
                                "descricao": descricao.strip(),
                                "responsavel": responsavel.strip(),
                                "prazo": str(prazo),
                            }
                        ).execute()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao salvar: {e}")

        if not df_demandas.empty and "categoria" in df_demandas.columns:
            itens = df_demandas[df_demandas["categoria"] == cat]
            for _, row in itens.iterrows():
                prazo_item = para_data(row.get("prazo"))
                dias = (prazo_item - resumo["hoje"]).days if prazo_item else None
                item = {
                    "categoria": cat,
                    "prazo": prazo_item,
                    "dias": dias,
                }
                texto_prazo, classe_prazo = _status_prazo(item)

                c_card, c_btn = st.columns([4, 1.2])
                with c_card:
                    st.markdown(
                        f"""
                    <div class="card-item">
                        <span class="badge">{html_lib.escape(str(row.get('categoria', '')))}</span>
                        <span class="badge {classe_prazo}">{html_lib.escape(texto_prazo)}</span>
                        <h4 style="margin: 8px 0 4px 0;">{html_lib.escape(str(row.get('titulo', '')))}</h4>
                        <p style="margin: 0 0 8px 0; color: #A7F3D0;">{html_lib.escape(str(row.get('descricao', '') or ''))}</p>
                        <small style="color: #6EE7B7;">👤 <b>{html_lib.escape(str(row.get('responsavel', '')))}</b> | 📅 Prazo: <b>{formatar_data(prazo_item)}</b></small>
                    </div>""",
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if cat != "Concluída" and st.button(
                        "✔ Concluir", key=f"ok_{row['id']}"
                    ):
                        supabase.table("demandas").update(
                            {"categoria": "Concluída"}
                        ).eq("id", row["id"]).execute()
                        st.rerun()
                    if st.button("🗑️ Excluir", key=f"del_{row['id']}"):
                        supabase.table("demandas").delete().eq(
                            "id", row["id"]
                        ).execute()
                        st.rerun()

    elif menu == "💰 Gestão Financeira":
        st.title("💰 Metas e Lançamentos Financeiros")
        with st.form("form_fin"):
            c1, c2, c3 = st.columns(3)
            desc = c1.text_input("Origem / Projeto *")
            val = c2.number_input("Valor (R$) *", min_value=0.0, step=100.0)
            meta = c3.number_input(
                "Meta Mensal (R$) *", min_value=1.0, value=5000.0, step=500.0
            )
            if st.form_submit_button("Registrar"):
                if not desc.strip() or val <= 0:
                    st.error("Preencha a descrição e um valor maior que zero.")
                else:
                    try:
                        supabase.table("financeiro").insert(
                            {
                                "descricao": desc.strip(),
                                "valor": val,
                                "meta_mensal": meta,
                            }
                        ).execute()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao registrar: {e}")

        if not df_fin.empty:
            st.markdown("### 📋 Histórico de Lançamentos")
            for _, row in df_fin.iterrows():
                c_card, c_btn = st.columns([4, 1.2])
                with c_card:
                    st.markdown(
                        f"""
                    <div class="card-item">
                        <span class="badge">📅 {formatar_data(row.get('data_registro'))}</span>
                        <h4 style="margin: 8px 0 4px 0;">{html_lib.escape(str(row.get('descricao', '')))}</h4>
                        <p style="margin: 0; color: #A7F3D0;">
                            💵 Valor: <b>{formatar_moeda(row.get('valor', 0))}</b> |
                            🎯 Meta do Período: <b>{formatar_moeda(row.get('meta_mensal', 0))}</b>
                        </p>
                    </div>""",
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    st.write("")
                    if st.button("🗑️ Excluir", key=f"del_fin_{row['id']}"):
                        supabase.table("financeiro").delete().eq(
                            "id", row["id"]
                        ).execute()
                        st.rerun()

    elif menu == "🤖 Liv — Assistente":
        render_liv(resumo, st.session_state.usuario_nome)

    elif menu == "👥 Equipe & Aprovações" and st.session_state.usuario_admin:
        render_equipe()


if st.session_state.logado:
    dashboard_principal()
else:
    tela_autenticacao()
