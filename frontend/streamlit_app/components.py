import streamlit as st
from typing import List, Dict, Any


def load_css():
    """Inject global CSS for a modern, animated dashboard look."""
    st.markdown(
        """
        <style>
        /* Fonts */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

        html, body, [class*="css"], .stMarkdown, .stText, .stButton, .stTextInput, .stSelectbox {
          font-family: 'Inter', system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif !important;
        }

        /* App background */
        .stApp {
          background: radial-gradient(1200px 600px at -10% -10%, #0c1222 0%, rgba(12,18,34,0) 50%),
                      radial-gradient(1000px 500px at 110% -20%, #1b0b2a 0%, rgba(27,11,42,0) 50%),
                      #0b0f17;
        }

        /* Container width */
        .block-container { padding-top: 1rem; max-width: 1200px; }

        /* Header */
        .app-header { display:flex; align-items:center; gap:16px; padding:10px 0 18px 0; border-bottom:1px solid rgba(255,255,255,0.06); }
        .app-logo { filter: drop-shadow(0 2px 8px rgba(0,0,0,0.35)); border-radius:10px; }
        .app-title { margin:0; background: linear-gradient(90deg, #E3F2FD 0%, #80D8FF 50%, #B388FF 100%); -webkit-background-clip: text; background-clip:text; color: transparent; }
        .app-subtitle { color:#9aa4af; font-size:13px; margin-top:2px; }

        /* Cards */
        .section-card { background: rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px; margin-bottom:16px; backdrop-filter: blur(6px); animation: fadeUp .5s ease both; }
        .section-card:hover { border-color: rgba(255,255,255,0.12); }

        /* Pills */
        .pill { display:inline-block; padding:6px 12px; border-radius:999px; font-size:12px; margin-right:6px; border:1px solid #333; letter-spacing:.3px; }
        .pill-high { background:#0e2417; color:#33ee99; border-color:#1e6b44; box-shadow: 0 0 0 1px rgba(51,238,153,.08) inset; }
        .pill-medium { background:#201a2a; color:#d7a1ff; border-color:#5a3d81; box-shadow: 0 0 0 1px rgba(215,161,255,.08) inset; }
        .pill-low { background:#2b1717; color:#ff9b9b; border-color:#5e2c2c; box-shadow: 0 0 0 1px rgba(255,155,155,.08) inset; }
        .muted { color:#8b949e; font-size:12px; }

        /* File list */
        .file-list { max-height:200px; overflow:auto; background: rgba(255,255,255,0.02); border:1px dashed rgba(255,255,255,0.12); padding:10px; border-radius:10px; }

        /* Buttons */
        .stButton>button { border-radius:10px; border:1px solid rgba(255,255,255,0.12); background: linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,.02)); color:#e7eef7; transition: all .15s ease; }
        .stButton>button:hover { transform: translateY(-1px); border-color: rgba(255,255,255,0.22); box-shadow: 0 6px 22px rgba(0,0,0,.25); }

        /* Inputs */
        .stTextInput>div>div>input, .stTextArea>div>div>textarea, .stSelectbox>div>div>div>div { border-radius:10px !important; background:rgba(255,255,255,0.03) !important; border:1px solid rgba(255,255,255,0.1) !important; color:#e7eef7 !important; }
        .stTextInput>div>div>input:focus, .stTextArea>div>div>textarea:focus { border-color:#80D8FF !important; box-shadow: 0 0 0 1px #80D8FF !important; }

        /* Tabs */
        .stTabs [role="tablist"] { gap:8px }
        .stTabs [role="tab"] { padding:8px 14px; border-radius:10px; background: rgba(255,255,255,0.04); }
        .stTabs [aria-selected="true"] { background: rgba(128,216,255,0.12); box-shadow: inset 0 0 0 1px rgba(128,216,255,0.25); }

        /* Donut score */
        .donut { --val: 0; width: 120px; height: 120px; border-radius: 50%; display:grid; place-items:center; background:
                  conic-gradient(#80D8FF var(--val), rgba(255,255,255,0.06) 0);
                  position:relative; }
        .donut::before { content: ""; position:absolute; inset:10px; background:#0b0f17; border-radius:50%; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.06); }
        .donut-value { position:relative; z-index:2; font-weight:700; font-size:26px; color:#E3F2FD; }
        .donut-sub { position:relative; z-index:2; color:#9aa4af; font-size:12px; margin-top:-8px; }

        /* Status dot */
        .dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; box-shadow: 0 0 0 2px rgba(255,255,255,0.06) inset; }
        .dot.green { background:#2ecc71; }
        .dot.red { background:#e74c3c; }
        .dot.amber { background:#f1c40f; }

        /* Animations */
        @keyframes fadeUp { from { opacity:0; transform: translateY(6px);} to { opacity:1; transform: translateY(0);} }
        </style>
        """,
        unsafe_allow_html=True,
    )


def header_with_logo(logo_path: str, title: str, subtitle: str = ""):
    subtitle_html = f'<div class="app-subtitle">{subtitle}</div>' if subtitle else ''
    html = (
        '<div class="app-header">'
        f'<img class="app-logo" src="{logo_path}" height="46" />'
        f'<div><h2 class="app-title">{title}</h2>'
        f'{subtitle_html}'
        '</div></div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def verdict_pill(verdict: str) -> str:
    v = (verdict or '').lower()
    cls = 'pill-low'
    if v == 'high':
        cls = 'pill-high'
    elif v == 'medium':
        cls = 'pill-medium'
    return f'<span class="pill {cls}">{verdict}</span>'


def list_missing(missing: List[Dict[str, Any]]):
    if not missing:
        st.write("No missing elements detected.")
        return
    st.markdown('<div class="muted">Gaps identified</div>', unsafe_allow_html=True)
    for m in missing:
        st.markdown(f"• <span class='muted'>{m.get('type','')}</span> — <b>{m.get('item','')}</b>", unsafe_allow_html=True)


def score_donut(score: int) -> str:
    """Return HTML for an animated score donut (0-100)."""
    val = max(0, min(100, int(score)))
    return (
        f"<div class='donut' style='--val: {val * 3.6}deg'>"
        f"  <div class='donut-value'>{val}</div>"
        f"  <div class='donut-sub'>score</div>"
        f"</div>"
    )


def status_dot(kind: str) -> str:
    """Small colored dot: green|red|amber"""
    k = (kind or '').lower()
    if k not in {"green", "red", "amber"}:
        k = "amber"
    return f"<span class='dot {k}'></span>"


def stat_badge(label: str, value: str) -> str:
    """Small badge for numeric/text stats."""
    return (
        '<div style="display:inline-flex;align-items:center;gap:8px;padding:6px 10px;border:1px solid rgba(255,255,255,.1);'
        'border-radius:10px;background:rgba(255,255,255,.03);margin-right:8px;">'
        f"<span class='muted'>{label}</span><b>{value}</b></div>"
    )
