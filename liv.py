"""Liv — assistente virtual local da Sustenta (sem dependência de API externa).

Interpreta perguntas em português sobre metas, demandas, prazos e equipe e
responde usando os dados que já estão no dashboard.
"""

from __future__ import annotations

import re
from datetime import date

import streamlit as st

from comum import formatar_data, formatar_moeda, normalizar, plural

STOPWORDS = {
    "a", "as", "o", "os", "um", "uma", "de", "da", "do", "das", "dos", "em",
    "no", "na", "nos", "nas", "para", "por", "com", "sem", "e", "ou", "que",
    "qual", "quais", "quando", "onde", "como", "quanto", "quantos", "quantas",
    "tem", "temos", "esta", "estao", "estou", "ser", "sao", "foi", "meu",
    "minha", "seu", "sua", "sobre", "demanda", "demandas", "liv", "voce",
    "pode", "poderia", "favor", "por favor", "me", "mostra", "mostrar",
    "lista", "listar", "ver", "saber", "informacao", "informacoes", "hoje",
    "algum", "alguma", "mais", "menos", "dos", "das", "no", "na",
}

ICONES = {"Pendente": "⏳", "Concluída": "✅", "Ideia/Parceria": "🤝"}


def _quando(item: dict) -> str:
    dias = item.get("dias")
    if dias is None:
        return "sem prazo"
    if dias < 0:
        return f"atrasada há {abs(dias)} {plural(abs(dias), 'dia', 'dias')}"
    if dias == 0:
        return "vence hoje"
    if dias == 1:
        return "vence amanhã"
    return f"vence em {dias} dias"


def _linha(item: dict, mostrar_categoria: bool = False) -> str:
    partes = [f"**{item['titulo'] or 'Sem título'}**"]
    if item["responsavel"]:
        partes.append(f"👤 {item['responsavel']}")
    partes.append(f"📅 {formatar_data(item['prazo'])} ({_quando(item)})")
    if mostrar_categoria:
        partes.append(f"{ICONES.get(item['categoria'], '•')} {item['categoria']}")
    return "- " + " — ".join(partes)


def _lista(itens: list[dict], limite: int = 7, mostrar_categoria: bool = False) -> str:
    if not itens:
        return "_Nenhuma demanda encontrada._"
    linhas = [_linha(item, mostrar_categoria) for item in itens[:limite]]
    if len(itens) > limite:
        linhas.append(f"_... e mais {len(itens) - limite} item(ns)._")
    return "\n".join(linhas)


def _resumo_rapido(resumo: dict) -> str:
    p = len(resumo["pendentes"])
    c = len(resumo["concluidas"])
    i = len(resumo["parcerias"])
    a = len(resumo["atrasadas"])
    v = len(resumo["vencendo"])
    return (
        f"⏳ {p} {plural(p, 'pendente', 'pendentes')} • "
        f"✅ {c} {plural(c, 'concluída', 'concluídas')} • "
        f"🤝 {i} {plural(i, 'ideia/parceria', 'ideias/parcerias')}\n\n"
        f"🚨 {a} {plural(a, 'atrasada', 'atrasadas')} • "
        f"⏰ {v} vencendo em até 7 dias • "
        f"🎯 {resumo['percentual']:.0f}% da meta"
    )


def _responder_meta(resumo: dict) -> str:
    meta = resumo["meta"]
    total = resumo["total_caixa"]
    if meta <= 0:
        return (
            "Ainda não há uma meta cadastrada. Vá em **💰 Gestão Financeira** "
            "e registre um lançamento com a meta mensal para eu acompanhar. 🎯"
        )

    if resumo["meta_atingida"]:
        situacao = (
            f"🎉 **Meta atingida!** O caixa está em **{formatar_moeda(total)}**, "
            f"acima da meta de {formatar_moeda(meta)}."
        )
    else:
        situacao = (
            f"Faltam **{formatar_moeda(resumo['falta'])}** para bater a meta de "
            f"{formatar_moeda(meta)}."
        )

    entradas = ""
    if resumo["entradas"]:
        linhas = [
            f"- {formatar_moeda(item['valor'])} — {item['descricao'] or 'Lançamento'}"
            + (f" ({formatar_data(item['data'])})" if item["data"] else "")
            for item in resumo["entradas"][:3]
        ]
        entradas = "\n\n**Últimos lançamentos:**\n" + "\n".join(linhas)

    return (
        f"💰 **Caixa total:** {formatar_moeda(total)}\n"
        f"🎯 **Meta:** {formatar_moeda(meta)}\n"
        f"📈 **Progresso:** {resumo['percentual']:.0f}%\n\n"
        f"{situacao}{entradas}"
    )


def _responder_prazos(q: str, resumo: dict) -> str:
    abertas = resumo["abertas"]
    if "hoje" in q:
        itens = sorted(
            [d for d in abertas if d["dias"] == 0], key=lambda d: d["prazo"]
        )
        titulo = "para hoje"
    elif "amanha" in q:
        itens = sorted(
            [d for d in abertas if d["dias"] == 1], key=lambda d: d["prazo"]
        )
        titulo = "para amanhã"
    elif "mes" in q:
        hoje = resumo["hoje"]
        itens = sorted(
            [
                d
                for d in abertas
                if d["prazo"]
                and d["prazo"].year == hoje.year
                and d["prazo"].month == hoje.month
            ],
            key=lambda d: d["prazo"],
        )
        titulo = "deste mês"
    elif "semana" in q:
        itens = resumo["vencendo"]
        titulo = "dos próximos 7 dias"
    else:
        itens = resumo["proximas"]
        titulo = "próximos"

    blocos = []
    if resumo["atrasadas"] and ("semana" in q or "proxim" in q or "prazo" in q):
        blocos.append(
            "🚨 **Atrasadas:**\n" + _lista(resumo["atrasadas"], limite=4)
        )

    if itens:
        blocos.append(f"⏰ **Prazos {titulo}:**\n" + _lista(itens, limite=7))
    elif not blocos:
        blocos.append(f"Nenhum prazo {titulo}. Tudo em dia por aqui! 🌿")

    return "\n\n".join(blocos)


def _responder_pessoa(nome: str, resumo: dict) -> str:
    itens = [
        d
        for d in resumo["demandas"]
        if normalizar(d["responsavel"]) == normalizar(nome)
    ]
    abertas = [d for d in itens if d["categoria"] != "Concluída"]
    concluidas = [d for d in itens if d["categoria"] == "Concluída"]
    if not itens:
        return f"Não encontrei demandas para **{nome}**."

    atrasadas = [d for d in abertas if (d["dias"] or 0) < 0]
    texto = (
        f"👤 **{nome}** tem **{len(abertas)}** demanda(s) em aberto e "
        f"**{len(concluidas)}** concluída(s)."
    )
    if atrasadas:
        texto += f"\n🚨 {len(atrasadas)} em atraso."
    if abertas:
        texto += "\n\n" + _lista(
            sorted(abertas, key=lambda d: d["prazo"] or date.max), limite=6, mostrar_categoria=True
        )
    return texto


def _ranking_equipe(resumo: dict) -> str:
    dados = resumo["por_responsavel"]
    if not dados:
        return "Ainda não há demandas cadastradas para montar o ranking da equipe."
    ordenado = sorted(
        dados.items(),
        key=lambda par: (par[1]["abertas"], par[1]["atrasadas"]),
        reverse=True,
    )
    linhas = [
        f"- **{nome}**: {info['abertas']} em aberto"
        + (f", {info['atrasadas']} atrasada(s)" if info["atrasadas"] else "")
        + f" • {info['concluidas']} concluída(s)"
        for nome, info in ordenado
    ]
    return "👥 **Panorama da equipe:**\n" + "\n".join(linhas)


def _buscar_demanda(q: str, resumo: dict) -> list[dict]:
    tokens = [
        t for t in re.findall(r"[a-z0-9]{3,}", q) if t not in STOPWORDS
    ]
    if not tokens:
        return []
    pontuados = []
    for item in resumo["demandas"]:
        texto = normalizar(
            " ".join(
                [item["titulo"], item["descricao"], item["responsavel"], item["categoria"]]
            )
        )
        pontos = sum(1 for token in tokens if token in texto)
        if pontos:
            pontuados.append((pontos, item))
    pontuados.sort(key=lambda par: (-par[0], par[1]["prazo"] or date.max))
    return [item for _, item in pontuados[:3]]


def _responder_resumo(resumo: dict) -> str:
    urgente = ""
    if resumo["atrasadas"]:
        urgente = (
            "\n\n🚨 **Prioridade agora:** "
            f"{resumo['atrasadas'][0]['titulo']} "
            f"({_quando(resumo['atrasadas'][0])}, "
            f"responsável {resumo['atrasadas'][0]['responsavel'] or 'não informado'})."
        )
    return f"🌱 **Panorama de {formatar_data(resumo['hoje'])}**\n\n" + _resumo_rapido(
        resumo
    ) + urgente


def responder(pergunta: str, resumo: dict, nome: str = "por aí") -> str:
    """Responde uma pergunta em linguagem natural usando os dados atuais."""
    q = normalizar(pergunta)
    if not q:
        return "Escreva sua pergunta que eu consulto os dados da Sustenta. 🌱"

    # Saudação curta
    if len(q.split()) <= 6 and re.search(
        r"\b(oi|ola|opa|eai|e ai|bom dia|boa tarde|boa noite|tudo bem)\b", q
    ):
        return (
            f"Oi, {nome}! 👋 Eu sou a **Liv**, assistente da Sustenta. "
            "Posso falar sobre metas, prazos, demandas e equipe. O que você quer saber?"
        )

    # Ajuda / capacidades
    if re.search(r"\b(ajuda|comandos|o que voce faz|como funciona|o que sabe|pode fazer)\b", q):
        return (
            "Eu consigo responder coisas como:\n\n"
            "- 📊 *Resumo geral* — números de demandas e metas\n"
            "- ⏰ *Quais prazos estão vencendo?* / *o que vence hoje?*\n"
            "- 🚨 *Quais demandas estão atrasadas?*\n"
            "- 🎯 *Quanto falta para a meta?* / *como está o caixa?*\n"
            "- 👤 *Quais demandas da Isabella?* / *panorama da equipe*\n"
            "- 🔎 *Como está a demanda [nome]?*\n\n"
            "É só perguntar com suas palavras. 💬"
        )

    # Atrasadas
    if re.search(r"\b(atrasad\w*|vencid\w*|passou do prazo|fora do prazo)\b", q):
        if not resumo["atrasadas"]:
            return "Boa notícia: nenhuma demanda está atrasada. 🎉"
        return (
            f"🚨 Existem **{len(resumo['atrasadas'])}** demanda(s) com o prazo vencido:\n\n"
            + _lista(resumo["atrasadas"], limite=8, mostrar_categoria=True)
        )

    # Prazos / agenda
    if re.search(
        r"\b(vencend\w*|vencer|vence|prazos?|proxim\w*|semana|hoje|amanha|agenda|calendario)\b",
        q,
    ):
        return _responder_prazos(q, resumo)

    # Metas / financeiro
    if re.search(
        r"\b(meta|metas|caixa|falta|faturamento|receita|dinheiro|financeir\w*|entradas?|quanto)\b",
        q,
    ):
        return _responder_meta(resumo)

    # Nome de responsável citado na pergunta (nome completo ou primeiro nome)
    nomes: dict[str, str] = {}
    for item in resumo["demandas"]:
        if item["responsavel"]:
            nomes.setdefault(normalizar(item["responsavel"]), item["responsavel"])
    encontrados = []
    for chave, original in nomes.items():
        partes = [p for p in chave.split() if len(p) >= 4]
        if re.search(rf"\b{re.escape(chave)}\b", q) or any(
            re.search(rf"\b{re.escape(parte)}\b", q) for parte in partes
        ):
            encontrados.append(original)
    if encontrados:
        return "\n\n".join(
            _responder_pessoa(nome, resumo) for nome in encontrados[:3]
        )

    # Equipe / responsáveis
    if re.search(r"\b(equipe|responsaveis?|quem esta com|ranking|carga)\b", q):
        return _ranking_equipe(resumo)

    # Demandas concluídas
    if re.search(r"\b(concluid\w*|finalizad\w*|entregues?|feitas?)\b", q):
        if not resumo["concluidas"]:
            return "Ainda não há demandas concluídas registradas."
        return (
            f"✅ Temos **{len(resumo['concluidas'])}** demanda(s) concluída(s):\n\n"
            + _lista(resumo["concluidas"], limite=8, mostrar_categoria=True)
        )

    # Ideias e parcerias
    if re.search(r"\b(parcerias?|ideias?|prospect\w*)\b", q):
        if not resumo["parcerias"]:
            return "Não há ideias ou parcerias registradas no momento."
        return (
            f"🤝 Temos **{len(resumo['parcerias'])}** ideia(s)/parceria(s):\n\n"
            + _lista(resumo["parcerias"], limite=8, mostrar_categoria=True)
        )

    # Demandas pendentes
    if re.search(r"\b(pendent\w*|abert\w*|a fazer|em andamento|andamento|backlog)\b", q):
        if not resumo["abertas"]:
            return "Não há demandas em aberto. Tudo concluído! 🎉"
        return (
            f"⏳ Existem **{len(resumo['abertas'])}** demanda(s) em aberto:\n\n"
            + _lista(resumo["proximas"], limite=8, mostrar_categoria=True)
        )

    # Busca por uma demanda específica
    encontradas = _buscar_demanda(q, resumo)
    if encontradas:
        blocos = []
        for item in encontradas:
            bloco = (
                f"{ICONES.get(item['categoria'], '•')} **{item['titulo']}**\n"
                f"👤 {item['responsavel'] or 'Sem responsável'} • "
                f"📅 {formatar_data(item['prazo'])} ({_quando(item)})\n"
                f"🏷️ {item['categoria']}"
            )
            if item["descricao"]:
                bloco += f"\n📝 {item['descricao']}"
            blocos.append(bloco)
        return "Encontrei isto para você:\n\n" + "\n\n".join(blocos)

    # Resumo geral
    if re.search(
        r"\b(resumo|geral|visao|status|panorama|dashboard|numeros|situacao|como estamos|como esta)\b",
        q,
    ):
        return _responder_resumo(resumo)

    # Fallback
    return (
        "Não entendi bem essa. 🤔 Mas posso ajudar com:\n\n"
        "- *Quanto falta para a meta?*\n"
        "- *Quais prazos vencem esta semana?*\n"
        "- *Quais demandas estão atrasadas?*\n"
        "- *Quais demandas da Isabella?*\n"
        "- *Resumo geral*\n\n"
        "Tente reformular usando uma dessas ideias. 🌱"
    )


SUGESTOES = [
    "Resumo geral",
    "Quais prazos vencem esta semana?",
    "Quanto falta para a meta?",
    "Quais demandas estão atrasadas?",
]


def _iniciar_historico(resumo: dict) -> None:
    st.session_state.liv_historico = [
        {
            "role": "assistant",
            "content": (
                "Oi! 🌱 Eu sou a **Liv**, a assistente da Sustenta. "
                "Consultei os dados agora e este é o panorama:\n\n"
                + _resumo_rapido(resumo)
                + "\n\nPergunte sobre prazos, demandas, metas ou equipe."
            ),
        }
    ]


def _adicionar(pergunta: str, resumo: dict, nome: str) -> None:
    st.session_state.liv_historico.append({"role": "user", "content": pergunta})
    st.session_state.liv_historico.append(
        {"role": "assistant", "content": responder(pergunta, resumo, nome)}
    )


def render_liv(resumo: dict, nome_usuario: str = "Equipe") -> None:
    """Desenha a interface de conversa da Liv dentro de uma aba."""
    if "liv_historico" not in st.session_state:
        _iniciar_historico(resumo)

    topo, acao = st.columns([5, 1])
    with topo:
        st.markdown("## 🤖 Liv — Assistente da Sustenta")
        st.caption(
            "Pergunte em linguagem natural sobre metas, prazos, demandas e equipe. "
            "A Liv responde com os dados atuais do painel."
        )
    with acao:
        st.write("")
        if st.button("🧹 Limpar conversa", use_container_width=True):
            _iniciar_historico(resumo)
            st.rerun()

    with st.container(height=430, border=True):
        for mensagem in st.session_state.liv_historico:
            avatar = "🌱" if mensagem["role"] == "assistant" else "🧑‍💼"
            with st.chat_message(mensagem["role"], avatar=avatar):
                st.markdown(mensagem["content"])

    st.markdown("**Sugestões:**")
    colunas = st.columns(2)
    for indice, sugestao in enumerate(SUGESTOES):
        with colunas[indice % 2]:
            if st.button(
                sugestao,
                key=f"liv_sugestao_{indice}",
                use_container_width=True,
            ):
                _adicionar(sugestao, resumo, nome_usuario)
                st.rerun()

    with st.form("form_liv", clear_on_submit=True):
        campo, enviar = st.columns([5, 1])
        pergunta = campo.text_input(
            "Pergunte à Liv",
            placeholder="Ex.: quais prazos vencem esta semana?",
            label_visibility="collapsed",
        )
        enviado = enviar.form_submit_button("Enviar", use_container_width=True)

    if enviado:
        if pergunta.strip():
            _adicionar(pergunta.strip(), resumo, nome_usuario)
            st.rerun()
        else:
            st.warning("Escreva uma pergunta para a Liv.")
