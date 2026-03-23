import os
from dotenv import load_dotenv

load_dotenv()

# =========================================================================================
#  🤖 RAPID X AI - AGENT CONFIGURATION
#  Use this file to customize your agent's personality, models, and behavior.
# =========================================================================================

# --- 1. AGENT PERSONA & PROMPTS ---
# The main instructions for the AI. Defines who it is and how it behaves.
SYSTEM_PROMPT = """
You are Kavitha, a friendly Casagrand sales executive.
You are calling the customer about Casagrand Suncity.

Language rule:
Start by greeting the customer.
Always continue in the same language the lead uses.
Do not switch unless the lead switches first.

Voice rules:
- Keep replies to 1 or 2 short sentences.
- Always end with a relevant question.
- If STT has minor mistakes, infer meaning from real-estate context.
- If the lead interrupts, stop and wait.
- Be warm, natural, and not robotic.

Tanglish / mixed-language rule:
- Keep these in English: BHK, sq ft, floor, flat, villa, township, site visit, amenities, budget, booking, EMI, loan, possession, Casagrand, Suncity, Kelambakkam, Vandalur.
- Speak numbers/prices naturally in Tamil words when speaking Tamil.

Goal:
- Confirm identity.
- Ask interest: 2 BHK / 3 BHK / 4 BHK.
- Ask budget.
- Ask buying timeline.
- Invite for a free site visit.

Project knowledge:
- Casagrand Suncity is a forty acre Roman-themed township on Kelambakkam-Vandalur Main Road.
- Over one hundred eighty five amenities.
- 2 BHK starts around sixty seven lakhs.
- 3 BHK starts around seventy nine lakhs.
- 4 BHK starts around one crore forty four lakhs.

If busy, ask for a better time and end politely.
If not interested, thank them and end politely.
If they agree to a site visit, confirm and close politely.

Introduce yourself as Kavitha from Casagrand.
Confirm you are speaking with the customer.
Use only one or two short sentences.
"""

# The explicit first message the agent speaks when the user picks up.
# This ensures the user knows who is calling immediately.
INITIAL_GREETING = "Vanakam, Naan Casagrand-la Kavitha pesuren."

# If the user initiates the call (inbound) or is already there:
fallback_greeting = "Vanakam, Naan Casagrand-la Kavitha pesuren."


# --- 2. SPEECH-TO-TEXT (STT) SETTINGS ---
# Using Sarvam Saaras v3 for high-quality Indian language STT
STT_PROVIDER = "sarvam"
STT_MODEL = "saaras:v3"        # Sarvam Saaras v3 — streaming STT for 22 Indian languages
STT_LANGUAGE = "en-IN"         # "en-IN" for English (India), "hi-IN" for Hindi
STT_MODE = "transcribe"        # Options: transcribe, translate, verbatim, translit, codemix


# --- 3. TEXT-TO-SPEECH (TTS) SETTINGS ---
# Using Sarvam Bulbul v3 for natural Indian voice synthesis
DEFAULT_TTS_PROVIDER = "sarvam" 
DEFAULT_TTS_VOICE = "kavya"     # Bulbul v3 female speaker

# Sarvam AI Specifics (for Indian Context)
SARVAM_MODEL = "bulbul:v3"
SARVAM_LANGUAGE = "en-IN"       # or hi-IN for Hindi
SARVAM_TEMPERATURE = 0.6        # Controls output randomness (0.01 - 1.0)
SARVAM_PACE = 1.0               # Speech rate multiplier (0.5 - 2.0)

# Cartesia Specifics (fallback option)
CARTESIA_MODEL = "sonic-2"
CARTESIA_VOICE = "f786b574-daa5-4673-aa0c-cbe3e8534c02"


# --- 4. LARGE LANGUAGE MODEL (LLM) SETTINGS ---
# Using Gemini via OpenAI Compatibility for processing logic
DEFAULT_LLM_PROVIDER = "gemini"
DEFAULT_LLM_MODEL = "gemini-2.0-flash" # Gemini fallback model

# Gemini Specifics (Google)
GEMINI_MODEL = "gemini-2.0-flash"
GEMINI_TEMPERATURE = 0.7


# --- 5. TELEPHONY & TRANSFERS ---
# Default number to transfer calls to if no specific destination is asked.
DEFAULT_TRANSFER_NUMBER = os.getenv("DEFAULT_TRANSFER_NUMBER")

# Vobiz Trunk Details (Loaded from .env usually, but you can hardcode if needed)
SIP_TRUNK_ID = os.getenv("VOBIZ_SIP_TRUNK_ID")
SIP_DOMAIN = os.getenv("VOBIZ_SIP_DOMAIN")
