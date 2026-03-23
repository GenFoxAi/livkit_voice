import os
import asyncio
from dotenv import load_dotenv
from livekit.agents import metrics

from livekit import agents, api
from livekit.agents import AgentSession, Agent, RoomInputOptions

class DummyVAD: pass
class DummySTT: pass
class DummyLLM: pass
class DummyTTS: pass

session = AgentSession(
    vad=DummyVAD(),
    stt=DummySTT(),
    llm=DummyLLM(),
    tts=DummyTTS(),
)

@session.on("metrics_collected")
def test_metrics(metrics):
    print("METRICS EVENT", metrics)

print("Listener added!")
