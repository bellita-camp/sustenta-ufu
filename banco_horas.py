"""Banco de Horas — planilha e análise da carga horária por projeto."""

from __future__ import annotations

from datetime import date, timedelta
from html import escape
from typing import Any

import pandas as pd
import streamlit as st
from supabase import Client

import ui
from comum import para_data

MESES = [
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
]

TABELA = "banco_horas"
PROJETO_INTERNO = "Projeto interno"
SEM_PROJETO = "Sem projeto"

COLUNAS = ["id", "demanda_id", "projeto", "membro", "data", "atividade", "horas"]


def _meses_disponiveis(quantidade: int = 12) -> list[date]:
    hoje = date.today()
    meses: list[date] = []
    ano, mes = hoje.year, hoje.month
    for _ in range(quantidade):
        meses.append(date(ano, mes, 1))
        mes -= 1
        if mes == 0:
            mes = 12
            ano -= 1
    return meses


def _nome_mes(referencia: date) -> str:
    return f"{MESES[referencia.month - 1]} de {referencia.year}"


def _limites(referencia: date) -> tuple[date, date]:
    if referencia.month == 12:
        proximo = date(referencia.year + 1, 1, 1)
    else:
        proximo = date(referencia.year, referencia.month + 1, 1)
    return referencia, proximo - timedelta(days=1)


def formatar_horas(valor: Any) -> str:
    try:
        numero = float(valor or 0)
    except (TypeError, ValueError):
        numero = 0.0
    texto = f"{numero:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto} h"


def _id(valor: Any) -> int | None:
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _numero(valor: Any) -> float | None:
    if valor is None or valor == "":
        return None
    try:
        if pd.isna(valor):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _carregar(
    supabase: Client, inicio: date, fim: date
) -> tuple[pd.DataFrame | None, str]:
    """Devolve a planilha do mês ou um código de erro legível."""
    try:
        resposta = (
            supabase.table(TABELA)
            .select("id, demanda_id, projeto, membro, data, atividade, horas")
            .gte("data", inicio.isoformat())
            .lte("data", fim.isoformat())
            .order("data")
            .execute()
        )
        dados = resposta.data or []
    except Exception as exc:
        mensagem = str(exc)
        if "banco_horas" in mensagem and (
            "schema cache" in mensagem
            or "PGRST205" in mensagem
            or "Could not find the table" in mensagem
            or "column" in mensagem
            or "does not exist" in mensagem
        ):
            return None, "sem_tabela"
        return None, mensagem

    if not dados:
        return pd.DataFrame(columns=COLUNAS), ""
    return pd.DataFrame(dados), ""


def _titulos_demandas(df_demandas: pd.DataFrame | None) -> dict[int, str]:
    if not isinstance(df_demandas, pd.DataFrame) or df_demandas.empty:
        return {}
    if "id" not in df_demandas.columns or "titulo" not in df_demandas.columns:
        return {}
    titulos: dict[int, str] = {}
    for _, linha in df_demandas.iterrows():
        identificador = _id(linha.get("id"))
        titulo = str(linha.get("titulo") or "").strip()
        if identificador is not None and titulo:
            titulos[identificador] = titulo
    return titulos


def _opcoes_projetos(
    df_demandas: pd.DataFrame | None, df_horas: pd.DataFrame
) -> tuple[list[str], dict[str, int | None], dict[int, str]]:
    """Monta as opções do seletor, o mapa rótulo -> id e id -> rótulo."""
    mapa: dict[str, int | None] = {}
    label_por_id: dict[int, str] = {}
    opcoes: list[str] = []
    usados: dict[str, int] = {}

    if isinstance(df_demandas, pd.DataFrame) and not df_demandas.empty:
        demandas = df_demandas.copy()
        if "titulo" in demandas.columns:
            demandas["titulo"] = demandas["titulo"].astype(str).str.strip()
            demandas = demandas[demandas["titulo"] != ""]
            demandas = demandas.sort_values("titulo")
            for _, linha in demandas.iterrows():
                identificador = _id(linha.get("id"))
                if identificador is None:
                    continue
                base = str(linha.get("titulo") or "").strip()
                usados[base] = usados.get(base, 0) + 1
                rotulo = base if usados[base] == 1 else f"{base} ({usados[base]})"
                opcoes.append(rotulo)
                mapa[rotulo] = identificador
                label_por_id[identificador] = rotulo

    for rotulo in (PROJETO_INTERNO, SEM_PROJETO):
        if rotulo not in mapa:
            opcoes.append(rotulo)
            mapa[rotulo] = None

    if isinstance(df_horas, pd.DataFrame) and not df_horas.empty:
        for valor in df_horas.get("projeto", pd.Series(dtype=object)).dropna():
            rotulo = str(valor).strip()
            if rotulo and rotulo not in mapa:
                opcoes.append(rotulo)
                mapa[rotulo] = None

    return opcoes, mapa, label_por_id


def _preparar_base(
    df: pd.DataFrame,
    df_demandas: pd.DataFrame | None,
    nome_usuario: str,
    admin: bool,
    mapa_projetos: dict[str, int | None],
    label_por_id: dict[int, str],
) -> pd.DataFrame:
    titulos = _titulos_demandas(df_demandas)
    base = df.copy()

    if "demanda_id" not in base.columns:
        base["demanda_id"] = None
    if "projeto" not in base.columns:
        base["projeto"] = SEM_PROJETO

    def projeto_atual(linha: pd.Series) -> str:
        identificador = _id(linha.get("demanda_id"))
        if identificador is not None:
            if identificador in label_por_id:
                return label_por_id[identificador]
            if identificador in titulos:
                return titulos[identificador]
        texto = str(linha.get("projeto") or "").strip()
        return texto or SEM_PROJETO

    base["projeto"] = base.apply(projeto_atual, axis=1)
    for coluna, padrao in (
        ("atividade", ""),
        ("membro", ""),
        ("horas", 0.0),
        ("data", None),
    ):
        if coluna not in base.columns:
            base[coluna] = padrao
    base["atividade"] = base["atividade"].fillna("").astype(str)
    base["membro"] = base["membro"].fillna("").astype(str)
    base["horas"] = pd.to_numeric(base["horas"], errors="coerce").fillna(0.0)
    base["data"] = base["data"].apply(para_data)

    if not admin:
        base = base[
            base["membro"].str.strip().str.lower()
            == (nome_usuario or "").strip().lower()
        ]

    if base.empty:
        return pd.DataFrame(
            {
                "id": pd.Series(dtype="Int64"),
                "projeto": pd.Series(dtype="object"),
                "membro": pd.Series(dtype="object"),
                "data": pd.Series(dtype="object"),
                "atividade": pd.Series(dtype="object"),
                "horas": pd.Series(dtype="float64"),
            }
        )

    # Projetos antigos que não estejam mais na lista entram como opção.
    mapa_projetos.setdefault(SEM_PROJETO, None)
    for rotulo in base["projeto"].unique():
        mapa_projetos.setdefault(str(rotulo), None)

    base = base[["id", "projeto", "membro", "data", "atividade", "horas"]]
    base["_ordem"] = pd.to_datetime(base["data"], errors="coerce")
    base = base.sort_values(["_ordem", "membro"], na_position="last")
    return base.drop(columns="_ordem").reset_index(drop=True)


def _normalizar_linha(
    linha: pd.Series,
    membro_fixo: str | None,
    mapa_projetos: dict[str, int | None],
) -> tuple[dict | None, str]:
    membro = (membro_fixo or str(linha.get("membro") or "")).strip()
    projeto = str(linha.get("projeto") or "").strip() or SEM_PROJETO
    atividade = str(linha.get("atividade") or "").strip()
    horas = _numero(linha.get("horas"))
    data = para_data(linha.get("data"))

    # Linha nova ainda em branco: ignora sem incomodar.
    if not atividade and (horas is None or horas <= 0):
        return None, ""

    if horas is None or horas <= 0:
        return None, f'Informe as horas de "{projeto}".'
    if horas > 24:
        return None, f'"{projeto}" passou de 24 horas em um único lançamento.'
    if not data:
        return None, f'Informe a data do lançamento em "{projeto}".'
    if not membro:
        return None, f'Informe o membro responsável pelo lançamento em "{projeto}".'

    return (
        {
            "demanda_id": mapa_projetos.get(projeto),
            "projeto": projeto,
            "data": data.isoformat(),
            "membro": membro,
            "atividade": atividade,
            "horas": round(horas, 2),
        },
        "",
    )


def _salvar(
    supabase: Client,
    original: pd.DataFrame,
    editado: pd.DataFrame,
    membro_fixo: str | None,
    mapa_projetos: dict[str, int | None],
) -> tuple[int, int, int, list[str]]:
    """Aplica somente as diferenças entre a planilha original e a editada."""
    atuais: dict[int, dict] = {}
    for _, linha in original.iterrows():
        identificador = _id(linha.get("id"))
        if identificador is None:
            continue
        atuais[identificador] = {
            "demanda_id": mapa_projetos.get(str(linha.get("projeto") or SEM_PROJETO)),
            "projeto": str(linha.get("projeto") or SEM_PROJETO).strip(),
            "data": (para_data(linha.get("data")) or date.today()).isoformat(),
            "membro": str(linha.get("membro") or "").strip(),
            "atividade": str(linha.get("atividade") or "").strip(),
            "horas": round(float(linha.get("horas") or 0), 2),
        }

    vistos: set[int] = set()
    inserir: list[dict] = []
    atualizar: list[tuple[int, dict]] = []
    erros: list[str] = []

    for _, linha in editado.iterrows():
        registro, erro = _normalizar_linha(linha, membro_fixo, mapa_projetos)
        if erro:
            erros.append(erro)
            continue
        if registro is None:
            continue

        identificador = _id(linha.get("id"))
        if identificador is None or identificador not in atuais:
            inserir.append(registro)
            continue

        vistos.add(identificador)
        if registro != atuais[identificador]:
            atualizar.append((identificador, registro))

    excluir = [identificador for identificador in atuais if identificador not in vistos]

    if erros:
        return 0, 0, 0, erros

    try:
        for identificador, registro in atualizar:
            (
                supabase.table(TABELA)
                .update(registro)
                .eq("id", identificador)
                .execute()
            )
        if excluir:
            supabase.table(TABELA).delete().in_("id", excluir).execute()
        if inserir:
            supabase.table(TABELA).insert(inserir).execute()
    except Exception as exc:
        mensagem = str(exc)
        if ("projeto" in mensagem or "demanda_id" in mensagem) and (
            "schema cache" in mensagem or "column" in mensagem
        ):
            return 0, 0, 0, [
                "A tabela banco_horas está desatualizada. Rode novamente o bloco "
                "**Banco de Horas** de `supabase/schema.sql` no SQL Editor do "
                "Supabase para adicionar as colunas de projeto."
            ]
        return 0, 0, 0, [f"Erro ao salvar no Supabase: {exc}"]

    return len(inserir), len(atualizar), len(excluir), []


def _resumo_equipe(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["membro", "horas", "lancamentos"])
    base = df.copy()
    base["horas"] = pd.to_numeric(base["horas"], errors="coerce").fillna(0.0)
    resumo = (
        base.groupby("membro", dropna=False)
        .agg(horas=("horas", "sum"), lancamentos=("horas", "size"))
        .reset_index()
    )
    resumo = resumo[resumo["membro"].astype(str).str.strip() != ""]
    return resumo.sort_values(["horas", "membro"], ascending=[False, True])


def _resumo_projetos(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["projeto", "horas", "lancamentos", "membros"])
    base = df.copy()
    base["horas"] = pd.to_numeric(base["horas"], errors="coerce").fillna(0.0)
    base["projeto"] = base["projeto"].fillna(SEM_PROJETO).astype(str)
    resumo = (
        base.groupby("projeto", dropna=False)
        .agg(
            horas=("horas", "sum"),
            lancamentos=("horas", "size"),
            membros=("membro", "nunique"),
        )
        .reset_index()
    )
    return resumo.sort_values(["horas", "projeto"], ascending=[False, True])


def _ranking_membros_html(resumo: pd.DataFrame) -> str:
    if resumo.empty:
        return ""
    maior = float(resumo["horas"].max()) or 1.0
    linhas = []
    for _, linha in resumo.iterrows():
        nome = str(linha["membro"])
        horas = float(linha["horas"])
        percentual = max(horas / maior * 100, 3)
        linhas.append(
            f"""
            <div class="hours-row">
              <div class="hours-avatar">{ui.iniciais(nome)}</div>
              <div class="hours-meta">
                <b>{escape(nome)}</b>
                <span>{int(linha['lancamentos'])} lançamento(s)</span>
              </div>
              <div class="hours-bar"><i style="width:{percentual:.1f}%"></i></div>
              <div class="hours-total">{formatar_horas(horas)}</div>
            </div>
            """
        )
    return "".join(linhas)


def _ranking_projetos_html(resumo: pd.DataFrame) -> str:
    if resumo.empty:
        return ""
    maior = float(resumo["horas"].max()) or 1.0
    linhas = []
    for _, linha in resumo.iterrows():
        nome = str(linha["projeto"])
        horas = float(linha["horas"])
        percentual = max(horas / maior * 100, 3)
        membros = int(linha["membros"])
        linhas.append(
            f"""
            <div class="hours-row">
              <div class="hours-avatar project-avatar">{ui.icon("leaf", 15)}</div>
              <div class="hours-meta project-meta">
                <b>{escape(nome)}</b>
                <span>{membros} membro(s) · {int(linha['lancamentos'])} lançamento(s)</span>
              </div>
              <div class="hours-bar"><i style="width:{percentual:.1f}%"></i></div>
              <div class="hours-total">{formatar_horas(horas)}</div>
            </div>
            """
        )
    return "".join(linhas)


def _matriz_membro_projeto(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    base = df.copy()
    base["horas"] = pd.to_numeric(base["horas"], errors="coerce").fillna(0.0)
    base["projeto"] = base["projeto"].fillna(SEM_PROJETO).astype(str)
    base["membro"] = base["membro"].fillna("Sem membro").astype(str)
    matriz = base.pivot_table(
        index="membro",
        columns="projeto",
        values="horas",
        aggfunc="sum",
        fill_value=0.0,
    )
    matriz["Total"] = matriz.sum(axis=1)
    matriz = matriz.sort_values("Total", ascending=False)
    matriz.index.name = "Membro"
    matriz.columns.name = None
    return matriz.reset_index()


def render_banco_horas(
    supabase: Client,
    df_demandas: pd.DataFrame | None,
    nome_usuario: str,
    admin: bool,
) -> None:
    ui.hero(
        "Banco de horas",
        "Quantifique as horas de cada membro por projeto. A planilha alimenta "
        "a análise por projeto, por pessoa e a tabela cruzada da equipe.",
        eyebrow="Pessoas & rotina",
        icone="timer",
        chips=[
            ("leaf", "Horas por projeto"),
            ("edit", "Planilha editável"),
            ("chart", "Análise da equipe"),
        ],
    )

    referencia = st.selectbox(
        "Mês de referência",
        _meses_disponiveis(),
        format_func=_nome_mes,
        icon=":material/calendar_month:",
    )
    inicio, fim = _limites(referencia)

    df, erro = _carregar(supabase, inicio, fim)
    if erro == "sem_tabela":
        ui.setup_banco_horas()
        return
    if erro:
        st.error(f"Não foi possível carregar o banco de horas: {erro}")
        return
    assert df is not None

    if "projeto" not in df.columns:
        df["projeto"] = ""
    if "demanda_id" not in df.columns:
        df["demanda_id"] = None
    df["projeto"] = df["projeto"].fillna("").astype(str).replace("", SEM_PROJETO)

    resumo = _resumo_equipe(df)
    resumo_projetos = _resumo_projetos(df)
    total_horas = float(resumo["horas"].sum()) if not resumo.empty else 0.0
    membros_ativos = len(resumo)
    projetos_ativos = len(resumo_projetos)
    media = total_horas / membros_ativos if membros_ativos else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Horas no mês",
        formatar_horas(total_horas),
        icon=":material/timer:",
        border=True,
    )
    m2.metric(
        "Projetos com horas",
        projetos_ativos,
        icon=":material/workspaces:",
        border=True,
    )
    m3.metric(
        "Membros com registro",
        membros_ativos,
        icon=":material/groups:",
        border=True,
    )
    m4.metric(
        "Média por membro",
        formatar_horas(media),
        icon=":material/trending_up:",
        border=True,
    )

    opcoes, mapa_projetos, label_por_id = _opcoes_projetos(df_demandas, df)

    ui.secao(
        "Novo lançamento",
        "Registre as horas de um membro em um projeto, como na aba de demandas.",
        "plus",
    )
    with st.form("form_banco_horas", clear_on_submit=True):
        f1, f2, f3 = st.columns([1, 1.5, 0.8])
        f_data = f1.date_input(
            "Data *",
            value=date.today(),
            format="DD/MM/YYYY",
        )
        f_membro = f2.text_input(
            "Membro *",
            value=nome_usuario,
            disabled=not admin,
            icon=":material/person:",
        )
        f_horas = f3.number_input(
            "Horas *",
            min_value=0.5,
            max_value=24.0,
            value=1.0,
            step=0.5,
            format="%.1f",
        )
        f4, f5 = st.columns([1.4, 1.8])
        f_projeto = f4.selectbox(
            "Projeto *",
            opcoes,
            index=None,
            placeholder="Selecione o projeto",
            icon=":material/workspaces:",
        )
        f_atividade = f5.text_input(
            "Atividade / entregável",
            placeholder="O que foi feito neste lançamento (opcional)",
            icon=":material/edit_note:",
        )
        if st.form_submit_button(
            "Adicionar lançamento",
            type="primary",
            icon=":material/add:",
        ):
            membro_lancamento = (
                f_membro.strip() if admin else (nome_usuario or "").strip()
            )
            if not f_projeto:
                st.error("Selecione o projeto do lançamento.")
            elif not membro_lancamento:
                st.error("Informe o membro do lançamento.")
            else:
                try:
                    supabase.table(TABELA).insert(
                        {
                            "demanda_id": mapa_projetos.get(f_projeto),
                            "projeto": f_projeto,
                            "membro": membro_lancamento,
                            "data": str(f_data),
                            "atividade": f_atividade.strip(),
                            "horas": float(f_horas),
                        }
                    ).execute()
                    st.rerun()
                except Exception as exc:
                    mensagem = str(exc)
                    if ("projeto" in mensagem or "demanda_id" in mensagem) and (
                        "schema cache" in mensagem or "column" in mensagem
                    ):
                        st.error(
                            "A tabela banco_horas está desatualizada. Rode novamente "
                            "o bloco **Banco de Horas** de `supabase/schema.sql` "
                            "no SQL Editor do Supabase."
                        )
                    else:
                        st.error(f"Erro ao adicionar lançamento: {exc}")

    if not isinstance(df_demandas, pd.DataFrame) or df_demandas.empty:
        st.info(
            "Ainda não há demandas cadastradas. Você pode lançar horas em "
            "**Projeto interno** ou cadastrar um projeto na aba **Demandas pendentes**."
        )

    ui.secao(
        "Planilha do mês",
        "Edite as células ou use a lixeira para remover. Depois clique em Salvar planilha.",
        "edit",
    )
    orientacao = (
        "Como administrador(a), você pode lançar e editar horas de qualquer membro."
        if admin
        else "Você edita os seus lançamentos. A análise de toda a equipe continua visível."
    )
    st.markdown(
        f'<div class="bh-hint">{ui.icon("leaf", 15)}<span>{orientacao} '
        "As horas são salvas por projeto, membro e mês.</span></div>",
        unsafe_allow_html=True,
    )

    base = _preparar_base(
        df, df_demandas, nome_usuario, admin, mapa_projetos, label_por_id
    )
    if base.empty:
        ui.vazio(
            "Nenhum lançamento para editar",
            "Adicione as horas no formulário acima. A planilha aparece aqui.",
            "timer",
        )
    else:
        editado = st.data_editor(
            base,
            key=f"bh_editor_{inicio.isoformat()}_{(nome_usuario or '').lower()}",
            num_rows="delete",
            hide_index=True,
            height=min(470, 120 + 38 * max(len(base), 4)),
            column_order=["data", "membro", "projeto", "atividade", "horas"],
            column_config={
                "id": None,
                "data": st.column_config.DateColumn(
                    "Data",
                    help="Dia em que a atividade foi realizada.",
                    format="DD/MM/YYYY",
                    required=True,
                    width="small",
                ),
                "membro": st.column_config.TextColumn(
                    "Membro",
                    help="Use o mesmo nome que aparece em Equipe & Aprovações.",
                    required=True,
                    disabled=not admin,
                ),
                "projeto": st.column_config.SelectboxColumn(
                    "Projeto",
                    help="Projeto ou demanda em que as horas foram trabalhadas.",
                    options=opcoes,
                    required=True,
                ),
                "atividade": st.column_config.TextColumn(
                    "Atividade / entregável",
                    help="O que foi feito neste lançamento (opcional).",
                    max_chars=180,
                    required=False,
                ),
                "horas": st.column_config.NumberColumn(
                    "Horas",
                    help="Tempo dedicado ao projeto, em horas.",
                    min_value=0.0,
                    max_value=24.0,
                    step=0.5,
                    format="%.1f",
                    width="small",
                ),
            },
        )

        salvar, exportar = st.columns([1, 1])
        with salvar:
            if st.button(
                "Salvar planilha",
                type="primary",
                icon=":material/save:",
                width="stretch",
                key=f"bh_salvar_{inicio.isoformat()}",
            ):
                inseridos, atualizados, excluidos, erros = _salvar(
                    supabase,
                    base,
                    editado,
                    None if admin else nome_usuario,
                    mapa_projetos,
                )
                if erros:
                    for mensagem in erros:
                        st.error(mensagem)
                else:
                    st.success(
                        "Planilha salva: "
                        f"{atualizados} atualizado(s), "
                        f"{excluidos} removido(s)."
                    )
                    st.rerun()
        with exportar:
            exportavel = df.copy()
            exportavel["horas"] = pd.to_numeric(
                exportavel["horas"], errors="coerce"
            ).fillna(0.0)
            csv = exportavel[["data", "membro", "projeto", "atividade", "horas"]].to_csv(
                index=False
            ).encode("utf-8-sig")
            st.download_button(
                "Exportar CSV",
                data=csv,
                file_name=f"banco_horas_{inicio.year}_{inicio.month:02d}.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                key=f"bh_csv_{inicio.isoformat()}",
            )

    ui.secao(
        "Horas por projeto",
        f"Onde a equipe concentrou esforço em {_nome_mes(referencia)}.",
        "leaf",
    )
    if resumo_projetos.empty:
        ui.vazio(
            "Nenhuma hora registrada neste mês",
            "Adicione a primeira linha na planilha acima e clique em Salvar.",
            "timer",
        )
    else:
        st.markdown(
            _ranking_projetos_html(resumo_projetos),
            unsafe_allow_html=True,
        )

    ui.secao(
        "Horas por membro",
        "Carga horária acumulada por pessoa no mês.",
        "users",
    )
    if resumo.empty:
        ui.vazio(
            "Ainda sem registros no mês",
            "A análise por membro aparece assim que houver horas salvas.",
            "users",
        )
    else:
        st.markdown(_ranking_membros_html(resumo), unsafe_allow_html=True)

    ui.secao(
        "Membro × projeto",
        "Tabela cruzada para comparar a dedicação de cada pessoa por projeto.",
        "chart",
    )
    matriz = _matriz_membro_projeto(df)
    if matriz.empty:
        st.caption("A tabela fica disponível quando houver horas no mês.")
    else:
        colunas_numericas = [c for c in matriz.columns if c != "Membro"]
        config = {
            coluna: st.column_config.NumberColumn(
                coluna,
                format="%.1f",
                help="Horas no mês",
            )
            for coluna in colunas_numericas
        }
        st.dataframe(
            matriz,
            hide_index=True,
            width="stretch",
            column_config=config,
        )
