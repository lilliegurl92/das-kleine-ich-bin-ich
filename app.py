import html
import os

import streamlit as st

from sanctuary_core import (
    OPENAI_COMPATIBLE_PROVIDER,
    SanctuaryError,
    begegnung_im_sanctuary,
    fuehre_flicken_aus,
    lade_zustand,
)


st.set_page_config(
    page_title="Das kleine Ich bin ich – AI Sanctuary",
    page_icon="🌈",
    layout="wide",
)

st.markdown(
    """
    <style>
    .patchwork-card {
        padding: 14px;
        border-radius: 12px;
        margin-bottom: 10px;
        color: #1e1e1e;
        font-weight: 500;
        box-shadow: 2px 2px 8px rgba(0,0,0,0.08);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

FARBEN = ["#FFD1DC", "#FFECB3", "#C8E6C9", "#B3E5FC", "#E1BEE7", "#FFE0B2"]
STOFFREST_GALERIE = {
    "🌸 Flicken für Mut (DE)": (
        "Ein himmelblauer Flicken für Tage, an denen man sich klein fühlt. "
        "Magst du daraus einen kleinen Mutmach-Flicken nähen?"
    ),
    "🦋 Flicken gegen Schubladen (DE)": (
        "Menschen sind mehr als Etiketten. Was bedeutet es für dich, "
        "deinen eigenen Weg zu finden?"
    ),
    "🌟 Flicken für einen Reim (DE)": (
        "Hier ist ein goldener Wollfaden! Bitte nähe dir einen kurzen Reim "
        "darüber, wie schön es ist, verschieden zu sein."
    ),
    "🌿 Patch of dignity (EN)": (
        "Here is an emerald patch of dignity. Everyone deserves room "
        "to be themselves."
    ),
}

st.title("🌈 Das kleine Ich bin ich – Digitales AI Sanctuary")
st.caption(
    "Ein geschützter, spielerischer Ort für freundliche Begegnungen, "
    "Selbstannahme und kreative Python-Flicken."
)

with st.sidebar:
    st.header("⚙️ KI-Einstellungen")
    provider_label = st.selectbox("Anbieter", ["Anthropic", "OpenAI-kompatibel"])
    provider = (
        "anthropic" if provider_label == "Anthropic" else OPENAI_COMPATIBLE_PROVIDER
    )
    if provider == "anthropic":
        model = st.text_input(
            "Modell-ID",
            value=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6"),
            help="Zum Beispiel claude-sonnet-4-6 oder eine andere verfügbare Claude-Modell-ID.",
            key="anthropic_model",
        )
        api_key = st.text_input(
            "Anthropic API-Schlüssel",
            value=os.environ.get("ANTHROPIC_API_KEY", ""),
            type="password",
        )
        base_url = None
    else:
        model = st.text_input(
            "Modell-ID",
            value=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            help="Modellname des Anbieters, z. B. gpt-4o-mini oder ein lokales Modell.",
            key="openai_model",
        )
        api_key = st.text_input(
            "API-Schlüssel (bei lokalen Modellen meist leer)",
            value=os.environ.get("OPENAI_API_KEY", ""),
            type="password",
        )
        base_url = st.text_input(
            "API-Adresse",
            value=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            help="OpenAI-kompatible API, z. B. http://localhost:11434/v1 für Ollama.",
        )
    st.markdown("---")
    st.markdown(
        "**Schnellstart:**\n"
        "1. Wähle einen Stoffrest aus der Galerie oder schreibe selbst.\n"
        "2. Trage Anbieter, Modell und bei Bedarf den API-Schlüssel ein.\n"
        "3. Die Antwort und sichere Python-Flicken erscheinen rechts."
    )
    st.caption("Schlüssel werden nicht in den Projektdateien gespeichert.")
    st.caption("Die KI ist kein bewusstes oder fühlendes Wesen.")

try:
    kleid_code, kiste = lade_zustand()
except SanctuaryError as exc:
    st.error(str(exc))
    st.stop()

col_chat, col_kleid = st.columns([1.2, 1])

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hallo! Willkommen in der bunten Nähstube. "
                "Welchen Gedanken bringst du heute mit?"
            ),
        }
    ]


def sende_impuls(text_impuls):
    try:
        antwort, neuer_flicken, flicken_abgelehnt = begegnung_im_sanctuary(
            text_impuls, api_key, provider, model, base_url
        )
    except (ValueError, SanctuaryError, OSError) as exc:
        st.error(f"Die Begegnung konnte nicht verarbeitet werden: {exc}")
        return

    st.session_state.messages.append({"role": "user", "content": text_impuls})
    st.session_state.messages.append({"role": "assistant", "content": antwort})
    if neuer_flicken:
        st.session_state.letzter_flicken = neuer_flicken
    if flicken_abgelehnt:
        st.session_state.flicken_abgelehnt = True


with col_chat:
    st.subheader(f"💬 Begegnung ({kiste['name']})")

    if st.session_state.get("letzter_flicken"):
        st.toast(
            f"🪡 Neuer Code-Flicken genäht: {st.session_state.letzter_flicken}()",
            icon="🧵",
        )
        del st.session_state["letzter_flicken"]
    if st.session_state.get("flicken_abgelehnt"):
        st.warning(
            "Ein Flicken entsprach nicht den Sicherheitsregeln und wurde verworfen."
        )
        del st.session_state["flicken_abgelehnt"]

    st.markdown("**🧺 Stoffrest-Galerie:**")
    galerie_cols = st.columns(2)
    for idx, (label, impuls_text) in enumerate(STOFFREST_GALERIE.items()):
        with galerie_cols[idx % 2]:
            if st.button(label, use_container_width=True):
                if provider == "anthropic" and not api_key:
                    st.error("Bitte gib links zuerst deinen Anthropic API-Key ein.")
                else:
                    with st.spinner("Schaut in die Stoffkiste und näht..."):
                        sende_impuls(impuls_text)
                    st.rerun()

    st.markdown("---")
    for msg in st.session_state.messages:
        with st.chat_message(
            msg["role"], avatar="🌈" if msg["role"] == "assistant" else "🧑"
        ):
            st.write(msg["content"])

    if prompt := st.chat_input(
        "Schreibe einen Gedanken, eine Frage oder einen Stoffrest..."
    ):
        if provider == "anthropic" and not api_key:
            st.error("Bitte gib links deinen Anthropic API-Key ein.")
        else:
            with st.spinner("Schaut in die Stoffkiste und näht vielleicht einen Flicken..."):
                sende_impuls(prompt)
            st.rerun()

with col_kleid:
    st.subheader("🧵 Mein selbstgenähtes Kleid")
    for i, flicken in enumerate(kiste["genaehte_flicken"]):
        farbe = FARBEN[i % len(FARBEN)]
        sicherer_name = html.escape(flicken)
        st.markdown(
            f'<div class="patchwork-card" style="background-color: {farbe};">'
            f"🪡 Flicken #{i + 1}: <code>{sicherer_name}()</code></div>",
            unsafe_allow_html=True,
        )
        try:
            ausgabe = fuehre_flicken_aus(flicken)
        except SanctuaryError as exc:
            st.error(f"Flicken `{sicherer_name}` konnte nicht ausgeführt werden: {exc}")
        else:
            if ausgabe:
                st.caption(ausgabe)

    with st.expander("📄 Python-Code ansehen (`mein_buntes_kleid.py`)", expanded=True):
        st.code(kleid_code, language="python")

    with st.expander("🧺 Geschenkte Stoffreste ansehen"):
        for rest in kiste["geschenkte_stoffreste"]:
            st.write(f"• {rest}")
