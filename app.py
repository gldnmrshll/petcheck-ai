"""
PetCheck — AI-powered pet symptom checker.

Run:  streamlit run app.py

API key setup:
  Open .streamlit/secrets.toml and set:
      GEMINI_API_KEY = "your-key-here"
  Get a free key at https://aistudio.google.com/app/apikey
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import streamlit as st
from google import genai
from google.genai import types

# ── Page config — must be first ───────────────────────────────────────────────
st.set_page_config(
    page_title="PetCheck — AI Pet Symptom Checker",
    page_icon="🐾",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── UI customisation ──────────────────────────────────────────────────────────
# To change the background, replace the URL below with any Unsplash image URL
# To change colours/font edit .streamlit/config.toml

BG_URL = "https://images.unsplash.com/photo-1450778869180-41d0601e046e?w=1920&q=80"

st.markdown(
    f"""
    <style>
    /* ── Page width ── */
    .block-container {{ max-width: 780px; padding-top: 1.8rem; padding-bottom: 2rem; }}

    /* ── Background image ── */
    [data-testid="stAppViewContainer"] {{
        background-image: url("{BG_URL}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    /* 50% white overlay so text stays readable */
    [data-testid="stAppViewContainer"] > div:first-child {{
        background: rgba(255, 255, 255, 0.50);
        min-height: 100vh;
    }}
    /* Sidebar */
    [data-testid="stSidebar"] {{
        background: rgba(232, 240, 233, 0.92) !important;
    }}

    /* ── Main title ── */
    h1 {{ font-size: 2.4rem !important; font-weight: 800 !important; letter-spacing: -0.5px; }}

    /* ── Section subheadings ── */
    h2, h3 {{ font-weight: 700 !important; }}

    /* ── Primary button ── */
    div.stButton > button[kind="primary"],
    div.stFormSubmitButton > button[kind="primary"] {{
        background-color: #2d6a4f !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.2rem !important;
        transition: background-color 0.2s ease;
    }}
    div.stButton > button[kind="primary"]:hover,
    div.stFormSubmitButton > button[kind="primary"]:hover {{
        background-color: #1b4332 !important;
    }}

    /* ── Secondary / ghost buttons ── */
    div.stButton > button[kind="secondary"] {{
        border-radius: 8px !important;
        font-weight: 500 !important;
    }}

    /* ── Input fields ── */
    input, textarea, [data-baseweb="select"] {{
        border-radius: 6px !important;
    }}

    /* ── Bordered containers (result cards) ── */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        border-radius: 10px !important;
        border-color: #c8d8c9 !important;
    }}

    /* ── st.info box ── */
    [data-testid="stNotificationContentInfo"] {{
        background-color: #eaf4ed !important;
        border-left-color: #2d6a4f !important;
    }}

    /* ── st.error box ── */
    [data-testid="stNotificationContentError"] {{
        border-radius: 8px !important;
    }}

    /* ── Sidebar title ── */
    [data-testid="stSidebar"] h1 {{ font-size: 1.4rem !important; }}

    /* ── Hide Streamlit footer ── */
    footer {{ visibility: hidden; }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <style>
    /* ── Page width ── */
    .block-container {{ max-width: 780px; padding-top: 1.8rem; padding-bottom: 2rem; }}

    {_BG_CSS}

    /* ── Main title ── */
    h1 {{ font-size: 2.4rem !important; font-weight: 800 !important; letter-spacing: -0.5px; }}

    /* ── Section subheadings ── */
    h2, h3 {{ font-weight: 700 !important; }}

    /* ── Primary button ── */
    div.stButton > button[kind="primary"],
    div.stFormSubmitButton > button[kind="primary"] {{
        background-color: #2d6a4f !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.2rem !important;
        transition: background-color 0.2s ease;
    }}
    div.stButton > button[kind="primary"]:hover,
    div.stFormSubmitButton > button[kind="primary"]:hover {{
        background-color: #1b4332 !important;
    }}

    /* ── Secondary / ghost buttons ── */
    div.stButton > button[kind="secondary"] {{
        border-radius: 8px !important;
        font-weight: 500 !important;
    }}

    /* ── Input fields ── */
    input, textarea, [data-baseweb="select"] {{
        border-radius: 6px !important;
    }}

    /* ── Bordered containers (result cards) ── */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        border-radius: 10px !important;
        border-color: #c8d8c9 !important;
    }}

    /* ── st.info box ── */
    [data-testid="stNotificationContentInfo"] {{
        background-color: #eaf4ed !important;
        border-left-color: #2d6a4f !important;
    }}

    /* ── st.error box ── */
    [data-testid="stNotificationContentError"] {{
        border-radius: 8px !important;
    }}

    /* ── Sidebar title ── */
    [data-testid="stSidebar"] h1 {{ font-size: 1.4rem !important; }}

    /* ── Hide Streamlit footer ── */
    footer {{ visibility: hidden; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ── API key — from secrets only, never entered in the UI ─────────────────────
try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

HISTORY_FILE = Path(__file__).parent / "petcheck_history.json"
MODEL_NAME = "gemini-3.5-flash-lite"

# ── Breed lists per species ───────────────────────────────────────────────────
BREEDS: dict[str, list[str]] = {
    "Dog": [
        "German Shepherd", "Golden Retriever", "Labrador Retriever",
        "Husky", "Doberman", "Beagle", "Bulldog", "Poodle", "Chihuahua",
        "Rottweiler", "Shih Tzu", "Dachshund", "Boxer", "Pomeranian", "Other","Mixed / Unknown",
    ],
    "Cat": [
        "Persian", "Maine Coon", "Siamese", "Bengal",
        "Ragdoll", "British Shorthair", "Sphynx", "Abyssinian", "Scottish Fold", "Other","Mixed / Unknown"
    ],
    "Rabbit": ["Holland Lop", "Lionhead", "Rex", "Dutch", "Angora", "Other","Mixed / Unknown"],
    "Bird": ["Budgerigar", "Cockatiel", "African Grey", "Macaw", "Conure", "Other","Mixed / Unknown"],
    "Hamster / Guinea Pig": ["Mixed / Unknown", "Syrian Hamster", "Dwarf Hamster", "Guinea Pig", "Other"],
    "Reptile": ["Bearded Dragon", "Leopard Gecko", "Ball Python", "Tortoise", "Other","Mixed / Unknown"],
    "Other": ["Not listed / Unknown"],
}

# ── System prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = (
    "You are a veterinary triage assistant that helps worried pet parents understand "
    "what might be going on before they can reach a vet. You are not a veterinarian "
    "and you never give a definitive diagnosis.\n\n"
    "Given the pet details, symptoms, and optionally a photo, respond with ONLY a valid "
    "JSON object (no markdown fences, no extra commentary) in exactly this shape:\n\n"
    "{\n"
    '  "urgencyLevel": "emergency" | "soon" | "monitor",\n'
    '  "urgencyLabel": "short phrase describing urgency written for a worried owner",\n'
    '  "possibleConditions": [\n'
    '    { "name": "condition name", "description": "1-2 plain-English sentences" }\n'
    "  ],\n"
    '  "homeCare": [ "one safe general care step per item" ],\n'
    '  "redFlags": [ "one sign that needs immediate vet attention per item" ]\n'
    "}\n\n"
    "Rules:\n"
    "- If a photo is provided, use it as supporting context — note any visible symptoms "
    "like skin issues, swelling, discharge, posture, or eye/mouth abnormalities.\n"
    "- List 2–4 possible conditions, most to least likely, phrased as possibilities.\n"
    "- Set urgencyLevel to 'emergency' for: breathing difficulty, collapse, suspected "
    "poisoning, bloated abdomen, seizures, inability to urinate, uncontrolled bleeding, "
    "extreme lethargy, or pale/blue gums.\n"
    "- Never name a specific medication, supplement, or dosage.\n"
    "- Keep tone calm, warm, and clear.\n"
    "- Output must be valid JSON and nothing else."
)


# ── History helpers ───────────────────────────────────────────────────────────
def load_history() -> list:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_history(history: list):
    HISTORY_FILE.write_text(json.dumps(history[:50], indent=2), encoding="utf-8")


def add_to_history(payload: dict, result: dict):
    history = load_history()
    history.insert(0, {
        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "date": datetime.now().isoformat(),
        "petName": payload["petName"],
        "species": payload["species"],
        "breed": payload["breed"],
        "age": payload["age"],
        "duration": payload["duration"],
        "symptoms": payload["symptoms"],
        "result": result,
    })
    save_history(history)


# ── Gemini call ───────────────────────────────────────────────────────────────
def check_symptoms(payload: dict, image_bytes: Optional[bytes] = None, image_mime: Optional[str] = None) -> dict:
    client = genai.Client(api_key=GEMINI_API_KEY)

    user_text = (
        f"Species: {payload['species']}\n"
        f"Breed: {payload['breed'] or 'not specified'}\n"
        f"Age: {payload['age']}\n"
        f"Symptom duration: {payload['duration'] or 'not specified'}\n"
        f"Described symptoms: {payload['symptoms']}"
    )

    # Multimodal (image + text) → use generate_content
    # Text-only → use interactions (simpler)
    if image_bytes and image_mime:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[
                types.Part.from_text(text=user_text),
                types.Part.from_bytes(data=image_bytes, mime_type=image_mime),
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
            ),
        )
        raw = (response.text or "").strip()
    else:
        interaction = client.interactions.create(
            model=MODEL_NAME,
            system_instruction=SYSTEM_PROMPT,
            input=user_text,
        )
        raw = (interaction.output_text or "").strip()

    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


# ── Result renderer ───────────────────────────────────────────────────────────
def render_result(data: dict):
    urgency = data.get("urgencyLevel", "monitor")
    label = data.get("urgencyLabel", "")

    if urgency == "emergency":
        st.error(f"🚨 {label}")
    elif urgency == "soon":
        st.warning(f"⚠️ {label}")
    else:
        st.success(f"✅ {label}")

    st.subheader("🔍 Possible Causes")
    for c in data.get("possibleConditions", []):
        with st.container(border=True):
            st.markdown(f"**{c.get('name', '')}**")
            st.write(c.get("description", ""))

    st.subheader("🏠 Home Care Right Now")
    with st.container(border=True):
        for item in data.get("homeCare", []):
            st.markdown(f"→ {item}")

    st.subheader("🚩 Go to a Vet Immediately If You See")
    with st.container(border=True):
        for item in data.get("redFlags", []):
            st.markdown(f"! {item}")


# ═════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ═════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.title("🐾 PetCheck")
    st.caption("AI-powered pet symptom triage")
    st.divider()
    st.markdown(
        "**How it works**\n\n"
        "1. Fill in your pet's details\n"
        "2. Describe the symptoms\n"
        "3. Optionally upload a photo\n"
        "4. Click **Check Symptoms**\n\n"
        "The AI returns possible causes, home-care steps, and red flags "
        "that need immediate vet attention."
    )
    st.divider()
    st.caption("PetCheck does not replace a licensed veterinarian. Always consult a vet before giving any medication.")

# ═════════════════════════════════════════════════════════════════════════════
#  MAIN PAGE
# ═════════════════════════════════════════════════════════════════════════════
st.title("🐾 PetCheck")
st.caption("Symptom notes — not a vet, just a head start.")
st.error(
    "⚠️ DISCLAIMER: PetCheck does NOT replace professional veterinary care. "
    "This AI-generated guidance is for informational purposes only. "
    "Always consult a licensed veterinarian for medical advice, diagnosis, or treatment of your pet."
)
st.divider()

# Block if API key is missing
if not GEMINI_API_KEY or GEMINI_API_KEY.strip() in ("", "paste-your-key-here"):
    st.error(
        "**API key not configured.** "
        "Open `.streamlit/secrets.toml` and set `GEMINI_API_KEY = \"your-key\"`.\n\n"
        "Get a free key at https://aistudio.google.com/app/apikey"
    )
    st.stop()

if "result" not in st.session_state:
    st.session_state.result = None

# ── Intake form ───────────────────────────────────────────────────────────────
st.subheader("Tell us about your pet")

with st.form("intake", border=True):
    col1, col2 = st.columns(2)
    pet_name = col1.text_input("Pet's name")
    species = col2.selectbox(
        "Species *",
        list(BREEDS.keys()),
    )

    col3, col4 = st.columns(2)
    # Breed list updates based on the selected species
    breed_options = ["Select a breed..."] + BREEDS.get(species, ["Mixed / Unknown"])
    breed = col3.selectbox("Breed *", breed_options)
    age = col4.text_input("Age *", placeholder="e.g. 3 years")

    duration = st.text_input(
        "How long have the symptoms been present? *",
        placeholder="e.g. since this morning, 2 days",
    )
    symptoms = st.text_area(
        "Describe everything you've noticed *",
        placeholder=(
            "e.g. Not eating since yesterday, vomited twice, "
            "seems tired and hiding under the bed."
        ),
        height=130,
    )
    photo = st.file_uploader(
        "📷 Upload a photo (optional — helps with visible issues like skin, eyes, swelling)",
        type=["png", "jpg", "jpeg", "webp"],
        help="A photo helps the AI spot visible symptoms like rashes, swelling, or discharge.",
    )

    # Show image preview inside the form before submitting
    if photo is not None:
        st.image(photo, caption="Uploaded photo preview", use_container_width=True)

    submitted = st.form_submit_button(
        "🔍 Check Symptoms", use_container_width=True, type="primary"
    )

# ── Handle submission ─────────────────────────────────────────────────────────
if submitted:
    if not age.strip() or not symptoms.strip() or not duration.strip() or breed == "Select a breed...":
        st.warning("Please fill in all required fields (marked with *).")
    else:
        payload = {
            "petName": pet_name.strip() or "Unnamed pet",
            "species": species,
            "breed": breed,
            "age": age.strip(),
            "duration": duration.strip(),
            "symptoms": symptoms.strip(),
        }

        image_bytes, image_mime = None, None
        if photo is not None:
            image_bytes = photo.getvalue()
            image_mime = photo.type

        with st.spinner("Analysing symptoms…"):
            try:
                result = check_symptoms(payload, image_bytes, image_mime)
                st.session_state.result = result
                add_to_history(payload, result)
            except json.JSONDecodeError:
                st.error("The AI returned an unexpected format. Please try again.")
                st.session_state.result = None
            except Exception as exc:
                err = str(exc)
                if "API_KEY_INVALID" in err or "API key not valid" in err:
                    st.error("Invalid API key — check `.streamlit/secrets.toml`.")
                elif "quota" in err.lower():
                    st.error("API quota exceeded. Check your Gemini usage limits.")
                else:
                    st.error(f"Something went wrong: {exc}")
                st.session_state.result = None

# ── Show result ───────────────────────────────────────────────────────────────
if st.session_state.result:
    st.divider()
    st.subheader("📋 Assessment")
    render_result(st.session_state.result)

# ── History ───────────────────────────────────────────────────────────────────
st.divider()
st.subheader("🕘 Past Checks")

history = load_history()
if not history:
    st.caption("No checks yet — your history will appear here after your first one.")
else:
    if st.button("🗑️ Clear all history"):
        save_history([])
        st.rerun()
    for entry in history:
        urgency = entry["result"].get("urgencyLevel", "monitor")
        icon = {"emergency": "🚨", "soon": "⚠️", "monitor": "✅"}.get(urgency, "✅")
        date_str = datetime.fromisoformat(entry["date"]).strftime("%b %d, %H:%M")
        label = f"{icon} {entry['petName']} · {entry['species']} — {date_str}"
        with st.expander(label):
            render_result(entry["result"])

# ── Bottom disclaimer removed — shown at top of page only ────────────────────
