"""Funções compartilhadas: datas, resumo do dashboard e notificações."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Any

import pandas as pd

LIMITE_DIAS_ALERTA = 7
META_PADRAO = 5000.0


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def para_data(valor: Any) -> date | None:
    """Converte datas do Supabase/pandas/string em ``datetime.date``."""
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        convertido = pd.to_datetime(valor, errors="coerce")
    except Exception:
        return None
    if pd.isna(convertido):
        return None
    return convertido.date()


def formatar_moeda(valor: float | int | None) -> str:
    try:
        numero = float(valor or 0)
    except (TypeError, ValueError):
        numero = 0.0
    return f"R$ {numero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_data(valor: Any) -> str:
    data = para_data(valor)
    return data.strftime("%d/%m/%Y") if data else "sem prazo"


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para casar perguntas da Liv."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip().lower()


def plural(quantidade: int, singular: str, plural_: str) -> str:
    return singular if quantidade == 1 else plural_


# ---------------------------------------------------------------------------
# Resumo dos dados
# ---------------------------------------------------------------------------
def _registros_demandas(df_demandas: pd.DataFrame | None, hoje: date) -> list[dict]:
    registros: list[dict] = []
    if not isinstance(df_demandas, pd.DataFrame) or df_demandas.empty:
        return registros

    for _, linha in df_demandas.iterrows():
        prazo = para_data(linha.get("prazo"))
        registros.append(
            {
                "id": linha.get("id"),
                "titulo": str(linha.get("titulo") or "").strip(),
                "descricao": str(linha.get("descricao") or "").strip(),
                "responsavel": str(linha.get("responsavel") or "").strip(),
                "categoria": str(linha.get("categoria") or "").strip(),
                "prazo": prazo,
                "dias": (prazo - hoje).days if prazo else None,
            }
        )
    return registros


def _registros_horas(df_horas: pd.DataFrame | None, hoje: date) -> list[dict]:
    registros: list[dict] = []
    if not isinstance(df_horas, pd.DataFrame) or df_horas.empty:
        return registros

    for _, linha in df_horas.iterrows():
        try:
            horas = float(linha.get("horas") or 0)
        except (TypeError, ValueError):
            horas = 0.0
        data = para_data(linha.get("data"))
        registros.append(
            {
                "id": linha.get("id"),
                "data": data,
                "demanda_id": linha.get("demanda_id"),
                "projeto": str(linha.get("projeto") or "").strip(),
                "membro": str(linha.get("membro") or "").strip(),
                "atividade": str(linha.get("atividade") or "").strip(),
                "horas": horas,
                "no_mes": bool(
                    data and data.year == hoje.year and data.month == hoje.month
                ),
            }
        )
    return registros


def _registros_financeiro(df_fin: pd.DataFrame | None) -> list[dict]:
    registros: list[dict] = []
    if not isinstance(df_fin, pd.DataFrame) or df_fin.empty:
        return registros

    for _, linha in df_fin.iterrows():
        try:
            valor = float(linha.get("valor") or 0)
        except (TypeError, ValueError):
            valor = 0.0
        try:
            meta = float(linha.get("meta_mensal") or 0)
        except (TypeError, ValueError):
            meta = 0.0
        registros.append(
            {
                "id": linha.get("id"),
                "descricao": str(linha.get("descricao") or "").strip(),
                "valor": valor,
                "meta_mensal": meta,
                "data": para_data(linha.get("data_registro")),
            }
        )
    return registros


def calcular_resumo(
    df_demandas: pd.DataFrame | None,
    df_fin: pd.DataFrame | None,
    df_horas: pd.DataFrame | None = None,
    hoje: date | None = None,
) -> dict:
    """Concentra todos os números usados no painel, na Liv e nos alertas."""
    hoje = hoje or date.today()
    demandas = _registros_demandas(df_demandas, hoje)
    financeiro = _registros_financeiro(df_fin)
    horas = _registros_horas(df_horas, hoje)

    pendentes = [d for d in demandas if d["categoria"] == "Pendente"]
    concluidas = [d for d in demandas if d["categoria"] == "Concluída"]
    parcerias = [d for d in demandas if d["categoria"] == "Ideia/Parceria"]
    abertas = [d for d in demandas if d["categoria"] != "Concluída"]

    atrasadas = sorted(
        [d for d in abertas if d["dias"] is not None and d["dias"] < 0],
        key=lambda d: d["dias"],
    )
    vencendo = sorted(
        [
            d
            for d in abertas
            if d["dias"] is not None and 0 <= d["dias"] <= LIMITE_DIAS_ALERTA
        ],
        key=lambda d: d["dias"],
    )
    proximas = sorted(
        [d for d in abertas if d["prazo"] is not None], key=lambda d: d["prazo"]
    )
    sem_prazo = [d for d in abertas if d["prazo"] is None]

    total_caixa = sum(item["valor"] for item in financeiro)
    media = total_caixa / len(financeiro) if financeiro else 0.0
    meta = next(
        (
            item["meta_mensal"]
            for item in reversed(financeiro)
            if item["meta_mensal"] > 0
        ),
        META_PADRAO,
    )
    percentual = min((total_caixa / meta) * 100, 100) if meta > 0 else 0.0
    falta = max(meta - total_caixa, 0.0)
    meta_atingida = meta > 0 and total_caixa >= meta

    total_mes = sum(
        item["valor"]
        for item in financeiro
        if item["data"] and item["data"].year == hoje.year and item["data"].month == hoje.month
    )

    horas_mes = [item for item in horas if item["no_mes"]]
    horas_total_mes = sum(item["horas"] for item in horas_mes)
    horas_por_membro: dict[str, float] = {}
    for item in horas_mes:
        chave = item["membro"] or "Sem membro"
        horas_por_membro[chave] = horas_por_membro.get(chave, 0.0) + item["horas"]

    horas_por_projeto: dict[str, float] = {}
    for item in horas_mes:
        chave = item["projeto"] or "Sem projeto"
        horas_por_projeto[chave] = horas_por_projeto.get(chave, 0.0) + item["horas"]

    por_responsavel: dict[str, dict[str, int]] = {}
    for item in abertas:
        chave = item["responsavel"] or "Sem responsável"
        dados = por_responsavel.setdefault(
            chave, {"abertas": 0, "atrasadas": 0, "concluidas": 0}
        )
        dados["abertas"] += 1
        if item["dias"] is not None and item["dias"] < 0:
            dados["atrasadas"] += 1
    for item in concluidas:
        chave = item["responsavel"] or "Sem responsável"
        dados = por_responsavel.setdefault(
            chave, {"abertas": 0, "atrasadas": 0, "concluidas": 0}
        )
        dados["concluidas"] += 1

    return {
        "hoje": hoje,
        "demandas": demandas,
        "financeiro": financeiro,
        "pendentes": pendentes,
        "concluidas": concluidas,
        "parcerias": parcerias,
        "abertas": abertas,
        "atrasadas": atrasadas,
        "vencendo": vencendo,
        "proximas": proximas,
        "sem_prazo": sem_prazo,
        "total_caixa": total_caixa,
        "total_mes": total_mes,
        "media": media,
        "meta": meta,
        "percentual": percentual,
        "falta": falta,
        "meta_atingida": meta_atingida,
        "por_responsavel": por_responsavel,
        "entradas": list(reversed(financeiro))[:5],
        "horas": horas,
        "horas_mes": horas_mes,
        "horas_total_mes": horas_total_mes,
        "horas_por_membro": horas_por_membro,
        "horas_por_projeto": horas_por_projeto,
        "horas_membros": len(horas_por_membro),
    }


# ---------------------------------------------------------------------------
# Notificações
# ---------------------------------------------------------------------------
def calcular_alertas(resumo: dict) -> list[dict]:
    """Gera notificações de prazo (atrasado/vencendo) e de meta."""
    alertas: list[dict] = []

    for item in resumo["atrasadas"]:
        dias = abs(item["dias"] or 0)
        alertas.append(
            {
                "tipo": "Prazo",
                "severidade": "alta",
                "icone": "alert",
                "titulo": f"Prazo vencido: {item['titulo'] or 'Demanda'}",
                "mensagem": (
                    f"O prazo era {formatar_data(item['prazo'])} "
                    f"({dias} {plural(dias, 'dia', 'dias')} atrás). "
                    f"Responsável: {item['responsavel'] or 'não informado'}."
                ),
                "dias": item["dias"],
                "id": item["id"],
            }
        )

    for item in resumo["vencendo"]:
        dias = item["dias"] or 0
        if dias == 0:
            quando = "vence hoje"
        elif dias == 1:
            quando = "vence amanhã"
        else:
            quando = f"vence em {dias} dias"
        alertas.append(
            {
                "tipo": "Prazo",
                "severidade": "alta" if dias <= 3 else "media",
                "icone": "clock",
                "titulo": f"{item['titulo'] or 'Demanda'} — {quando}",
                "mensagem": (
                    f"Entrega em {formatar_data(item['prazo'])}. "
                    f"Responsável: {item['responsavel'] or 'não informado'}."
                ),
                "dias": dias,
                "id": item["id"],
            }
        )

    if resumo["meta"] > 0:
        if resumo["meta_atingida"]:
            alertas.append(
                {
                    "tipo": "Meta",
                    "severidade": "sucesso",
                    "icone": "sparkles",
                    "titulo": "Meta atingida!",
                    "mensagem": (
                        f"O caixa chegou a {formatar_moeda(resumo['total_caixa'])}, "
                        f"superando a meta de {formatar_moeda(resumo['meta'])}."
                    ),
                    "id": "meta",
                }
            )
        elif resumo["percentual"] >= 80:
            alertas.append(
                {
                    "tipo": "Meta",
                    "severidade": "baixa",
                    "icone": "target",
                    "titulo": "Falta pouco para a meta",
                    "mensagem": (
                        f"Já são {resumo['percentual']:.0f}% da meta. "
                        f"Faltam {formatar_moeda(resumo['falta'])}."
                    ),
                    "id": "meta-quase",
                }
            )

    prioridade = {"alta": 0, "media": 1, "baixa": 2, "sucesso": 3}
    alertas.sort(key=lambda a: (prioridade.get(a["severidade"], 9), a.get("dias") or 0))
    return alertas
