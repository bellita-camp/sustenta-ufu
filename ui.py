"""Identidade visual do painel da Sustenta.

Concentra a paleta, o CSS global, os ícones em SVG e os componentes de
interface usados pelo app. Nada aqui depende de emojis: os símbolos são
traçados vetoriais próprios ou ícones Material do próprio Streamlit.
"""

from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path
from typing import Iterable

import streamlit as st

RAIZ = Path(__file__).resolve().parent
ASSETS = RAIZ / "assets"

VERDE_900 = "#0B2A1E"
VERDE_800 = "#103A29"
VERDE_700 = "#17553B"
VERDE_600 = "#1F6B4A"
VERDE_500 = "#2F8F63"
VERDE_400 = "#4FAF7C"
VERDE_300 = "#8FD4AE"
VERDE_200 = "#C8EAD7"
VERDE_100 = "#E4F5EB"
VERDE_50 = "#F3F9F4"
TINTA = "#0F2A21"
TINTA_2 = "#557064"
LINHA = "#E1EBE3"
AMBAR = "#D9912F"
VERMELHO = "#BC4B4B"
CIANO = "#1C9CAF"


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------
@lru_cache(maxsize=8)
def _data_uri(caminho: str, mime: str) -> str:
    dados = (ASSETS / caminho).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(dados).decode()}"


def logo_uri() -> str:
    return _data_uri("logo_sustenta.png", "image/png")


def liv_uri() -> str:
    return _data_uri("liv.svg", "image/svg+xml")


def logo_path() -> str:
    return str(ASSETS / "logo_sustenta.png")


def liv_path() -> str:
    return str(ASSETS / "liv.svg")


# ---------------------------------------------------------------------------
# Ícones (traçados estilo linha, 24x24)
# ---------------------------------------------------------------------------
_ICONES: dict[str, str] = {
    "dashboard": (
        '<rect x="3" y="3" width="7" height="8" rx="2"/>'
        '<rect x="14" y="3" width="7" height="5" rx="2"/>'
        '<rect x="14" y="12" width="7" height="9" rx="2"/>'
        '<rect x="3" y="15" width="7" height="6" rx="2"/>'
    ),
    "bell": (
        '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/>'
        '<path d="M10 21h4"/>'
    ),
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "calendar": (
        '<rect x="3" y="5" width="18" height="16" rx="2"/>'
        '<path d="M16 3v4M8 3v4M3 11h18"/>'
    ),
    "user": (
        '<circle cx="12" cy="8" r="4"/>'
        '<path d="M4 21c0-4 3.6-6.5 8-6.5s8 2.5 8 6.5"/>'
    ),
    "users": (
        '<circle cx="9" cy="8" r="3.5"/>'
        '<path d="M2.5 20c0-3.5 3-5.5 6.5-5.5s6.5 2 6.5 5.5"/>'
        '<path d="M16.5 4.8a3.5 3.5 0 0 1 0 6.6M18 14.8c2.2.6 3.5 2.3 3.5 4.7"/>'
    ),
    "check": '<path d="m4.5 12.5 5 5 10-11"/>',
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="m8 12.2 2.7 2.7 5.5-5.7"/>',
    "alert": (
        '<path d="M10.3 3.9 2.5 17.4A1.8 1.8 0 0 0 4 20h16a1.8 1.8 0 0 0 1.5-2.6L13.7 3.9a2 2 0 0 0-3.4 0Z"/>'
        '<path d="M12 9v4.5M12 17h.01"/>'
    ),
    "target": (
        '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/>'
        '<circle cx="12" cy="12" r="1" fill="currentColor" stroke="none"/>'
    ),
    "wallet": (
        '<rect x="3" y="6" width="18" height="14" rx="2.5"/>'
        '<path d="M3 10h18M16 14h2"/>'
        '<path d="M6 6V5a2 2 0 0 1 2.6-1.9L18 6"/>'
    ),
    "chart": (
        '<path d="M4 20V4M4 20h16"/>'
        '<path d="M8 16v-4M12 16V8M16 16v-6M20 16v-2"/>'
    ),
    "sparkles": (
        '<path d="m12 3 1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8L12 3Z"/>'
        '<path d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>'
        '<path d="m5 14 .7 1.6 1.8.7-1.8.7L5 18.6l-.7-1.6-1.8-.7 1.8-.7L5 14Z"/>'
    ),
    "message": (
        '<path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l2.4-3.2A8.5 8.5 0 1 1 21 11.5Z"/>'
        '<path d="M8 11.5h.01M12 11.5h.01M16 11.5h.01"/>'
    ),
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "trash": (
        '<path d="M4 7h16M9 7V5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5v2"/>'
        '<path d="M6.5 7 7.4 20h9.2l.9-13M10 11v5M14 11v5"/>'
    ),
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m4 7 8 6 8-6"/>',
    "shield": (
        '<path d="M12 3 5 5.7v5.2c0 4.6 2.9 8 7 10.1 4.1-2.1 7-5.5 7-10.1V5.7L12 3Z"/>'
        '<path d="m9 12 2 2 4-4.5"/>'
    ),
    "logout": (
        '<path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4"/>'
        '<path d="M10 8l-4 4 4 4M6 12h10"/>'
    ),
    "refresh": (
        '<path d="M20 7v5h-5"/>'
        '<path d="M19.2 12a7.5 7.5 0 1 0-1.8 6.3"/>'
    ),
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "download": '<path d="M12 3v12M7.5 10.5 12 15l4.5-4.5"/><path d="M4 20h16"/>',
    "edit": (
        '<path d="M4 20h4.5L20 8.5a2.1 2.1 0 0 0-3-3L5.5 17 4 20Z"/>'
        '<path d="m14.5 7 3 3"/>'
    ),
    "leaf": (
        '<path d="M20 4c-8.5-1-15 4-15 10a6 6 0 0 0 6 6c6 0 10-6.5 9-16Z"/>'
        '<path d="M8 21c.5-5 3.5-9 8-11"/>'
    ),
    "droplet": '<path d="M12 3.5S5.5 10 5.5 15a6.5 6.5 0 0 0 13 0C18.5 10 12 3.5 12 3.5Z"/>',
    "arrow_right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "lock": (
        '<rect x="4.5" y="10" width="15" height="11" rx="2.5"/>'
        '<path d="M8 10V7a4 4 0 0 1 8 0v3M12 15v2"/>'
    ),
    "building": (
        '<path d="M4 21V5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v16"/>'
        '<path d="M15 9h3a2 2 0 0 1 2 2v10M2 21h20M8 7h3M8 11h3M8 15h3"/>'
    ),
    "filter": '<path d="M3 5h18l-7 8v6l-4 2v-8L3 5Z"/>',
    "timer": '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 1.5M9 2h6"/>',
    "trending": '<path d="m3 17 6-6 4 4 7-8"/><path d="M15 7h5v5"/>',
    "book": (
        '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5v-16Z"/>'
        '<path d="M4 19a2.5 2.5 0 0 1 2.5-2.5H20"/>'
    ),
    "send": '<path d="m22 2-7 20-4-9-9-4 20-7Z"/><path d="M22 2 11 13"/>',
    "coins": (
        '<ellipse cx="9" cy="6.5" rx="6" ry="3"/>'
        '<path d="M3 6.5v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/>'
        '<path d="M3 11.5v5c0 1.7 2.7 3 6 3 1.5 0 2.9-.3 4-.8"/>'
        '<ellipse cx="16" cy="14" rx="5" ry="2.5"/>'
        '<path d="M11 14v4.5c0 1.4 2.2 2.5 5 2.5s5-1.1 5-2.5V14"/>'
    ),
}


def icon(nome: str, tamanho: int = 16, classe: str = "") -> str:
    """Devolve um SVG inline consistente com a interface."""
    conteudo = _ICONES.get(nome, _ICONES["leaf"])
    cls = f' class="{classe}"' if classe else ""
    return (
        f'<svg{cls} width="{tamanho}" height="{tamanho}" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.7" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f"{conteudo}</svg>"
    )


# ---------------------------------------------------------------------------
# CSS global
# ---------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Sora:wght@500;600;700;800&display=swap');

:root {
  --verde-900:#0B2A1E;
  --verde-800:#103A29;
  --verde-700:#17553B;
  --verde-600:#1F6B4A;
  --verde-500:#2F8F63;
  --verde-400:#4FAF7C;
  --verde-300:#8FD4AE;
  --verde-200:#C8EAD7;
  --verde-100:#E4F5EB;
  --verde-50:#F3F9F4;
  --tinta:#0F2A21;
  --tinta-2:#557064;
  --linha:#E1EBE3;
  --branco:#FFFFFF;
  --sombra:0 18px 40px -30px rgba(15,42,33,.45);
}

html, body, [class*="css"] {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
  background:
    radial-gradient(900px 460px at 8% -8%, #E3F3E8 0%, rgba(227,243,232,0) 62%),
    radial-gradient(760px 420px at 100% 0%, #EDF7F0 0%, rgba(237,247,240,0) 58%),
    #F6FAF7;
}

[data-testid="stAppViewContainer"] > .main { background: transparent; }

.main .block-container {
  max-width: 1280px;
  padding: 2.1rem 2.6rem 4.5rem;
}

header[data-testid="stHeader"] {
  background: transparent;
  height: 2.6rem;
}
#MainMenu, footer, .stDeployButton,
[data-testid="stAppDeployButton"],
[data-testid="stToolbarActions"] { display: none !important; }
[data-testid="stToolbar"] { background: transparent !important; }
[data-testid="stHeaderActionElements"] { display: none !important; }

h1, h2, h3, h4, h5 {
  font-family: 'Sora', 'Inter', sans-serif !important;
  color: var(--tinta);
  letter-spacing: -0.025em;
}

p, li, label, span, div { color: inherit; }

[data-testid="stCaptionContainer"] p,
.stCaption, small {
  color: var(--tinta-2) !important;
  font-size: .82rem !important;
}

a { color: var(--verde-600); }

/* ----------------------------- Sidebar ----------------------------- */
section[data-testid="stSidebar"] {
  background:
    radial-gradient(340px 220px at 30% 0%, rgba(79,175,124,.16) 0%, rgba(79,175,124,0) 68%),
    linear-gradient(178deg, #0C2B1F 0%, #0A251A 55%, #071D14 100%);
  border-right: 1px solid rgba(255,255,255,.06);
}
section[data-testid="stSidebar"] > div { background: transparent; }
[data-testid="stSidebarHeader"] { padding: 1.1rem 1.15rem .35rem; }
[data-testid="stSidebarLogo"] {
  height: 2.6rem !important;
  width: 2.6rem !important;
  max-height: 2.6rem !important;
  object-fit: contain;
  background: #FFFFFF;
  border-radius: 11px;
  padding: 3px;
}
[data-testid="stSidebarCollapseButton"] { visibility: visible !important; }
[data-testid="stSidebarCollapseButton"] button {
  color: #9ED3B4 !important;
  visibility: visible !important;
}
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"] { color: #9ED3B4 !important; }

[data-testid="stExpandSidebarButton"] {
  display: inline-flex !important;
  visibility: visible !important;
  align-items: center;
  justify-content: center;
  width: 2rem !important;
  height: 2rem !important;
  margin: .55rem !important;
  border-radius: 10px !important;
  background: #0B2A1E !important;
  border: 1px solid rgba(255,255,255,.14) !important;
  color: #DFF5E6 !important;
  box-shadow: 0 6px 16px -12px rgba(11,42,30,.7);
}
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {
  color: #DFF5E6 !important;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] div { color: #D8EDE0; }

[data-testid="stSidebar"] hr {
  border-color: rgba(255,255,255,.09);
  margin: 1rem 0;
}

.side-brand {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: .2rem 1.15rem 1rem;
}
.side-brand strong {
  font-family: 'Sora', sans-serif;
  font-size: 1.12rem;
  font-weight: 700;
  color: #FFFFFF;
  letter-spacing: -.02em;
}
.side-brand span {
  font-size: .68rem;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: #8FCBA8 !important;
  font-weight: 600;
}

.user-card {
  display: flex;
  align-items: center;
  gap: .7rem;
  margin: .2rem 1rem 1rem;
  padding: .75rem .8rem;
  border-radius: 14px;
  background: rgba(255,255,255,.055);
  border: 1px solid rgba(255,255,255,.08);
}
.user-avatar {
  width: 38px; height: 38px; flex: 0 0 38px;
  border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(145deg, #8FD4AE, #2F8F63);
  color: #062417 !important;
  font-family: 'Sora', sans-serif;
  font-weight: 700;
  font-size: .78rem;
  letter-spacing: .02em;
}
.user-meta { min-width: 0; display: flex; flex-direction: column; gap: 2px; flex: 1; }
.user-meta b {
  color: #FFFFFF;
  font-size: .84rem;
  font-weight: 600;
  white-space: normal;
  overflow-wrap: anywhere;
}
.user-meta span {
  color: #92C7A9 !important;
  font-size: .65rem;
  white-space: normal;
  overflow-wrap: anywhere;
}
.user-role {
  margin-left: auto;
  font-size: .58rem;
  font-weight: 700;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: #BDEBCB !important;
  background: rgba(79,175,124,.18);
  border: 1px solid rgba(143,212,174,.30);
  padding: .2rem .42rem;
  border-radius: 999px;
}

.side-label {
  padding: 0 1.15rem .45rem;
  font-size: .62rem;
  letter-spacing: .16em;
  text-transform: uppercase;
  color: #7DB894 !important;
  font-weight: 700;
}

[data-testid="stSidebar"] .stButton > button {
  width: 100%;
  justify-content: flex-start;
  gap: .6rem;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: #C9E4D4 !important;
  font-weight: 500;
  font-size: .84rem;
  padding: .52rem .75rem;
  min-height: 2.45rem;
  transition: background .16s ease, color .16s ease, border-color .16s ease;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: rgba(255,255,255,.07);
  border-color: rgba(255,255,255,.07);
  color: #FFFFFF !important;
}
[data-testid="stSidebar"] .stButton > button [data-testid="stIconMaterial"] { color: #8FD4AE !important; }
[data-testid="stSidebar"] .stButton > button p { color: inherit !important; }
[data-testid="stSidebar"] .stButton > button > div {
  width: 100%;
  justify-content: flex-start;
}
[data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] {
  text-align: left;
}

.toast, [data-testid="stToast"], [data-testid="stToastContainer"], .stToast {
  display: none !important;
}

[data-testid="stSidebar"] button[kind="primary"],
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, #2F8F63, #1F6B4A) !important;
  border-color: rgba(143,212,174,.34) !important;
  color: #FFFFFF !important;
  box-shadow: 0 10px 22px -16px #000000;
  font-weight: 600;
}
[data-testid="stSidebar"] button[kind="primary"] [data-testid="stIconMaterial"],
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"] {
  color: #FFFFFF !important;
}

.side-alert {
  display: flex; align-items: center; gap: .55rem;
  margin: .2rem 1rem 1rem;
  padding: .6rem .75rem;
  border-radius: 11px;
  background: rgba(217,145,47,.10);
  border: 1px solid rgba(217,145,47,.25);
  color: #F3D9A9 !important;
  font-size: .73rem;
  line-height: 1.35;
}
.side-alert svg { flex: 0 0 auto; color: #E8B65F; }

/* ----------------------------- Botões ----------------------------- */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
  border-radius: 10px;
  border: 1px solid #D8E6DC;
  background: #FFFFFF;
  color: #174532;
  font-weight: 600;
  font-size: .84rem;
  padding: .5rem .9rem;
  min-height: 2.45rem;
  box-shadow: 0 1px 2px rgba(15,42,33,.03);
  transition: all .16s ease;
}
.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
  border-color: #9CC9AD;
  background: #F6FBF7;
  color: #0B2A1E;
}
.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible {
  box-shadow: 0 0 0 3px rgba(79,175,124,.22);
}

.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
.stDownloadButton > button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, #1F6B4A, #17553B);
  border-color: #17553B;
  color: #FFFFFF;
  box-shadow: 0 10px 22px -16px rgba(11,42,30,.75);
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: linear-gradient(135deg, #2F8F63, #1F6B4A);
  border-color: #1F6B4A;
  color: #FFFFFF;
}

[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: linear-gradient(135deg, #1F6B4A, #17553B) !important;
  border-color: #17553B !important;
  color: #FFFFFF !important;
  box-shadow: 0 10px 22px -16px rgba(11,42,30,.75);
}
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"]:hover,
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: linear-gradient(135deg, #2F8F63, #1F6B4A) !important;
  border-color: #1F6B4A !important;
  color: #FFFFFF !important;
}
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] [data-testid="stIconMaterial"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] [data-testid="stIconMaterial"] {
  color: #FFFFFF !important;
}

/* ----------------------------- Inputs ----------------------------- */
[data-testid="stWidgetLabel"] p {
  color: #355646;
  font-size: .80rem !important;
  font-weight: 600;
}
div[data-baseweb="input"],
div[data-baseweb="base-input"],
div[data-baseweb="select"] > div,
.stTextArea textarea,
.stDateInput div[data-baseweb="input"] {
  background: #FFFFFF !important;
  border-radius: 10px !important;
  border: 1px solid #D8E6DC !important;
  box-shadow: none !important;
}
div[data-baseweb="input"]:focus-within,
div[data-baseweb="select"] > div:focus-within,
.stTextArea textarea:focus {
  border-color: #4FAF7C !important;
  box-shadow: 0 0 0 3px rgba(79,175,124,.14) !important;
}
div[data-baseweb="input"] input,
div[data-baseweb="select"] input,
.stTextArea textarea {
  color: #173B2C !important;
  font-size: .88rem;
}
div[data-baseweb="popover"] ul { border-radius: 12px; }

div[data-testid="stForm"] {
  background: #FFFFFF;
  border: 1px solid var(--linha);
  border-radius: 18px;
  padding: 1.35rem 1.4rem .7rem;
  box-shadow: var(--sombra);
}

/* ----------------------------- Tabs ----------------------------- */
[data-baseweb="tab-list"],
[role="tablist"] {
  gap: .25rem;
  background: #EDF5EF;
  padding: .25rem;
  border-radius: 12px;
  width: fit-content;
}
[data-baseweb="tab"],
[role="tab"] {
  border-radius: 9px;
  padding: .45rem 1rem;
  color: #4E6B5F !important;
  font-weight: 600;
  font-size: .84rem;
}
[data-baseweb="tab"][aria-selected="true"],
[role="tab"][aria-selected="true"] {
  background: #FFFFFF;
  color: #17553B !important;
  box-shadow: 0 2px 8px -4px rgba(15,42,33,.30);
}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none; }
[data-testid="stTabHighlight"] { display: none !important; }

/* ----------------------------- Métricas ----------------------------- */
div[data-testid="stMetric"] {
  position: relative;
  overflow: hidden;
  background: #FFFFFF;
  border: 1px solid var(--linha);
  border-radius: 18px;
  padding: 1.1rem 1.2rem 1.05rem;
  box-shadow: var(--sombra);
}
div[data-testid="stMetric"]::before {
  content: "";
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 4px;
  background: linear-gradient(180deg, #8FD4AE, #2F8F63);
}
div[data-testid="stMetricLabel"] {
  font-size: .72rem !important;
  font-weight: 700 !important;
  letter-spacing: .075em;
  text-transform: uppercase;
  color: #66816F !important;
}
div[data-testid="stMetricLabel"] p {
  font-size: .71rem !important;
  font-weight: 700 !important;
  letter-spacing: .07em;
  text-transform: uppercase;
  color: #66816F !important;
}
div[data-testid="stMetricLabel"] > div { gap: .35rem; align-items: center; }
div[data-testid="stMetricLabel"] [data-testid="stMetricIcon"] { color: #2F8F63 !important; }
div[data-testid="stMetricValue"] {
  font-family: 'Sora', sans-serif;
  font-size: 1.65rem;
  font-weight: 700;
  color: var(--tinta);
  letter-spacing: -.035em;
}
div[data-testid="stMetricDelta"] {
  font-size: .72rem;
  color: #4E6B5F;
}

/* ----------------------------- Alertas ----------------------------- */
[data-testid="stAlert"] {
  border-radius: 13px;
  border: 1px solid var(--linha);
  background: #FFFFFF;
  box-shadow: 0 6px 18px -16px rgba(15,42,33,.35);
}
[data-testid="stAlert"] p { font-size: .86rem; }

/* ----------------------------- Expander / code ----------------------------- */
[data-testid="stExpander"] {
  background: #FFFFFF;
  border: 1px solid var(--linha) !important;
  border-radius: 14px;
  box-shadow: 0 6px 18px -18px rgba(15,42,33,.35);
}
[data-testid="stExpander"] summary { font-weight: 600; }
[data-testid="stCode"] {
  border-radius: 12px;
  border: 1px solid var(--linha);
}
[data-testid="stPlotlyChart"] {
  background: #FFFFFF;
  border: 1px solid var(--linha);
  border-radius: 18px;
  padding: .65rem .75rem .3rem;
  box-shadow: var(--sombra);
}
[data-testid="stDataFrame"], [data-testid="stDataEditor"] {
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--linha) !important;
}

/* ----------------------------- Chat ----------------------------- */
[data-testid="stChatMessage"] {
  background: #FFFFFF;
  border: 1px solid var(--linha);
  border-radius: 16px;
  padding: 1rem 1.1rem;
  box-shadow: 0 8px 22px -22px rgba(15,42,33,.45);
}
[data-testid="stChatMessage"] [data-testid="stChatMessageAvatarCustom"] {
  background: #E9F6EC;
  border: 1px solid #D4EBD9;
}
[data-testid="stChatMessageContent"] p { color: #203D31; font-size: .9rem; }
[data-testid="stChatInput"] {
  border-radius: 14px;
  border: 1px solid var(--linha);
  background: #FFFFFF;
}

/* ----------------------------- Componentes próprios ----------------------------- */
.brand-hero {
  position: relative;
  overflow: hidden;
  border-radius: 26px;
  padding: 2rem 2.2rem;
  margin-bottom: 1.5rem;
  color: #FFFFFF;
  background:
    radial-gradient(600px 260px at 85% 10%, rgba(143,212,174,.20) 0%, rgba(143,212,174,0) 66%),
    linear-gradient(118deg, #0A281C 0%, #123F2D 58%, #1B5C41 100%);
  box-shadow: 0 26px 60px -40px rgba(11,42,30,.75);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
}
.brand-hero::after {
  content: "";
  position: absolute;
  width: 420px; height: 420px;
  right: -140px; top: -180px;
  border-radius: 50%;
  border: 1px solid rgba(255,255,255,.09);
  box-shadow: 0 0 0 42px rgba(255,255,255,.025), 0 0 0 92px rgba(255,255,255,.018);
  pointer-events: none;
}
.hero-copy { position: relative; z-index: 2; min-width: 0; }
.hero-eyebrow {
  display: inline-flex; align-items: center; gap: .45rem;
  font-size: .66rem; font-weight: 700;
  letter-spacing: .16em; text-transform: uppercase;
  color: #A9DDBD;
  margin-bottom: .55rem;
}
.hero-eyebrow .dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: #8FD4AE; box-shadow: 0 0 0 4px rgba(143,212,174,.14);
}
.brand-hero h1 {
  margin: 0;
  font-size: clamp(1.55rem, 2.6vw, 2.15rem);
  line-height: 1.12;
  font-weight: 700;
  color: #FFFFFF !important;
  letter-spacing: -.035em;
}
.brand-hero .hero-sub {
  margin: .55rem 0 0;
  max-width: 660px;
  color: rgba(228,245,235,.76) !important;
  font-size: .88rem;
  line-height: 1.55;
}
.hero-chips { display: flex; flex-wrap: wrap; gap: .45rem; margin-top: 1.05rem; }
.hero-chip {
  display: inline-flex; align-items: center; gap: .38rem;
  padding: .32rem .62rem;
  border-radius: 999px;
  background: rgba(255,255,255,.075);
  border: 1px solid rgba(255,255,255,.10);
  color: #DDF3E5 !important;
  font-size: .71rem;
  font-weight: 500;
  backdrop-filter: blur(6px);
}
.hero-chip svg { color: #8FD4AE; }
.hero-mark { position: relative; z-index: 2; flex: 0 0 auto; }
.hero-icon-tile {
  width: 78px; height: 78px;
  border-radius: 22px;
  display: flex; align-items: center; justify-content: center;
  color: #DFF5E6;
  background: rgba(255,255,255,.075);
  border: 1px solid rgba(255,255,255,.13);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.12);
}
.hero-logo-tile {
  width: 92px; height: 92px;
  border-radius: 24px;
  background: rgba(255,255,255,.94);
  display: flex; align-items: center; justify-content: center;
  padding: 14px;
  box-shadow: 0 18px 40px -22px rgba(0,0,0,.55);
}
.hero-logo-tile img { width: 100%; height: 100%; object-fit: contain; }

.sec-head {
  display: flex; align-items: flex-start; gap: .7rem;
  margin: 1.5rem 0 .85rem;
}
.sec-icon {
  width: 34px; height: 34px; flex: 0 0 34px;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  color: #1F6B4A;
  background: #E4F5EB;
  border: 1px solid #D2EBDC;
}
.sec-head h3 {
  margin: 0;
  font-size: 1.02rem;
  font-weight: 700;
  color: #12362A;
  line-height: 1.3;
}
.sec-head p {
  margin: .15rem 0 0;
  color: #667F72;
  font-size: .78rem;
  line-height: 1.4;
}

.card-item {
  position: relative;
  background: #FFFFFF;
  border: 1px solid var(--linha);
  border-left: 4px solid #4FAF7C;
  border-radius: 14px;
  padding: .95rem 1.1rem;
  margin-bottom: .65rem;
  box-shadow: 0 10px 26px -26px rgba(15,42,33,.45);
}
.card-item h4 {
  margin: .35rem 0 .28rem;
  font-size: .95rem;
  font-weight: 600;
  color: #14382A;
}
.card-item p { margin: 0 0 .4rem; color: #557064; font-size: .81rem; line-height: 1.45; }
.card-meta {
  display: flex; flex-wrap: wrap; gap: .9rem;
  color: #5E7A6B; font-size: .73rem;
}
.card-meta span { display: inline-flex; align-items: center; gap: .3rem; }
.card-meta svg { color: #4FAF7C; }

.badge {
  display: inline-flex; align-items: center; gap: .3rem;
  background: #E4F5EB;
  color: #1F6B4A;
  padding: .22rem .52rem;
  border-radius: 999px;
  font-size: .64rem;
  font-weight: 700;
  letter-spacing: .025em;
  border: 1px solid #D2EBDC;
}
.badge-atraso { background: #FBE9E9; color: #A13B3B; border-color: #F3D3D3; }
.badge-hoje { background: #FCF2DE; color: #92651D; border-color: #F3E2C2; }
.badge-ok { background: #E4F5EB; color: #1F6B4A; border-color: #D2EBDC; }
.badge-info { background: #E3F4F7; color: #147182; border-color: #CDEBF0; }
.badge-admin { background: #0F3A2A; color: #DDF3E5; border-color: #0F3A2A; }

.alerta {
  border-radius: 14px;
  padding: .85rem 1rem;
  margin-bottom: .55rem;
  border: 1px solid var(--linha);
  border-left-width: 4px;
  background: #FFFFFF;
  box-shadow: 0 8px 20px -22px rgba(15,42,33,.35);
}
.alerta h4 { margin: .1rem 0 .25rem; font-size: .9rem; color: #14382A; }
.alerta p { margin: 0; color: #557064; font-size: .78rem; line-height: 1.45; }
.alerta .tag {
  display: inline-flex; align-items: center; gap: .25rem;
  font-size: .58rem;
  font-weight: 800;
  letter-spacing: .09em;
  text-transform: uppercase;
  padding: .18rem .45rem;
  border-radius: 999px;
}
.alerta-alta { border-left-color: #BC4B4B; }
.alerta-alta .tag { background: #FBE9E9; color: #A13B3B; }
.alerta-media { border-left-color: #D9912F; }
.alerta-media .tag { background: #FCF2DE; color: #92651D; }
.alerta-baixa { border-left-color: #1C9CAF; }
.alerta-baixa .tag { background: #E3F4F7; color: #147182; }
.alerta-sucesso { border-left-color: #2F8F63; }
.alerta-sucesso .tag { background: #E4F5EB; color: #1F6B4A; }
.alerta-vazio {
  background: #F7FBF8;
  border: 1px dashed #BFDECA;
  border-radius: 14px;
  padding: 1.15rem 1.25rem;
  color: #3E6251;
  font-size: .84rem;
}

.empty-state {
  text-align: center;
  padding: 2.2rem 1rem;
  border: 1px dashed #C3DECB;
  border-radius: 18px;
  background: #FBFDFB;
}
.empty-state .empty-icon {
  width: 48px; height: 48px; margin: 0 auto .7rem;
  border-radius: 14px;
  display: flex; align-items: center; justify-content: center;
  color: #2F8F63; background: #E9F6EC;
  border: 1px solid #D4EBD9;
}
.empty-state b { display: block; color: #1B4332; font-family: 'Sora', sans-serif; font-size: .95rem; }
.empty-state span { display: block; margin-top: .25rem; color: #66816F; font-size: .8rem; }

.liv-head {
  display: flex;
  align-items: center;
  gap: 1.1rem;
  padding: 1.35rem 1.5rem;
  margin-bottom: 1.2rem;
  border-radius: 22px;
  background:
    radial-gradient(360px 180px at 84% 20%, rgba(143,212,174,.18) 0%, rgba(143,212,174,0) 70%),
    linear-gradient(118deg, #0A281C 0%, #123F2D 62%, #1B5C41 100%);
  border: 1px solid rgba(255,255,255,.07);
  box-shadow: 0 24px 55px -42px rgba(11,42,30,.8);
}
.liv-head img {
  width: 82px; height: 82px;
  border-radius: 22px;
  background: #FFFFFF;
  padding: 5px;
  box-shadow: 0 16px 30px -20px rgba(0,0,0,.55);
}
.liv-head .liv-copy { min-width: 0; flex: 1; }
.liv-head .liv-kicker {
  font-size: .63rem; letter-spacing: .17em; text-transform: uppercase;
  color: #9FD8B5; font-weight: 700;
}
.liv-head h1 {
  margin: .1rem 0 .15rem;
  font-size: 1.65rem;
  color: #FFFFFF !important;
  letter-spacing: -.035em;
}
.liv-head p {
  margin: 0; color: rgba(225,245,233,.72) !important; font-size: .82rem;
}
.liv-status {
  display: inline-flex; align-items: center; gap: .4rem;
  padding: .32rem .6rem;
  border-radius: 999px;
  font-size: .66rem; font-weight: 600;
  color: #CFF1DA !important;
  background: rgba(143,212,174,.12);
  border: 1px solid rgba(143,212,174,.26);
  white-space: nowrap;
}
.liv-status i {
  width: 6px; height: 6px; border-radius: 50%;
  background: #7DE0A3;
  box-shadow: 0 0 0 3px rgba(125,224,163,.13);
}

.brand-lockup {
  display: flex; align-items: center; gap: .6rem;
  margin-bottom: 1rem;
}
.brand-lockup img { width: 38px; height: 38px; object-fit: contain; }
.brand-lockup strong {
  font-family: 'Sora', sans-serif;
  color: #0F2A21;
  font-size: 1.05rem;
  font-weight: 700;
  letter-spacing: -.02em;
}
.brand-lockup span {
  display: block;
  font-size: .62rem;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: #66816F;
  font-weight: 600;
}

/* ----------------------------- Login ----------------------------- */
.login-brand {
  position: relative;
  overflow: hidden;
  min-height: 610px;
  border-radius: 28px;
  padding: 2.2rem;
  display: flex;
  flex-direction: column;
  color: #FFFFFF;
  background:
    radial-gradient(620px 300px at 80% 0%, rgba(143,212,174,.20) 0%, rgba(143,212,174,0) 64%),
    linear-gradient(150deg, #0A281C 0%, #103A29 55%, #17553B 100%);
  box-shadow: 0 32px 70px -46px rgba(11,42,30,.8);
}
.login-brand::after {
  content: "";
  position: absolute;
  width: 440px; height: 440px;
  right: -150px; bottom: -190px;
  border-radius: 50%;
  border: 1px solid rgba(255,255,255,.09);
  box-shadow: 0 0 0 44px rgba(255,255,255,.025), 0 0 0 96px rgba(255,255,255,.018);
}
.lb-top { display: flex; align-items: center; gap: .7rem; position: relative; z-index: 2; }
.lb-logo {
  width: 46px; height: 46px;
  border-radius: 14px;
  background: #FFFFFF;
  padding: 7px;
}
.lb-logo img { width: 100%; height: 100%; object-fit: contain; }
.lb-word {
  font-family: 'Sora', sans-serif;
  font-size: 1.18rem;
  font-weight: 700;
  letter-spacing: -.025em;
}
.lb-word small {
  display: block;
  font-family: 'Inter', sans-serif;
  font-size: .58rem;
  letter-spacing: .17em;
  text-transform: uppercase;
  color: #9FD8B5 !important;
  font-weight: 600;
}
.lb-copy { position: relative; z-index: 2; margin-top: auto; padding-bottom: 2rem; }
.lb-eyebrow {
  font-size: .64rem;
  letter-spacing: .17em;
  text-transform: uppercase;
  color: #9FD8B5;
  font-weight: 700;
}
.lb-copy h1 {
  margin: .55rem 0 .8rem;
  font-size: clamp(2rem, 3.2vw, 2.75rem);
  line-height: 1.06;
  font-weight: 700;
  color: #FFFFFF !important;
  letter-spacing: -.045em;
}
.lb-copy h1 em {
  font-style: normal;
  color: #8FD4AE;
}
.lb-copy p {
  margin: 0;
  max-width: 360px;
  color: rgba(226,245,234,.72) !important;
  font-size: .88rem;
  line-height: 1.6;
}
.lb-features {
  position: relative; z-index: 2;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: .6rem;
}
.lb-feature {
  display: flex; align-items: center; gap: .55rem;
  padding: .6rem .7rem;
  border-radius: 12px;
  background: rgba(255,255,255,.055);
  border: 1px solid rgba(255,255,255,.075);
  color: rgba(231,247,237,.9) !important;
  font-size: .72rem;
}
.lb-feature svg { color: #8FD4AE; flex: 0 0 auto; }
.lb-foot {
  position: relative; z-index: 2;
  margin-top: 1.3rem;
  font-size: .64rem;
  letter-spacing: .08em;
  color: #83BB9B !important;
}
.auth-intro { padding: .4rem 0 .9rem; }
.auth-intro .kicker {
  font-size: .64rem;
  letter-spacing: .16em;
  text-transform: uppercase;
  color: #2F8F63;
  font-weight: 700;
}
.auth-intro h2 {
  margin: .25rem 0 .35rem;
  font-size: 1.7rem;
  color: #0F2A21;
  letter-spacing: -.04em;
}
.auth-intro p { margin: 0; color: #5E7A6B; font-size: .84rem; line-height: 1.5; }
.auth-note {
  margin-top: .9rem;
  padding: .75rem .85rem;
  border-radius: 12px;
  background: #F3F9F4;
  border: 1px solid #DCEDE2;
  color: #4E6B5F;
  font-size: .73rem;
  line-height: 1.5;
}
.auth-note b { color: #1F6B4A; }

/* ----------------------------- Banco de horas ----------------------------- */
.bh-hint {
  display: flex; align-items: flex-start; gap: .55rem;
  padding: .7rem .85rem;
  border-radius: 12px;
  background: #F3F9F4;
  border: 1px solid #DCEDE2;
  color: #4E6B5F;
  font-size: .76rem;
  line-height: 1.5;
  margin-bottom: .8rem;
}
.bh-hint svg { color: #2F8F63; flex: 0 0 auto; margin-top: .1rem; }

.hours-row {
  display: flex; align-items: center; gap: .75rem;
  padding: .62rem .75rem;
  border-radius: 12px;
  border: 1px solid #E7F0E9;
  background: #FFFFFF;
  margin-bottom: .35rem;
}
.hours-avatar {
  width: 32px; height: 32px; flex: 0 0 32px;
  border-radius: 9px;
  display: flex; align-items: center; justify-content: center;
  background: #E4F5EB; color: #1F6B4A;
  font-family: 'Sora', sans-serif; font-size: .66rem; font-weight: 700;
}
.hours-avatar.project-avatar { color: #2F8F63; background: #EDF8F0; }
.hours-meta { min-width: 105px; display: flex; flex-direction: column; }
.hours-meta.project-meta { min-width: 175px; }
.hours-meta b { color: #173B2C; font-size: .78rem; font-weight: 600; }
.hours-meta span { color: #7B9486; font-size: .64rem; }
.hours-bar { flex: 1; height: 6px; border-radius: 999px; background: #EDF5EF; overflow: hidden; min-width: 40px; }
.hours-bar i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg,#8FD4AE,#2F8F63); }
.hours-total { font-family: 'Sora', sans-serif; font-weight: 700; color: #17553B; font-size: .8rem; min-width: 52px; text-align: right; }

.setup-card {
  border: 1px dashed #CFE3D5;
  border-radius: 18px;
  padding: 1.3rem 1.4rem;
  background: #FBFDFB;
}
.setup-card h4 { margin: 0 0 .3rem; font-size: 1rem; color: #173B2C; }
.setup-card p { margin: 0 0 .8rem; color: #5E7A6B; font-size: .82rem; line-height: 1.5; }

/* ----------------------------- Responsivo ----------------------------- */
@media (max-width: 900px) {
  .main .block-container { padding: 1.4rem 1rem 3rem; }
  .brand-hero { padding: 1.4rem 1.3rem; border-radius: 20px; }
  .hero-mark { display: none; }
  .login-brand { min-height: auto; padding: 1.5rem; }
  .lb-copy { margin-top: 2.2rem; padding-bottom: 1.4rem; }
  .lb-features { grid-template-columns: 1fr; }
  .liv-head { flex-wrap: wrap; }
}
"""


def aplicar_estilo() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Componentes HTML
# ---------------------------------------------------------------------------
def hero(
    titulo: str,
    subtitulo: str = "",
    *,
    eyebrow: str = "Sustenta UFU",
    icone: str = "dashboard",
    chips: Iterable[tuple[str, str]] | None = None,
    com_logo: bool = False,
) -> None:
    """Faixa principal das páginas, no verde escuro da marca."""
    chips_html = ""
    if chips:
        itens = "".join(
            f'<span class="hero-chip">{icon(nome, 13)}{html.escape(texto)}</span>'
            for nome, texto in chips
        )
        chips_html = f'<div class="hero-chips">{itens}</div>'

    if com_logo:
        marca = (
            '<div class="hero-mark"><div class="hero-logo-tile">'
            f'<img src="{logo_uri()}" alt="Sustenta Consultoria"></div></div>'
        )
    else:
        marca = (
            '<div class="hero-mark"><div class="hero-icon-tile">'
            f"{icon(icone, 34)}</div></div>"
        )

    st.markdown(
        f"""
        <div class="brand-hero">
          <div class="hero-copy">
            <div class="hero-eyebrow"><span class="dot"></span>{html.escape(eyebrow)}</div>
            <h1>{html.escape(titulo)}</h1>
            {f'<p class="hero-sub">{html.escape(subtitulo)}</p>' if subtitulo else ''}
            {chips_html}
          </div>
          {marca}
        </div>
        """,
        unsafe_allow_html=True,
    )


def secao(titulo: str, subtitulo: str = "", icone: str = "leaf") -> None:
    st.markdown(
        f"""
        <div class="sec-head">
          <div class="sec-icon">{icon(icone, 17)}</div>
          <div>
            <h3>{html.escape(titulo)}</h3>
            {f'<p>{html.escape(subtitulo)}</p>' if subtitulo else ''}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def vazio(titulo: str, texto: str, icone: str = "leaf") -> None:
    st.markdown(
        f"""
        <div class="empty-state">
          <div class="empty-icon">{icon(icone, 22)}</div>
          <b>{html.escape(titulo)}</b>
          <span>{html.escape(texto)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def iniciais(nome: str) -> str:
    partes = [p for p in (nome or "").split() if p]
    if not partes:
        return "SU"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def usuario_sidebar(nome: str, email: str, admin: bool = False) -> None:
    st.markdown(
        f"""
        <div class="user-card">
          <div class="user-avatar">{html.escape(iniciais(nome))}</div>
          <div class="user-meta">
            <b>{html.escape(nome or 'Membro')}</b>
            <span>{html.escape(email or 'sustenta@ufu.br')}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def alerta_sidebar(quantidade: int) -> None:
    if quantidade <= 0:
        return
    st.markdown(
        f"""
        <div class="side-alert">
          {icon("alert", 15)}
          <span><b>{quantidade}</b> alerta(s) ativo(s). Veja em Notificações.</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def login_brand() -> None:
    st.markdown(
        f"""
        <div class="login-brand">
          <div class="lb-top">
            <div class="lb-logo"><img src="{logo_uri()}" alt="Sustenta Consultoria"></div>
            <div class="lb-word">Sustenta<small>Consultoria Ambiental · UFU</small></div>
          </div>
          <div class="lb-copy">
            <span class="lb-eyebrow">Painel interno da empresa júnior</span>
            <h1>Gestão que<br><em>gera impacto.</em></h1>
            <p>Projetos, pessoas, finanças e banco de horas da Sustenta em um só lugar — com a clareza que a equipe precisa.</p>
          </div>
          <div class="lb-features">
            <div class="lb-feature">{icon("calendar", 16)} Prazos e entregas</div>
            <div class="lb-feature">{icon("chart", 16)} Metas e caixa</div>
            <div class="lb-feature">{icon("timer", 16)} Banco de horas</div>
            <div class="lb-feature">{icon("sparkles", 16)} Liv, a assistente</div>
          </div>
          <div class="lb-foot">sustentaconsultoria.com</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def auth_intro() -> None:
    st.markdown(
        """
        <div class="auth-intro">
          <span class="kicker">Acesso da equipe</span>
          <h2>Bem-vindo de volta</h2>
          <p>Entre com seu e-mail individual e a senha da diretoria para abrir o painel.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def liv_header() -> None:
    st.markdown(
        f"""
        <div class="liv-head">
          <img src="{liv_uri()}" alt="Liv, a assistente da Sustenta">
          <div class="liv-copy">
            <span class="liv-kicker">Assistente da Sustenta</span>
            <h1>Liv</h1>
            <p>Pergunte sobre prazos, metas, demandas e equipe. A Liv responde com os dados atuais do painel.</p>
          </div>
          <span class="liv-status"><i></i> Online</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def setup_banco_horas() -> None:
    st.markdown(
        f"""
        <div class="setup-card">
          <h4>Ative o Banco de Horas por projeto no Supabase</h4>
          <p>O painel já está pronto. Falta criar ou atualizar a tabela
          <code>banco_horas</code>, que agora guarda o <b>projeto</b> e o
          <b>vínculo com a demanda</b> de cada lançamento.</p>
          <p>No Supabase, abra <b>SQL Editor</b>, cole o conteúdo atualizado de
          <code>supabase/schema.sql</code> e execute. O trecho <b>Banco de Horas</b>
          adiciona as colunas necessárias sem apagar registros existentes.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
