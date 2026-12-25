"""The « Sur mesure » themes. Each theme is only a set of colours and fonts;
the CSS below uses them as variables, so adding a theme = adding one dict.
"""

THEMES = {
    "Maison Vanderose": {  # colours from the Atelier Vanderose photo
        "bg": "#F6EFE6",       # ivory lace
        "surface": "#FFFFFF",
        "text": "#3B1219",     # burgundy velvet, almost black
        "accent": "#A4472F",   # terracotta hat
        "accent_text": "#FFFFFF",
        "border": "#E0A526",   # sunflower gold
        "sidebar": "#1F6F7A",  # teal sky
        "sidebar_text": "#F6EFE6",
        "font": "Georgia, 'Times New Roman', serif",
    },
    "Neutre": {
        "bg": "#FFFFFF",
        "surface": "#F6F7F9",
        "text": "#1F2328",
        "accent": "#3D5A80",
        "accent_text": "#FFFFFF",
        "border": "#D0D7DE",
        "sidebar": "#F6F7F9",
        "sidebar_text": "#1F2328",
        "font": "-apple-system, 'Helvetica Neue', Arial, sans-serif",
    },
    "Koïno": {  # colours from koino.fr's own stylesheet
        "bg": "#F5F5F5",       # paper
        "surface": "#FFFFFF",
        "text": "#151105",     # ink
        "accent": "#8063EA",   # violet
        "accent_text": "#FFFFFF",
        "border": "#E4DEFB",   # pale violet
        "sidebar": "#151105",
        "sidebar_text": "#F5F5F5",
        "font": "-apple-system, 'Helvetica Neue', Arial, sans-serif",
    },
}

CSS = """
<style>
:root {{
  --bg: {bg}; --surface: {surface}; --text: {text};
  --accent: {accent}; --accent-text: {accent_text}; --border: {border};
  --sidebar: {sidebar}; --sidebar-text: {sidebar_text}; --font: {font};
}}
.stApp {{ background: var(--bg); color: var(--text); font-family: var(--font); }}
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp li, .stApp label {{ color: var(--text); font-family: var(--font); }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: var(--sidebar); }}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3, [data-testid="stSidebar"] span {{ color: var(--sidebar-text); }}
[data-testid="stChatMessage"] {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 1rem 1.75rem 1rem 1rem; }}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {{ padding-right: 0.5rem; }}
.stButton button {{ border-radius: 999px; background: transparent; border: 1px solid var(--accent); }}
.stButton button p {{ color: var(--accent); }}
[data-testid="stSidebar"] .stButton button {{ border-color: var(--sidebar-text); }}
[data-testid="stSidebar"] .stButton button p {{ color: var(--sidebar-text); }}
.stApp .stButton button[kind="primary"] {{ background: var(--accent); border: none; }}
.stApp .stButton button[kind="primary"] p {{ color: var(--accent-text); }}
.stButton button:hover {{ filter: brightness(1.1); }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-color: var(--accent); background: var(--surface); }}
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {{ background: var(--bg); }}
</style>
"""


def css(name):
    return CSS.format(**THEMES[name])