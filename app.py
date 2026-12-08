import hashlib
import html as html_lib
import os
import re
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from supabase import Client, create_client

import ui
from banco_horas import formatar_horas, render_banco_horas
from calendario import render_calendario
from comum import (
    LIMITE_DIAS_ALERTA,
    calcular_alertas,
    calcular_resumo,
    formatar_data,
    formatar_moeda,
    normalizar,
    para_data,
)
from liv import render_liv

st.set_page_config(
    page_title="Sustenta | Gestão & Impacto",
    page_icon=ui.logo_path(),
    layout="wide",
    initial_sidebar_state="expanded",
)

ui.aplicar_estilo()

# Senha única usada por toda a diretoria. Para trocar, atualize também o
# hash dentro da função cadastrar_usuario em supabase/schema.sql.
SENHA_MESTRA_PADRAO = "Sustenta2026!"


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
    st.session_state.pop("pagina_atual", None)
    st.rerun()


if "logado" not in st.session_state:
    st.session_state.logado = False
    st.session_state.usuario_nome = ""
    st.session_state.usuario_email = ""
if "usuario_admin" not in st.session_state:
    st.session_state.usuario_admin = False
if "usuario_hash" not in st.session_state:
    st.session_state.usuario_hash = ""


# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------
def tela_autenticacao():
    # Valores preparados por uma ação anterior (antes dos widgets existirem).
    if "pending_login_email" in st.session_state:
        st.session_state.login_email = st.session_state.pop("pending_login_email")
    if st.session_state.pop("forcar_tab_login", False):
        st.session_state["auth_tab_default"] = "Entrar"
        st.session_state["auth_version"] = (
            st.session_state.get("auth_version", 0) + 1
        )

    esquerda, direita = st.columns([1.02, 1], gap="large")

    with esquerda:
        ui.login_brand()

    with direita:
        st.markdown('<div style="height: 1.5rem"></div>', unsafe_allow_html=True)
        ui.auth_intro()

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
                    icon=":material/mail:",
                )
                senha = st.text_input(
                    "Senha",
                    type="password",
                    key="login_senha",
                    placeholder="Senha da diretoria",
                    icon=":material/lock:",
                )

                if st.form_submit_button(
                    "Entrar no painel",
                    width="stretch",
                    type="primary",
                    icon=":material/arrow_forward:",
                ):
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

            st.markdown(
                '<div class="auth-note"><b>Primeiro acesso?</b> Crie seu cadastro '
                "na aba ao lado. A liberação é feita por um administrador da "
                "diretoria.</div>",
                unsafe_allow_html=True,
            )

        with aba_cadastro:
            st.caption(
                "Crie seu acesso individual. O cadastro fica pendente até a "
                "aprovação de um administrador."
            )
            with st.form("form_cadastro", clear_on_submit=True):
                nome = st.text_input(
                    "Nome completo *",
                    placeholder="Seu nome",
                    icon=":material/person:",
                )
                email_novo = st.text_input(
                    "E-mail individual *",
                    placeholder="seu.email@ufu.br",
                    icon=":material/mail:",
                )
                senha_mestre = st.text_input(
                    "Senha mestre *",
                    type="password",
                    placeholder="Senha da diretoria",
                    icon=":material/lock:",
                )

                if st.form_submit_button(
                    "Criar cadastro",
                    width="stretch",
                    type="primary",
                    icon=":material/person_add:",
                ):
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
                                    "p_senha_hash": hash_senha(master_senha),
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


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------
def _periodo_mes_atual() -> tuple[date, date]:
    hoje = date.today()
    inicio = hoje.replace(day=1)
    if hoje.month == 12:
        proximo = date(hoje.year + 1, 1, 1)
    else:
        proximo = date(hoje.year, hoje.month + 1, 1)
    return inicio, proximo - timedelta(days=1)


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

    erro_horas = ""
    inicio_horas, fim_horas = _periodo_mes_atual()
    try:
        horas_data = (
            supabase.table("banco_horas")
            .select("*")
            .gte("data", inicio_horas.isoformat())
            .lte("data", fim_horas.isoformat())
            .order("data")
            .execute()
            .data
        )
    except Exception as exc:
        horas_data = []
        mensagem = str(exc)
        if not (
            "banco_horas" in mensagem
            and (
                "schema cache" in mensagem
                or "PGRST205" in mensagem
                or "column" in mensagem
                or "does not exist" in mensagem
            )
        ):
            erro_horas = mensagem

    df_demandas = pd.DataFrame(demandas_data) if demandas_data else pd.DataFrame()
    df_fin = pd.DataFrame(fin_data) if fin_data else pd.DataFrame()
    df_horas = pd.DataFrame(horas_data) if horas_data else pd.DataFrame()
    return df_demandas, df_fin, df_horas, erro, erro_horas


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
    return f"Em {dias}d", "badge"


def _card_alerta(alerta: dict) -> str:
    icone = ui.icon(alerta.get("icone", "leaf"), 11)
    return f"""
    <div class="alerta alerta-{alerta['severidade']}">
        <span class="tag">{icone} {html_lib.escape(alerta['tipo'])}</span>
        <h4>{html_lib.escape(alerta['titulo'])}</h4>
        <p>{html_lib.escape(alerta['mensagem'])}</p>
    </div>"""


def _card_demanda(
    row: pd.Series, status_texto: str, classe_prazo: str, horas: float = 0.0
) -> str:
    categoria = str(row.get("categoria", ""))
    classe_categoria = {
        "Pendente": "badge-hoje",
        "Concluída": "badge-ok",
        "Ideia/Parceria": "badge-info",
    }.get(categoria, "badge")
    descricao = str(row.get("descricao", "") or "").strip()
    responsavel = html_lib.escape(str(row.get("responsavel", "")))
    prazo = para_data(row.get("prazo"))
    horas_html = (
        f'<span>{ui.icon("timer", 13)} {formatar_horas(horas)} neste mês</span>'
        if horas > 0
        else ""
    )
    return f"""
    <div class="card-item">
        <span class="badge {classe_categoria}">{html_lib.escape(categoria)}</span>
        <span class="badge {classe_prazo}">{html_lib.escape(status_texto)}</span>
        <h4>{html_lib.escape(str(row.get('titulo', '')))}</h4>
        {f'<p>{html_lib.escape(descricao)}</p>' if descricao else ''}
        <div class="card-meta">
            <span>{ui.icon("user", 13)} {responsavel}</span>
            <span>{ui.icon("calendar", 13)} Prazo: {formatar_data(prazo)}</span>
            {horas_html}
        </div>
    </div>"""


def _horas_por_demanda(
    df_horas: pd.DataFrame, df_demandas: pd.DataFrame
) -> dict[int, float]:
    """Soma as horas de cada demanda, ligando por id e por nome do projeto."""
    if not isinstance(df_horas, pd.DataFrame) or df_horas.empty:
        return {}
    if "horas" not in df_horas.columns:
        return {}

    mapa: dict[int, float] = {}
    base = df_horas.copy()
    base["horas"] = pd.to_numeric(base["horas"], errors="coerce").fillna(0.0)

    if "demanda_id" in base.columns:
        for valor, grupo in base.dropna(subset=["demanda_id"]).groupby("demanda_id"):
            try:
                identificador = int(valor)
            except (TypeError, ValueError):
                continue
            mapa[identificador] = mapa.get(identificador, 0.0) + float(
                grupo["horas"].sum()
            )
        sem_id = base[base["demanda_id"].isna()]
    else:
        sem_id = base

    if (
        not sem_id.empty
        and isinstance(df_demandas, pd.DataFrame)
        and not df_demandas.empty
        and "titulo" in df_demandas.columns
    ):
        titulos: dict[str, int] = {}
        for _, demanda in df_demandas.iterrows():
            try:
                identificador = int(demanda["id"])
            except (TypeError, ValueError):
                continue
            titulos[normalizar(str(demanda.get("titulo") or ""))] = identificador
        if "projeto" in sem_id.columns:
            for _, linha in sem_id.iterrows():
                identificador = titulos.get(normalizar(linha.get("projeto")))
                if identificador is not None:
                    mapa[identificador] = mapa.get(identificador, 0.0) + float(
                        linha.get("horas") or 0
                    )
    return mapa


# ---------------------------------------------------------------------------
# Equipe
# ---------------------------------------------------------------------------
def render_equipe():
    token = (get_secret("ADMIN_TOKEN") or "").strip()
    if not token:
        ui.hero(
            "Equipe & aprovações",
            "Gerencie acessos e mantenha a equipe atualizada.",
            eyebrow="Pessoas",
            icone="users",
        )
        st.error(
            "O token de administrador não está configurado. Defina a variável "
            "`ADMIN_TOKEN` no Render (ou no secrets.toml local)."
        )
        return

    try:
        resposta = supabase.rpc("listar_usuarios", {"p_token": token}).execute()
        usuarios = resposta.data or []
    except Exception as exc:
        ui.hero(
            "Equipe & aprovações",
            "Gerencie acessos e mantenha a equipe atualizada.",
            eyebrow="Pessoas",
            icone="users",
        )
        st.error(f"Não foi possível carregar a equipe: {exc}")
        return

    pendentes = [u for u in usuarios if not u.get("aprovado")]
    aprovados = [u for u in usuarios if u.get("aprovado")]
    administradores = sum(1 for u in usuarios if u.get("admin"))

    ui.hero(
        "Equipe & aprovações",
        "Aprove novos cadastros e acompanhe quem já tem acesso ao painel.",
        eyebrow="Pessoas",
        icone="users",
        chips=[
            ("clock", f"{len(pendentes)} aguardando aprovação"),
            ("check", f"{len(aprovados)} com acesso"),
            ("shield", f"{administradores} administrador(es)"),
        ],
    )

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Aguardando aprovação",
        len(pendentes),
        icon=":material/pending_actions:",
        border=True,
    )
    c2.metric(
        "Equipe aprovada",
        len(aprovados),
        icon=":material/verified_user:",
        border=True,
    )
    c3.metric(
        "Administradores",
        administradores,
        icon=":material/admin_panel_settings:",
        border=True,
    )

    ui.secao(
        "Cadastros pendentes",
        "Aprove apenas pessoas da equipe Sustenta.",
        "clock",
    )
    if not pendentes:
        ui.vazio(
            "Nenhum cadastro pendente",
            "Quando alguém criar um acesso, ele aparece aqui para aprovação.",
            "check_circle",
        )
    else:
        for usuario in pendentes:
            with st.container(border=True):
                info, aprovar, recusar = st.columns([4, 1.2, 1.2])
                with info:
                    st.markdown(
                        f"**{html_lib.escape(usuario['nome'])}**  \n"
                        f"{html_lib.escape(usuario['email'])}  \n"
                        f"Solicitado em {formatar_data(usuario.get('criado_em'))}"
                    )
                if aprovar.button(
                    "Aprovar",
                    key=f"aprovar_{usuario['id']}",
                    width="stretch",
                    type="primary",
                    icon=":material/check:",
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
                    "Recusar",
                    key=f"recusar_{usuario['id']}",
                    width="stretch",
                    icon=":material/delete:",
                ):
                    try:
                        supabase.rpc(
                            "excluir_usuario",
                            {"p_token": token, "p_usuario_id": usuario["id"]},
                        ).execute()
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao recusar: {exc}")

    ui.secao(
        "Equipe com acesso",
        "Pessoas aprovadas que já podem entrar no painel.",
        "users",
    )
    if not aprovados:
        ui.vazio(
            "Nenhum usuário aprovado ainda",
            "As aprovações feitas acima aparecem nesta lista.",
            "users",
        )
    else:
        for usuario in aprovados:
            admin = bool(usuario.get("admin"))
            papel = "Administrador" if admin else "Equipe"
            badge = "badge-admin" if admin else "badge"
            st.markdown(
                f"""
                <div class="card-item">
                    <span class="badge {badge}">{ui.icon("shield" if admin else "leaf", 11)} {papel}</span>
                    <h4>{html_lib.escape(usuario['nome'])}</h4>
                    <div class="card-meta">
                        <span>{ui.icon("mail", 13)} {html_lib.escape(usuario['email'])}</span>
                    </div>
                </div>""",
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# Navegação
# ---------------------------------------------------------------------------
PAGINAS = [
    ("Visão geral", "dashboard"),
    ("Notificações", "notifications"),
    ("Demandas pendentes", "pending_actions"),
    ("Demandas concluídas", "task_alt"),
    ("Ideias & parcerias", "handshake"),
    ("Gestão financeira", "payments"),
    ("Banco de horas", "schedule"),
    ("Liv — Assistente", "smart_toy"),
]
PAGINA_EQUIPE = ("Equipe & aprovações", "group")


def _slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


def _navegacao_sidebar(alertas: int) -> str:
    pagina_atual = st.session_state.get("pagina_atual", "Visão geral")
    if "pagina_atual" not in st.session_state:
        st.session_state.pagina_atual = pagina_atual
    opcoes = list(PAGINAS)
    if st.session_state.usuario_admin:
        opcoes.append(PAGINA_EQUIPE)
    labels = [label for label, _ in opcoes]
    if pagina_atual not in labels:
        pagina_atual = "Visão geral"
        st.session_state.pagina_atual = pagina_atual

    st.markdown('<div class="side-label">Navegação</div>', unsafe_allow_html=True)
    for label, icone in opcoes:
        ativo = label == pagina_atual
        if st.button(
            label,
            key=f"nav_{_slug(label)}",
            icon=f":material/{icone}:",
            width="stretch",
            type="primary" if ativo else "secondary",
        ):
            st.session_state.pagina_atual = label
            st.rerun()

    ui.alerta_sidebar(alertas)
    st.divider()
    if st.button(
        "Atualizar dados",
        key="nav_atualizar",
        icon=":material/refresh:",
        width="stretch",
    ):
        st.rerun()
    if st.button(
        "Sair",
        key="nav_sair",
        icon=":material/logout:",
        width="stretch",
    ):
        st.session_state.logado = False
        st.session_state.usuario_nome = ""
        st.session_state.usuario_email = ""
        st.session_state.usuario_admin = False
        st.session_state.usuario_hash = ""
        st.session_state.pop("liv_historico", None)
        st.session_state.pop("pagina_atual", None)
        st.session_state.pop("menu_principal", None)
        st.rerun()

    return st.session_state.pagina_atual


# ---------------------------------------------------------------------------
# Páginas
# ---------------------------------------------------------------------------
def pagina_visao_geral(resumo: dict, df_demandas, df_fin):
    ui.hero(
        "Visão geral & metas",
        f"Hoje é {formatar_data(resumo['hoje'])}. Acompanhe prazos, metas, "
        "o caixa e a carga horária da equipe.",
        eyebrow="Painel de gestão · Sustenta UFU",
        com_logo=True,
        chips=[
            ("clock", f"{len(resumo['pendentes'])} pendentes"),
            ("check", f"{len(resumo['concluidas'])} concluídas"),
            ("timer", f"{formatar_horas(resumo.get('horas_total_mes', 0))} no mês"),
            ("target", f"{resumo['percentual']:.0f}% da meta"),
        ],
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Demandas pendentes",
        len(resumo["pendentes"]),
        icon=":material/pending_actions:",
        border=True,
    )
    c2.metric(
        "Demandas concluídas",
        len(resumo["concluidas"]),
        icon=":material/task_alt:",
        border=True,
    )
    c3.metric(
        "Ideias & parcerias",
        len(resumo["parcerias"]),
        icon=":material/handshake:",
        border=True,
    )
    c4.metric(
        "Caixa total",
        formatar_moeda(resumo["total_caixa"]),
        f"Média: {formatar_moeda(resumo['media'])}",
        icon=":material/account_balance_wallet:",
        border=True,
    )

    if resumo["atrasadas"]:
        st.error(
            f"**{len(resumo['atrasadas'])} demanda(s) atrasada(s).** "
            f"Mais urgente: {resumo['atrasadas'][0]['titulo']} "
            f"({formatar_data(resumo['atrasadas'][0]['prazo'])})."
        )
    elif resumo["vencendo"]:
        st.warning(
            f"**{len(resumo['vencendo'])} demanda(s) vencem em até "
            f"{LIMITE_DIAS_ALERTA} dias.** Confira a aba Notificações."
        )
    if resumo["meta_atingida"]:
        st.success(
            f"**Meta atingida.** Caixa de {formatar_moeda(resumo['total_caixa'])} "
            f"contra a meta de {formatar_moeda(resumo['meta'])}."
        )

    ui.secao(
        "Calendário de prazos",
        "Clique em um dia para ver as demandas e os lançamentos do período.",
        "calendar",
    )
    render_calendario(df_demandas, df_fin)

    ui.secao(
        "Desempenho financeiro",
        "Entradas registradas e progresso em relação à meta.",
        "chart",
    )
    col_g1, col_g2 = st.columns([1.55, 1])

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
                title="Entradas registradas",
                color_discrete_sequence=["#2F8F63"],
            )
            fig_bar.update_traces(marker_line_width=0)
            fig_bar.add_hline(
                y=resumo["media"],
                line_dash="dash",
                line_color="#8FD4AE",
                annotation_text=f"Média: {formatar_moeda(resumo['media'])}",
                annotation_font_color="#557064",
            )
            fig_bar.update_layout(
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font=dict(family="Inter", color="#557064", size=12),
                title=dict(
                    text="Entradas registradas",
                    font=dict(family="Sora", color="#0F2A21", size=15),
                    x=0.02,
                ),
                margin=dict(l=20, r=20, t=55, b=20),
                bargap=0.55,
                height=360,
            )
            fig_bar.update_xaxes(showgrid=False, title=None, tickfont=dict(color="#557064"))
            fig_bar.update_yaxes(gridcolor="#EDF3EE", zeroline=False)
            st.plotly_chart(
                fig_bar,
                width="stretch",
                config={"displayModeBar": False},
            )
        else:
            ui.vazio(
                "Ainda não há lançamentos",
                "Registre valores em Gestão financeira para visualizar o gráfico.",
                "chart",
            )

    with col_g2:
        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=resumo["percentual"],
                number={
                    "suffix": "%",
                    "font": {"family": "Sora", "color": "#0F2A21", "size": 40},
                },
                title={
                    "text": f"Meta: {formatar_moeda(resumo['meta'])}",
                    "font": {"family": "Inter", "size": 13, "color": "#557064"},
                },
                gauge={
                    "axis": {
                        "range": [0, 100],
                        "tickcolor": "#A9C2B2",
                        "tickfont": {"color": "#7B9486", "size": 10},
                    },
                    "bar": {"color": "#2F8F63", "thickness": 0.32},
                    "bgcolor": "#EDF5EF",
                    "borderwidth": 0,
                    "steps": [
                        {"range": [0, 50], "color": "#F3F9F4"},
                        {"range": [50, 80], "color": "#EAF5EE"},
                        {"range": [80, 100], "color": "#DFF0E5"},
                    ],
                    "threshold": {
                        "line": {"color": "#17553B", "width": 2},
                        "thickness": 0.8,
                        "value": 100,
                    },
                },
            )
        )
        fig_gauge.update_layout(
            paper_bgcolor="#FFFFFF",
            font=dict(family="Inter", color="#557064"),
            height=360,
            margin=dict(l=28, r=28, t=60, b=24),
        )
        st.plotly_chart(
            fig_gauge,
            width="stretch",
            config={"displayModeBar": False},
        )


def pagina_notificacoes(resumo: dict, alertas: list[dict]):
    ui.hero(
        "Notificações",
        "Avisos automáticos de prazos vencidos, entregas próximas e metas atingidas.",
        eyebrow="Central de alertas",
        icone="bell",
        chips=[
            ("alert", f"{len(resumo['atrasadas'])} atrasadas"),
            ("clock", f"{len(resumo['vencendo'])} vencendo"),
            ("target", "meta atingida" if resumo["meta_atingida"] else f"{resumo['percentual']:.0f}% da meta"),
        ],
    )

    m1, m2, m3 = st.columns(3)
    m1.metric(
        "Prazos vencidos",
        len(resumo["atrasadas"]),
        icon=":material/error:",
        border=True,
    )
    m2.metric(
        f"Vencendo em até {LIMITE_DIAS_ALERTA} dias",
        len(resumo["vencendo"]),
        icon=":material/schedule:",
        border=True,
    )
    m3.metric(
        "Meta",
        "Atingida" if resumo["meta_atingida"] else f"{resumo['percentual']:.0f}%",
        f"Faltam {formatar_moeda(resumo['falta'])}" if not resumo["meta_atingida"] else None,
        icon=":material/flag:",
        border=True,
    )

    if alertas:
        filtro = st.segmented_control(
            "Filtrar notificações",
            ["Todas", "Prazos", "Metas"],
            default="Todas",
            label_visibility="collapsed",
            key="filtro_alertas",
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
        ui.vazio(
            "Tudo em ordem",
            "Nenhum prazo vencendo e a meta está em andamento. "
            "Novos avisos aparecerão aqui automaticamente.",
            "check_circle",
        )

    ui.secao(
        "Próximos prazos",
        "Demandas em aberto ordenadas pela data de entrega.",
        "calendar",
    )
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
                        "icone": "clock",
                        "titulo": item["titulo"] or "Demanda",
                        "mensagem": (
                            f"{formatar_data(item['prazo'])} · "
                            f"{item['responsavel'] or 'sem responsável'}"
                        ),
                    }
                ),
                unsafe_allow_html=True,
            )
    else:
        st.caption("Nenhuma demanda em aberto com prazo cadastrado.")


def pagina_demandas(menu: str, resumo: dict, df_demandas, df_horas):
    mapa = {
        "Demandas pendentes": ("Pendente", "clock", "Demandas em andamento e próximas entregas."),
        "Demandas concluídas": ("Concluída", "check_circle", "Histórico de entregas finalizadas."),
        "Ideias & parcerias": ("Ideia/Parceria", "users", "Prospecções e parcerias em avaliação."),
    }
    cat, icone, subtitulo = mapa[menu]

    categorias = (
        df_demandas["categoria"].tolist()
        if not df_demandas.empty and "categoria" in df_demandas.columns
        else []
    )
    horas_por_demanda = _horas_por_demanda(df_horas, df_demandas)
    ids_categoria = []
    if not df_demandas.empty and "categoria" in df_demandas.columns:
        for _, demanda in df_demandas[df_demandas["categoria"] == cat].iterrows():
            try:
                ids_categoria.append(int(demanda["id"]))
            except (TypeError, ValueError):
                continue
    horas_categoria = sum(horas_por_demanda.get(i, 0.0) for i in ids_categoria)

    chips = [("chart", f"{categorias.count(cat)} registro(s)")]
    if horas_categoria > 0:
        chips.append(("timer", f"{formatar_horas(horas_categoria)} neste mês"))
    ui.hero(
        menu,
        subtitulo,
        eyebrow="Projetos & entregas",
        icone=icone,
        chips=chips,
    )

    ui.secao(
        "Novo registro",
        "Preencha os campos e salve para acompanhar o prazo no calendário.",
        "plus",
    )
    with st.form(f"form_{cat}"):
        col_a, col_b = st.columns([2, 1])
        titulo = col_a.text_input(
            "Título / empresa parceira *",
            placeholder="Nome da demanda ou parceiro",
        )
        responsavel = col_b.text_input(
            "Responsável *",
            value=st.session_state.usuario_nome,
        )
        col_c, col_d = st.columns([2, 1])
        descricao = col_c.text_input(
            "Detalhes",
            placeholder="Escopo, próximos passos ou observações",
        )
        prazo = col_d.date_input(
            "Prazo *",
            min_value=date(2025, 1, 1),
            format="DD/MM/YYYY",
        )

        if st.form_submit_button(
            "Salvar registro",
            type="primary",
            icon=":material/add:",
        ):
            if not titulo.strip() or not responsavel.strip():
                st.error("Preencha o título e o responsável.")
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

    ui.secao(
        "Registros",
        "Acompanhe os itens e atualize o status quando necessário.",
        icone,
    )
    if not df_demandas.empty and "categoria" in df_demandas.columns:
        itens = df_demandas[df_demandas["categoria"] == cat]
    else:
        itens = pd.DataFrame()

    if itens.empty:
        ui.vazio(
            "Nenhum registro por aqui",
            "Use o formulário acima para cadastrar a primeira demanda.",
            "leaf",
        )
        return

    for _, row in itens.iterrows():
        prazo_item = para_data(row.get("prazo"))
        dias = (prazo_item - resumo["hoje"]).days if prazo_item else None
        item = {
            "categoria": cat,
            "prazo": prazo_item,
            "dias": dias,
        }
        texto_prazo, classe_prazo = _status_prazo(item)

        c_card, c_btn = st.columns([4, 1.15])
        with c_card:
            try:
                identificador = int(row["id"])
            except (TypeError, ValueError):
                identificador = None
            horas = horas_por_demanda.get(identificador, 0.0) if identificador else 0.0
            st.markdown(
                _card_demanda(row, texto_prazo, classe_prazo, horas),
                unsafe_allow_html=True,
            )
        with c_btn:
            if cat != "Concluída":
                if st.button(
                    "Concluir",
                    key=f"ok_{row['id']}",
                    width="stretch",
                    icon=":material/check_circle:",
                ):
                    supabase.table("demandas").update(
                        {"categoria": "Concluída"}
                    ).eq("id", row["id"]).execute()
                    st.rerun()
            if st.button(
                "Excluir",
                key=f"del_{row['id']}",
                width="stretch",
                icon=":material/delete:",
            ):
                supabase.table("demandas").delete().eq("id", row["id"]).execute()
                st.rerun()


def pagina_financeiro(resumo: dict, df_fin):
    ui.hero(
        "Gestão financeira",
        "Registre entradas, acompanhe o caixa e mantenha a meta mensal visível.",
        eyebrow="Financeiro",
        icone="wallet",
        chips=[
            ("wallet", f"Caixa: {formatar_moeda(resumo['total_caixa'])}"),
            ("target", f"Meta: {formatar_moeda(resumo['meta'])}"),
        ],
    )

    m1, m2, m3 = st.columns(3)
    m1.metric(
        "Caixa total",
        formatar_moeda(resumo["total_caixa"]),
        icon=":material/account_balance_wallet:",
        border=True,
    )
    m2.metric(
        "Meta do período",
        formatar_moeda(resumo["meta"]),
        icon=":material/flag:",
        border=True,
    )
    m3.metric(
        "Progresso da meta",
        f"{resumo['percentual']:.0f}%",
        f"Faltam {formatar_moeda(resumo['falta'])}"
        if not resumo["meta_atingida"]
        else "Meta atingida",
        icon=":material/trending_up:",
        border=True,
    )

    ui.secao(
        "Novo lançamento",
        "Registre a origem do valor e a meta do período.",
        "plus",
    )
    with st.form("form_fin"):
        c1, c2, c3 = st.columns(3)
        desc = c1.text_input(
            "Origem / projeto *",
            placeholder="Ex.: projeto de licenciamento",
        )
        val = c2.number_input("Valor (R$) *", min_value=0.0, step=100.0)
        meta = c3.number_input(
            "Meta mensal (R$) *", min_value=1.0, value=5000.0, step=500.0
        )
        if st.form_submit_button(
            "Registrar entrada",
            type="primary",
            icon=":material/add:",
        ):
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

    ui.secao(
        "Histórico de lançamentos",
        "Entradas registradas no painel.",
        "coins",
    )
    if df_fin.empty:
        ui.vazio(
            "Nenhum lançamento ainda",
            "Use o formulário acima para registrar a primeira entrada.",
            "wallet",
        )
        return

    for _, row in df_fin.iterrows():
        c_card, c_btn = st.columns([4, 1.15])
        with c_card:
            st.markdown(
                f"""
                <div class="card-item">
                    <span class="badge">{ui.icon("calendar", 11)} {formatar_data(row.get('data_registro'))}</span>
                    <h4>{html_lib.escape(str(row.get('descricao', '')))}</h4>
                    <div class="card-meta">
                        <span>{ui.icon("wallet", 13)} Valor: <b>{formatar_moeda(row.get('valor', 0))}</b></span>
                        <span>{ui.icon("target", 13)} Meta do período: <b>{formatar_moeda(row.get('meta_mensal', 0))}</b></span>
                    </div>
                </div>""",
                unsafe_allow_html=True,
            )
        with c_btn:
            if st.button(
                "Excluir",
                key=f"del_fin_{row['id']}",
                width="stretch",
                icon=":material/delete:",
            ):
                supabase.table("financeiro").delete().eq(
                    "id", row["id"]
                ).execute()
                st.rerun()


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
def dashboard_principal():
    df_demandas, df_fin, df_horas, erro_dados, erro_horas = carregar_dados()
    resumo = calcular_resumo(df_demandas, df_fin, df_horas)
    alertas = calcular_alertas(resumo)
    pagina = st.session_state.get("pagina_atual", "Visão geral")

    with st.sidebar:
        st.logo(
            ui.logo_path(),
            size="large",
            link="https://sustentaconsultoria.com",
            icon_image=ui.liv_path(),
        )
        st.markdown(
            """
            <div class="side-brand">
              <strong>Sustenta</strong>
              <span>Painel de gestão</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        ui.usuario_sidebar(
            st.session_state.usuario_nome,
            st.session_state.usuario_email,
            st.session_state.usuario_admin,
        )
        pagina = _navegacao_sidebar(len(alertas))

        if erro_dados:
            with st.expander("Falha ao carregar dados", icon=":material/error:"):
                st.caption(erro_dados)
        if erro_horas:
            with st.expander("Falha no banco de horas", icon=":material/error:"):
                st.caption(erro_horas)

    if pagina == "Visão geral":
        pagina_visao_geral(resumo, df_demandas, df_fin)
    elif pagina == "Notificações":
        pagina_notificacoes(resumo, alertas)
    elif pagina in ("Demandas pendentes", "Demandas concluídas", "Ideias & parcerias"):
        pagina_demandas(pagina, resumo, df_demandas, df_horas)
    elif pagina == "Gestão financeira":
        pagina_financeiro(resumo, df_fin)
    elif pagina == "Banco de horas":
        render_banco_horas(
            supabase,
            df_demandas,
            st.session_state.usuario_nome,
            st.session_state.usuario_admin,
        )
    elif pagina == "Liv — Assistente":
        render_liv(resumo, st.session_state.usuario_nome)
    elif pagina == "Equipe & aprovações" and st.session_state.usuario_admin:
        render_equipe()


if st.session_state.logado:
    dashboard_principal()
else:
    tela_autenticacao()
