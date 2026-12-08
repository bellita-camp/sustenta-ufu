"""Calendário interativo (HTML/JS isolado) para a aba inicial."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

import pandas as pd
import streamlit.components.v1 as components

from comum import formatar_moeda, para_data

_CORES = {
    "Pendente": "#D9912F",
    "Concluída": "#2F8F63",
    "Ideia/Parceria": "#1C9CAF",
    "Financeiro": "#6A7FA6",
}

_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    background: #FFFFFF;
    color: #0F2A21;
  }
  .cal {
    background: #FFFFFF;
    border: 1px solid #E1EBE3;
    border-radius: 20px;
    padding: 18px;
    box-shadow: 0 18px 40px -34px rgba(15,42,33,.4);
  }
  .cal-topo {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 14px;
  }
  .cal-titulo {
    font-family: "Sora", "Inter", sans-serif;
    font-size: 17px; font-weight: 700; letter-spacing: -.02em;
    color: #12362A;
  }
  .cal-acoes { display: flex; gap: 6px; }
  .cal-acoes button {
    background: #F1F8F3;
    color: #17553B;
    border: 1px solid #D9E9DF;
    border-radius: 9px;
    padding: 6px 12px;
    cursor: pointer;
    font-weight: 600;
    font-size: 13px;
    transition: background .15s, border-color .15s;
  }
  .cal-acoes button:hover { background: #E4F5EB; border-color: #A9D6BA; }
  .semana, .dias {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 6px;
  }
  .semana div {
    text-align: center;
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: .07em;
    color: #6D8879;
    font-weight: 700;
    padding: 4px 0;
  }
  .dia {
    min-height: 80px;
    border: 1px solid #E7F0E9;
    background: #FBFDFB;
    border-radius: 11px;
    padding: 6px;
    cursor: pointer;
    transition: border-color .15s, transform .15s, background .15s;
    overflow: hidden;
  }
  .dia:hover { border-color: #8FD4AE; background: #F7FCF8; transform: translateY(-1px); }
  .dia.fora { opacity: .38; cursor: default; }
  .dia.hoje { border: 1.5px solid #2F8F63; box-shadow: inset 0 0 0 2px #E4F5EB; }
  .dia.selecionado { background: #EDF8F1; border-color: #4FAF7C; }
  .num { font-size: 12px; font-weight: 700; color: #3F6352; margin-bottom: 5px; }
  .dia.hoje .num {
    background: #17553B; color: #FFFFFF; border-radius: 999px;
    width: 21px; height: 21px; display: inline-flex;
    align-items: center; justify-content: center;
  }
  .chip {
    font-size: 9px; line-height: 1.25;
    border-radius: 5px; padding: 2px 5px; margin-bottom: 2px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    color: #FFFFFF; font-weight: 600;
  }
  .mais { font-size: 9px; color: #5E7A6B; margin-top: 1px; }
  .legenda {
    display: flex; flex-wrap: wrap; gap: 14px;
    margin-top: 13px; font-size: 11px; color: #5E7A6B;
  }
  .legenda span { display: inline-flex; align-items: center; gap: 5px; }
  .bolinha { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
  .detalhe {
    margin-top: 14px; border-top: 1px solid #E7F0E9; padding-top: 13px;
  }
  .detalhe h4 {
    margin: 0 0 8px 0; font-size: 13px; color: #12362A;
    font-family: "Sora", "Inter", sans-serif; font-weight: 600;
  }
  .detalhe .vazio { color: #66816F; font-size: 12.5px; }
  .item {
    display: flex; gap: 10px; align-items: flex-start;
    background: #F8FCF9; border: 1px solid #E7F0E9;
    border-radius: 10px; padding: 9px 11px; margin-bottom: 6px;
  }
  .item .barra { width: 4px; align-self: stretch; border-radius: 4px; flex: 0 0 4px; }
  .item .txt { min-width: 0; }
  .item .t { font-size: 12.5px; font-weight: 600; color: #173B2C; word-break: break-word; }
  .item .s { font-size: 11px; color: #66816F; margin-top: 2px; word-break: break-word; }
</style>
</head>
<body>
<div class="cal">
  <div class="cal-topo">
    <div class="cal-titulo" id="titulo"></div>
    <div class="cal-acoes">
      <button id="prev" title="Mês anterior">‹</button>
      <button id="hoje">Hoje</button>
      <button id="next" title="Próximo mês">›</button>
    </div>
  </div>
  <div class="semana">
    <div>Seg</div><div>Ter</div><div>Qua</div><div>Qui</div><div>Sex</div><div>Sáb</div><div>Dom</div>
  </div>
  <div class="dias" id="dias"></div>
  <div class="legenda" id="legenda"></div>
  <div class="detalhe" id="detalhe"></div>
</div>
<script>
  const eventos = __EVENTOS__;
  const cores = __CORES__;
  const meses = ["Janeiro","Fevereiro","Março","Abril","Maio","Junho",
                 "Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"];

  function iso(d) {
    const ano = d.getFullYear();
    const mes = String(d.getMonth() + 1).padStart(2, "0");
    const dia = String(d.getDate()).padStart(2, "0");
    return `${ano}-${mes}-${dia}`;
  }

  const hoje = new Date();
  const hojeIso = iso(hoje);
  let ref = new Date(hoje.getFullYear(), hoje.getMonth(), 1);
  let selecionado = hojeIso;

  const elTitulo = document.getElementById("titulo");
  const elDias = document.getElementById("dias");
  const elDetalhe = document.getElementById("detalhe");
  const elLegenda = document.getElementById("legenda");

  function eventosDoDia(chave) {
    return eventos.filter(e => e.data === chave);
  }

  function criarChip(ev) {
    const chip = document.createElement("div");
    chip.className = "chip";
    chip.style.background = cores[ev.tipo] || "#94A3B8";
    chip.textContent = ev.titulo;
    chip.title = ev.titulo + (ev.sub ? " — " + ev.sub : "");
    return chip;
  }

  function renderDetalhe() {
    const lista = eventosDoDia(selecionado);
    elDetalhe.innerHTML = "";
    const titulo = document.createElement("h4");
    const [a, m, d] = selecionado.split("-");
    titulo.textContent = `Dia ${d}/${m}/${a}`;
    elDetalhe.appendChild(titulo);

    if (!lista.length) {
      const vazio = document.createElement("div");
      vazio.className = "vazio";
      vazio.textContent = "Nenhum prazo ou lançamento neste dia.";
      elDetalhe.appendChild(vazio);
      return;
    }

    lista.forEach(ev => {
      const item = document.createElement("div");
      item.className = "item";
      const barra = document.createElement("div");
      barra.className = "barra";
      barra.style.background = cores[ev.tipo] || "#94A3B8";
      const txt = document.createElement("div");
      txt.className = "txt";
      const t = document.createElement("div");
      t.className = "t";
      t.textContent = ev.titulo;
      const s = document.createElement("div");
      s.className = "s";
      s.textContent = [ev.tipo, ev.sub].filter(Boolean).join(" • ");
      txt.appendChild(t);
      txt.appendChild(s);
      item.appendChild(barra);
      item.appendChild(txt);
      elDetalhe.appendChild(item);
    });
  }

  function render() {
    elTitulo.textContent = `${meses[ref.getMonth()]} ${ref.getFullYear()}`;
    elDias.innerHTML = "";

    const primeiro = new Date(ref.getFullYear(), ref.getMonth(), 1);
    const inicio = (primeiro.getDay() + 6) % 7; // segunda-feira primeiro
    const ultimoDia = new Date(ref.getFullYear(), ref.getMonth() + 1, 0).getDate();

    const celulas = [];
    for (let i = 0; i < inicio; i++) {
      const d = new Date(ref.getFullYear(), ref.getMonth(), i - inicio + 1);
      celulas.push({data: d, fora: true});
    }
    for (let dia = 1; dia <= ultimoDia; dia++) {
      celulas.push({data: new Date(ref.getFullYear(), ref.getMonth(), dia), fora: false});
    }
    while (celulas.length % 7 !== 0 || celulas.length < 35) {
      const ultima = celulas[celulas.length - 1].data;
      const d = new Date(ultima.getFullYear(), ultima.getMonth(), ultima.getDate() + 1);
      celulas.push({data: d, fora: true});
    }

    celulas.forEach(({data, fora}) => {
      const chave = iso(data);
      const cel = document.createElement("div");
      cel.className = "dia" + (fora ? " fora" : "");
      if (chave === hojeIso) cel.classList.add("hoje");
      if (chave === selecionado) cel.classList.add("selecionado");

      const num = document.createElement("div");
      num.className = "num";
      num.textContent = data.getDate();
      cel.appendChild(num);

      const doDia = eventosDoDia(chave);
      doDia.slice(0, 2).forEach(ev => cel.appendChild(criarChip(ev)));
      if (doDia.length > 2) {
        const mais = document.createElement("div");
        mais.className = "mais";
        mais.textContent = `+${doDia.length - 2} item(ns)`;
        cel.appendChild(mais);
      }

      if (!fora) {
        cel.addEventListener("click", () => {
          selecionado = chave;
          render();
        });
      }
      elDias.appendChild(cel);
    });

    renderDetalhe();
  }

  document.getElementById("prev").addEventListener("click", () => {
    ref = new Date(ref.getFullYear(), ref.getMonth() - 1, 1);
    render();
  });
  document.getElementById("next").addEventListener("click", () => {
    ref = new Date(ref.getFullYear(), ref.getMonth() + 1, 1);
    render();
  });
  document.getElementById("hoje").addEventListener("click", () => {
    const agora = new Date();
    ref = new Date(agora.getFullYear(), agora.getMonth(), 1);
    selecionado = iso(agora);
    render();
  });

  Object.entries(cores).forEach(([tipo, cor]) => {
    const span = document.createElement("span");
    const bolinha = document.createElement("i");
    bolinha.className = "bolinha";
    bolinha.style.background = cor;
    span.appendChild(bolinha);
    span.appendChild(document.createTextNode(tipo));
    elLegenda.appendChild(span);
  });

  render();
</script>
</body>
</html>
"""


def _montar_eventos(
    df_demandas: pd.DataFrame | None, df_fin: pd.DataFrame | None
) -> list[dict]:
    eventos: list[dict] = []

    if isinstance(df_demandas, pd.DataFrame) and not df_demandas.empty:
        for _, linha in df_demandas.iterrows():
            prazo = para_data(linha.get("prazo"))
            if not prazo:
                continue
            categoria = str(linha.get("categoria") or "Pendente")
            responsavel = str(linha.get("responsavel") or "").strip()
            eventos.append(
                {
                    "data": prazo.isoformat(),
                    "titulo": str(linha.get("titulo") or "Demanda").strip(),
                    "tipo": categoria if categoria in _CORES else "Pendente",
                    "sub": f"Responsável: {responsavel}" if responsavel else "",
                }
            )

    if isinstance(df_fin, pd.DataFrame) and not df_fin.empty:
        for _, linha in df_fin.iterrows():
            data = para_data(linha.get("data_registro"))
            if not data:
                continue
            try:
                valor = float(linha.get("valor") or 0)
            except (TypeError, ValueError):
                valor = 0.0
            eventos.append(
                {
                    "data": data.isoformat(),
                    "titulo": str(linha.get("descricao") or "Lançamento").strip(),
                    "tipo": "Financeiro",
                    "sub": formatar_moeda(valor),
                }
            )

    return eventos


def render_calendario(
    df_demandas: pd.DataFrame | None,
    df_fin: pd.DataFrame | None,
    altura: int = 800,
) -> None:
    """Desenha o calendário interativo dentro do Streamlit."""
    eventos = _montar_eventos(df_demandas, df_fin)
    eventos_json = json.dumps(eventos, ensure_ascii=False).replace("</", "<\\/")
    cores_json = json.dumps(_CORES, ensure_ascii=False)
    html = _HTML.replace("__EVENTOS__", eventos_json).replace("__CORES__", cores_json)
    components.html(html, height=altura, scrolling=False)
