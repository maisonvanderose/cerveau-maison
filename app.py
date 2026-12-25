"""Cerveau de la Maison: the chat interface.
Run:  streamlit run app.py
"""
import streamlit as st

from cerveau.agent import Agent
from cerveau.llm import PROVIDERS, available_providers
from cerveau.themes import THEMES, css

TABLES_FR = {
    "opportunities": "opportunité", "interactions": "échange", "contacts": "contact",
    "organizations": "organisation", "projects": "projet", "talents": "talent",
    "deliverables": "livrable",
}
FIELDS_FR = {
    "title": "titre", "organization": "organisation", "project": "projet", "contact": "contact",
    "deal_type": "type d'accord", "stage": "étape", "value": "montant", "currency": "devise",
    "next_action": "prochaine action", "next_action_date": "date de relance",
    "date": "date", "channel": "canal", "summary": "résumé", "follow_up_date": "date de relance",
    "name": "nom", "type": "type", "sector": "secteur", "notes": "notes",
    "opportunity": "opportunité", "city": "ville ou région", "country": "pays",
    "start_date": "date de début", "pitch_date": "date du pitch", "pitch_channel": "canal du pitch",
    "pitch_summary": "résumé du pitch", "end_date": "date de fin", "status": "statut", "budget": "budget",
}
VALUES_FR = {  # codes stored in English in the database, shown in French on the card
    "paid": "payant", "gifted": "offert", "affiliate": "affiliation", "hybrid": "mixte",
    "idea": "idée", "pitched": "proposée", "in_discussion": "en discussion", "won": "gagnée", "lost": "perdue",
    "brand": "marque", "agency": "agence", "client": "client", "venue": "lieu", "vendor": "prestataire",
    "platform": "plateforme", "email": "e-mail", "instagram_dm": "message Instagram", "call": "appel",
    "meeting": "rendez-vous", "event": "événement", "whatsapp": "WhatsApp", "other": "autre",
    "planned": "prévu", "confirmed": "confirmé", "in_progress": "en cours", "completed": "terminé",
    "cancelled": "annulé",
}
MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
             "septembre", "octobre", "novembre", "décembre"]


def readable(key, value):
    """A card value as a person would write it: French words, French dates."""
    text = str(value)
    if key.endswith("date") and len(text) == 10 and text[4] == "-" and text[7] == "-":
        year, month, day = text.split("-")
        day = "1er" if day == "01" else str(int(day))
        return f"{day} {MONTHS_FR[int(month) - 1]} {year}"
    return VALUES_FR.get(text, text)


EXAMPLES = [
    "Quelles marques n'avons-nous pas relancées depuis septembre ?",
    "Quels talents avons-nous déjà engagés en Italie ?",
    "Ajoute une opportunité avec Bose sur le projet Florence, avec une relance la semaine prochaine.",
]

st.set_page_config(page_title="Cerveau de la Maison", page_icon="🧠")
state = st.session_state
state.setdefault("theme", 0)
state.setdefault("history", [])  # list of (role, text), text with pseudonyms

# ---- Sidebar: model, real names, theme ------------------------------------
providers = available_providers()
if not providers:
    st.error("Aucune clé API trouvée. Ajoute GEMINI_API_KEY ou GROQ_API_KEY dans le fichier .env.")
    st.stop()

with st.sidebar:
    st.header("Réglages")
    provider = st.selectbox("Modèle", providers, format_func=lambda p: PROVIDERS[p]["label"])
    real_names = st.toggle("Afficher les vrais noms", value=False)
    st.caption("Les vrais noms ne quittent jamais cet ordinateur : le modèle ne voit que des pseudonymes.")
    theme_names = list(THEMES)
    if st.button("✨ Sur mesure", type="primary"):
        state.theme = (state.theme + 1) % len(theme_names)
    st.caption(f"Thème : {theme_names[state.theme]}")
    if st.button("Nouvelle conversation"):
        state.pop("agent", None)

st.markdown(css(theme_names[state.theme]), unsafe_allow_html=True)

# A new model = a new conversation (each provider keeps its own history format).
if "agent" not in state or state.provider != provider:
    state.agent = Agent(provider)
    state.provider = provider
    state.history = []
    state.pending = None
agent = state.agent


def handle(reply):
    if reply.text:
        state.history.append(("assistant", reply.text))
    state.pending = reply.pending


# ---- Main: the conversation ----------------------------------------------
st.title("Cerveau de la Maison")
st.caption("La mémoire partagée de l'agence : marques, talents, projets, opportunités.")

def show_card(record, outcome=None):
    """A proposed row. outcome None = waiting for a click; otherwise the card stays as a record."""
    box = st.container(border=True)
    with box:
        st.markdown(f"**À ajouter : {TABLES_FR.get(record['table'], record['table'])}**")
        lines = [f"- {FIELDS_FR.get(key, key).capitalize()} : {agent.show(readable(key, value), real_names)}"
                 for key, value in record["display"].items()]
        st.markdown("\n".join(lines))  # one block = normal line spacing, not one paragraph per line
        if outcome == "saved":
            st.markdown("✓ **Enregistré**")
        elif outcome == "cancelled":
            st.markdown("✗ *Annulé*")
    return box


for role, content in state.history:
    if role == "card":  # a card already answered: kept in the conversation, without buttons
        show_card(*content)
        continue
    with st.chat_message(role):
        st.markdown(agent.show(content, real_names))

question = None
if not state.history:
    st.write("Exemples :")
    for example in EXAMPLES:
        if st.button(example):
            question = example

if state.pending:
    record = state.pending
    with show_card(record):  # buttons inside the card frame
        yes, no, _ = st.columns([1, 1, 3])  # side by side, on the left
    if yes.button("Confirmer", type="primary"):
        state.history.append(("card", (record, "saved")))
        with st.spinner("Enregistrement…"):
            handle(agent.resume(True))
        st.rerun()
    if no.button("Annuler"):
        state.history.append(("card", (record, "cancelled")))
        handle(agent.resume(False))
        st.rerun()

typed = st.chat_input("Pose une question à la Maison…", disabled=bool(state.pending))
question = typed or question
if question:
    state.history.append(("user", agent.privacy.mask(question)))
    with st.spinner("Le Cerveau réfléchit…"):
        handle(agent.ask(question))
    st.rerun()
