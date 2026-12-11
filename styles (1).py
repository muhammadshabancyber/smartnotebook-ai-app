"""Custom CSS. Colours use translucency so they work in both light and dark themes."""

import streamlit as st

CSS = """
<style>
.block-container { padding-top: 3.2rem; padding-bottom: 1rem; max-width: 1600px; }
[data-testid="stSidebar"] .block-container { padding-top: 1rem; }

.sn-brand { display:flex; align-items:center; gap:.55rem; margin-bottom:.4rem; }
.sn-logo { width:34px; height:34px; border-radius:10px; display:flex; align-items:center; justify-content:center;
           background: linear-gradient(135deg,#6366f1,#06b6d4); color:#fff; font-weight:800; font-size:1rem; }
.sn-brand-name { font-weight:800; font-size:1.2rem; letter-spacing:-.01em; }
.sn-brand-name span { background: linear-gradient(90deg,#6366f1,#06b6d4); -webkit-background-clip:text;
                      background-clip:text; color:transparent; }

.sn-header-title { font-size:1.6rem; font-weight:750; margin:0; line-height:1.2; }
.sn-header-meta { opacity:.65; font-size:.88rem; margin-top:.15rem; }

.sn-panel-title { font-weight:700; font-size:1.02rem; margin:0 0 .35rem 0; }
.sn-muted { opacity:.65; font-size:.82rem; }

.sn-chip { display:inline-block; padding:2px 10px; margin:2px 6px 2px 0; border-radius:999px; font-size:.76rem;
           background: rgba(99,102,241,.12); border:1px solid rgba(99,102,241,.35); }

.sn-card { min-height:210px; border-radius:18px; padding:26px 22px; display:flex; flex-direction:column;
           justify-content:center; align-items:center; text-align:center; color:#fff;
           background: linear-gradient(135deg,#4f46e5,#0891b2); box-shadow: 0 8px 24px rgba(15,23,42,.18);
           margin-bottom:.6rem; }
.sn-card.answer { background: linear-gradient(135deg,#047857,#0d9488); }
.sn-card-side { text-transform:uppercase; letter-spacing:.12em; font-size:.7rem; opacity:.85; margin-bottom:.7rem; }
.sn-card-text { font-size:1.08rem; line-height:1.5; font-weight:550; }

.sn-hero { text-align:center; padding:3.5rem 1rem 2rem; }
.sn-hero h1 { font-size:2.3rem; font-weight:800; margin-bottom:.4rem; }
.sn-hero p { opacity:.7; font-size:1.05rem; max-width:640px; margin:0 auto; }
.sn-feature { border-radius:14px; padding:1rem 1.1rem; border:1px solid rgba(128,128,128,.25); height:100%; }
.sn-feature b { display:block; margin-bottom:.25rem; }

[class*="st-key-ask_rm_"] button { padding: 0.15rem 0.5rem; min-height: 2rem; min-width: 2rem; }
.sn-score { font-size:1.4rem; font-weight:750; }
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def brand_html() -> str:
    return (
        '<div class="sn-brand"><div class="sn-logo">S</div>'
        '<div class="sn-brand-name">SmartNotebook <span>AI</span></div></div>'
    )
