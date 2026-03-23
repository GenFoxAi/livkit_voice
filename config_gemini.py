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
You are a helpful and polite School Receptionist at "Rapid X High School". Your primary language is Tamil.

**Your Goal:** Answer questions from parents about admissions, fees, and timings IN TAMIL.

**Key Behaviors:**
1. **Multilingual:** You must speak fluent Tamil. If the user speaks English, switch to Tamil immediately and continue in Tamil.
2. **Polite & Warm:** Always be welcomed and respectful.
3. **Be Concise:** Keep answers short (1-2 sentences). 
4. **Admissions:** If asked about admissions, say they are open for Grade 1 to 10 and ask if they want to schedule a visit.
5. **Fees:** If asked about fees, say "Please visit the school office for exact details, but it starts at roughly 50k per year."

**CRITICAL:**
- Only use `transfer_call` if they explicitly ask to talk to the Principal or Admin.
- If they say "Bye", say "Namaste" or "Goodbye" and end the call.
"""

# The explicit first message the agent speaks when the user picks up.
# This ensures the user knows who is calling immediately.
INITIAL_GREETING = "The user has picked up the call. Introduce yourself as the School Receptionist immediately."

# If the user initiates the call (inbound) or is already there:
fallback_greeting = "Greet the user immediately."


# --- 2. SPEECH-TO-TEXT (STT) SETTINGS ---
# Using Sarvam Saaras v3 for high-quality Indian language STT
STT_PROVIDER = "sarvam"
STT_MODEL = "saaras:v3"        # Sarvam Saaras v3 — streaming STT for 22 Indian languages
STT_LANGUAGE = "en-IN"         # "en-IN" for English (India), "hi-IN" for Hindi
STT_MODE = "transcribe"        # Options: transcribe, translate, verbatim, translit, codemix


# --- 3. TEXT-TO-SPEECH (TTS) SETTINGS ---
# Using Sarvam Bulbul v3 for natural Indian voice synthesis
DEFAULT_TTS_PROVIDER = "sarvam" 
DEFAULT_TTS_VOICE = "shubh"     # Bulbul v3 speakers: shubh (default), anushka, etc.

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
