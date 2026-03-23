import os
import certifi
import time
import datetime

os.environ['SSL_CERT_FILE'] = certifi.where()

import logging
import json
from dotenv import load_dotenv

from livekit import agents, api
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import (
    openai,
    cartesia,
    deepgram,
    noise_cancellation,
    silero,
    sarvam,
    google,
)
from livekit.agents import llm
from typing import Optional

load_dotenv(".env")


# =============================================================================
#  LOGGING — ms-accurate timestamps on every line
# =============================================================================

class _MsFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        ct = datetime.datetime.fromtimestamp(record.created)
        return ct.strftime("%H:%M:%S") + f".{int(record.msecs):03d}"

_handler = logging.StreamHandler()
_handler.setFormatter(_MsFormatter("%(asctime)s  %(levelname)-8s  %(name)s  %(message)s"))
logging.root.setLevel(logging.INFO)
logging.root.handlers = [_handler]

logger = logging.getLogger("outbound-agent")

import config_gemini_opt as config


# =============================================================================
#  LATENCY HOOKS
#
#  What we measure and how:
#
#  user_stopped_speaking  --- t0 (VAD end)
#       |
#       v  [Sarvam STT processing]
#  user_speech_committed  --- STT = t1 - t0
#       |
#       v  [Gemini inference + Sarvam TTS first chunk]
#  agent_started_speaking --- LLM = t2 - t1   E2E = t2 - t0
#       |
#       v  [SIP audio playout]
#  agent_stopped_speaking --- TTS = t3 - t2
#
#  TURN_SUMMARY is what the postmortem dashboard parses.
# =============================================================================

def attach_latency_hooks(session: AgentSession):
    _t: dict[str, float] = {}   # perf_counter anchors, cleared each turn
    _s: dict[str, float] = {}   # stats for this turn

    def _now():
        return time.perf_counter()

    def _ts():
        return datetime.datetime.now().strftime("%H:%M:%S.%f")[:12]

    # t0 — VAD: user stopped talking
    @session.on("user_stopped_speaking")
    def _vad_end():
        _t["t0"] = _now()
        logger.info(f"[LATENCY][VAD]  {_ts()}  user stopped — STT started")

    # t1 — STT: transcript committed
    @session.on("user_speech_committed")
    def _stt_done(msg):
        _t["t1"] = _now()
        if "t0" in _t:
            _s["stt"] = (_t["t1"] - _t["t0"]) * 1000
            snippet = str(msg.content)[:80].replace("\n", " ")
            logger.info(f"[LATENCY][STT]  {_ts()}  ✅ {_s['stt']:>7.1f} ms — \"{snippet}\"")

    # t2 — first audio queued to SIP: LLM inference + TTS first chunk done
    @session.on("agent_started_speaking")
    def _first_audio():
        _t["t2"] = _now()
        if "t1" in _t:
            _s["llm"] = (_t["t2"] - _t["t1"]) * 1000
            logger.info(f"[LATENCY][LLM]  {_ts()}  ✅ {_s['llm']:>7.1f} ms — inference + TTS first chunk")
        if "t0" in _t:
            _s["e2e"] = (_t["t2"] - _t["t0"]) * 1000
            logger.info(f"[LATENCY][E2E]  {_ts()}  ⚡ {_s['e2e']:>7.1f} ms — dead-air window")

    # t3 — agent done speaking: full audio playout complete
    @session.on("agent_stopped_speaking")
    def _tts_done():
        _t["t3"] = _now()
        if "t2" in _t:
            _s["tts"] = (_t["t3"] - _t["t2"]) * 1000
            logger.info(f"[LATENCY][TTS]  {_ts()}  ✅ {_s['tts']:>7.1f} ms — full playout")

        parts = [f"{k}={round(_s[k])}ms" for k in ("stt", "llm", "tts", "e2e") if k in _s]
        if parts:
            logger.info(f"[LATENCY][TURN_SUMMARY]  {_ts()}  📊 {' | '.join(parts)}")

        _t.clear()
        _s.clear()

    logger.info("[LATENCY] Hooks attached OK — timing will appear after first turn")


# =============================================================================
#  TTS BUILDER
# =============================================================================

def _build_tts(config_provider: str = None, config_voice: str = None):
    provider = (config_provider or os.getenv("TTS_PROVIDER", config.DEFAULT_TTS_PROVIDER)).lower()
    sarvam_voices = ["anushka", "aravind", "amartya", "dhruv", "shubh", "meera", "kavya", "rohan"]
    if config_voice in sarvam_voices:
        provider = "sarvam"

    if provider == "cartesia":
        model = os.getenv("CARTESIA_TTS_MODEL", config.CARTESIA_MODEL)
        voice = os.getenv("CARTESIA_TTS_VOICE", config.CARTESIA_VOICE)
        logger.info(f"TTS=Cartesia  model={model}  voice={voice}")
        return cartesia.TTS(model=model, voice=voice)

    if provider == "sarvam":
        model    = os.getenv("SARVAM_TTS_MODEL", config.SARVAM_MODEL)
        voice    = config_voice or os.getenv("SARVAM_VOICE", config.DEFAULT_TTS_VOICE)
        language = os.getenv("SARVAM_LANGUAGE", config.SARVAM_LANGUAGE)
        temp     = float(os.getenv("SARVAM_TEMPERATURE", str(config.SARVAM_TEMPERATURE)))
        pace     = float(os.getenv("SARVAM_PACE", str(config.SARVAM_PACE)))
        logger.info(f"TTS=Sarvam  model={model}  speaker={voice}  lang={language}  pace={pace}")
        return sarvam.TTS(
            model=model, speaker=voice, target_language_code=language,
            temperature=temp, pace=pace, speech_sample_rate=8000,
        )

    if provider == "deepgram":
        model = os.getenv("DEEPGRAM_TTS_MODEL", "aura-asteria-en")
        logger.info(f"TTS=Deepgram  model={model}")
        return deepgram.TTS(model=model)

    model = os.getenv("OPENAI_TTS_MODEL", "tts-1")
    voice = config_voice or os.getenv("OPENAI_TTS_VOICE", config.DEFAULT_TTS_VOICE)
    logger.info(f"TTS=OpenAI  model={model}  voice={voice}")
    return openai.TTS(model=model, voice=voice)


# =============================================================================
#  LLM BUILDER
# =============================================================================

def _build_llm(config_provider: str = None):
    provider = config_provider or config.DEFAULT_LLM_PROVIDER

    if provider == "groq":
        model = os.getenv("GROQ_MODEL", config.GROQ_MODEL)
        temp  = float(os.getenv("GROQ_TEMPERATURE", str(config.GROQ_TEMPERATURE)))
        logger.info(f"LLM=Groq  model={model}")
        return openai.LLM(
            base_url="https://api.groq.com/openai/v1",
            api_key=os.getenv("GROQ_API_KEY"),
            model=model, temperature=temp,
        )

    if provider == "grok":
        model = os.getenv("XAI_MODEL", getattr(config, "XAI_MODEL", "grok-beta"))
        temp  = float(os.getenv("XAI_TEMPERATURE", str(getattr(config, "XAI_TEMPERATURE", 0.7))))
        logger.info(f"LLM=Grok(xAI)  model={model}")
        return openai.LLM(
            base_url="https://api.x.ai/v1",
            api_key=os.getenv("XAI_API_KEY"),
            model=model, temperature=temp,
        )

    if provider == "gemini":
        model = os.getenv("GEMINI_MODEL", getattr(config, "GEMINI_MODEL", "gemini-2.0-flash"))
        temp  = float(os.getenv("GEMINI_TEMPERATURE", str(getattr(config, "GEMINI_TEMPERATURE", 0.7))))
        logger.info(f"LLM=Gemini  model={model}  temp={temp}")
        return google.LLM(
            api_key=os.getenv("GEMINI_API_KEY"),
            model=model, temperature=temp,
        )

    logger.info(f"LLM=OpenAI  model={config.DEFAULT_LLM_MODEL}")
    return openai.LLM(model=config.DEFAULT_LLM_MODEL)


# =============================================================================
#  TOOL CONTEXT
# =============================================================================

class TransferFunctions(llm.ToolContext):
    def __init__(self, ctx: agents.JobContext, phone_number: str = None):
        super().__init__(tools=[])
        self.ctx = ctx
        self.phone_number = phone_number

    @llm.function_tool(description="Look up user details by phone number.")
    def lookup_user(self, phone: str):
        logger.info(f"[TOOL] lookup_user  phone={phone}")
        return "User found: Shreyas Raj. Status: Premium. Last order: Coffee setup (Delivered)."

    @llm.function_tool(description="Transfer the call to a human support agent or another phone number.")
    async def transfer_call(self, destination: Optional[str] = None):
        if destination is None:
            destination = config.DEFAULT_TRANSFER_NUMBER
            if not destination:
                return "Error: No default transfer number configured."

        if "@" not in destination:
            if config.SIP_DOMAIN:
                clean = destination.replace("tel:", "").replace("sip:", "")
                destination = f"sip:{clean}@{config.SIP_DOMAIN}"
            elif not destination.startswith(("tel:", "sip:")):
                destination = f"tel:{destination}"
        elif not destination.startswith("sip:"):
            destination = f"sip:{destination}"

        participant_identity = None
        if self.phone_number:
            participant_identity = f"sip_{self.phone_number}"
        else:
            for p in self.ctx.room.remote_participants.values():
                participant_identity = p.identity
                break

        if not participant_identity:
            return "Failed to transfer: could not identify the caller."

        t0 = time.perf_counter()
        try:
            await self.ctx.api.sip.transfer_sip_participant(
                api.TransferSIPParticipantRequest(
                    room_name=self.ctx.room.name,
                    participant_identity=participant_identity,
                    transfer_to=destination,
                    play_dialtone=False,
                )
            )
            logger.info(f"[LATENCY][SIP_TRANSFER]  ✅ {(time.perf_counter()-t0)*1000:.0f} ms  to {destination}")
            return "Transfer initiated successfully."
        except Exception as e:
            logger.error(f"[LATENCY][SIP_TRANSFER]  ✗ {(time.perf_counter()-t0)*1000:.0f} ms  error: {e}")
            return f"Error executing transfer: {e}"


# =============================================================================
#  AGENT
# =============================================================================

class OutboundAssistant(Agent):
    def __init__(self, tools: list) -> None:
        super().__init__(instructions=config.SYSTEM_PROMPT, tools=tools)


# =============================================================================
#  ENTRYPOINT
# =============================================================================

async def entrypoint(ctx: agents.JobContext):
    logger.info(f"Connecting to room: {ctx.room.name}")

    phone_number = None
    config_dict  = {}

    try:
        if ctx.job.metadata:
            data = json.loads(ctx.job.metadata)
            phone_number = data.get("phone_number")
            config_dict  = data
    except Exception:
        pass

    try:
        if ctx.room.metadata:
            data = json.loads(ctx.room.metadata)
            if data.get("phone_number"):
                phone_number = data.get("phone_number")
            config_dict.update(data)
    except Exception:
        logger.warning("No valid JSON metadata in room.")

    fnc_ctx = TransferFunctions(ctx, phone_number)

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=sarvam.STT(
            model=config.STT_MODEL,
            language=config.STT_LANGUAGE,
            mode=config.STT_MODE,
        ),
        llm=_build_llm(config_dict.get("model_provider")),
        tts=_build_tts(config_dict.get("model_provider"), config_dict.get("voice_id")),
    )

    # IMPORTANT: attach hooks BEFORE session.start()
    attach_latency_hooks(session)

    await session.start(
        room=ctx.room,
        agent=OutboundAssistant(tools=list(fnc_ctx.function_tools.values())),
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVCTelephony(),
            close_on_disconnect=True,
        ),
    )

    # dial-out logic
    should_dial = False
    if phone_number:
        user_already_here = any(
            "sip_" in p.identity for p in ctx.room.remote_participants.values()
        )
        should_dial = not user_already_here

    if should_dial:
        logger.info(f"[LATENCY][SIP]  Dialing {phone_number} ...")
        t0 = time.perf_counter()
        try:
            await ctx.api.sip.create_sip_participant(
                api.CreateSIPParticipantRequest(
                    room_name=ctx.room.name,
                    sip_trunk_id=config.SIP_TRUNK_ID,
                    sip_call_to=phone_number,
                    participant_identity=f"sip_{phone_number}",
                    wait_until_answered=True,
                )
            )
            logger.info(f"[LATENCY][SIP]  ✅ {(time.perf_counter()-t0)*1000:.0f} ms — call answered")
            await session.generate_reply(instructions=config.INITIAL_GREETING)
        except Exception as e:
            logger.error(f"[LATENCY][SIP]  ✗ outbound call failed: {e}")
            ctx.shutdown()
    else:
        logger.info("User already in room — generating greeting")
        await session.generate_reply(instructions=config.fallback_greeting)


# =============================================================================
#  MAIN
# =============================================================================

if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="outbound-caller",
        )
    )