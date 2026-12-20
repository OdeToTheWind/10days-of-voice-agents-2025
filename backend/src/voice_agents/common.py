"""Shared building blocks for all ten voice agents.

Every day's agent uses the same voice pipeline (Deepgram STT, Gemini LLM,
Murf Falcon TTS, LiveKit turn detector, Silero VAD). Only the persona,
voice, tools and per-session state differ, so this module builds the
session once and each agent module supplies the rest.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    MetricsCollectedEvent,
    RoomInputOptions,
    metrics,
    tokenize,
)
from livekit.plugins import deepgram, google, murf, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("voice_agents")

PACKAGE_DIR = Path(__file__).resolve().parent
# Read-only seed data that ships with the repo.
DATA_DIR = PACKAGE_DIR / "data"
# Files the agents write while running (orders, leads, logs). Git-ignored.
RUNTIME_DIR = Path(
    os.getenv("VOICE_AGENTS_RUNTIME_DIR", PACKAGE_DIR.parent.parent / "runtime-data")
)

DEFAULT_LLM_MODEL = "gemini-2.5-flash"


def runtime_path(*parts: str) -> Path:
    """Return a path inside the runtime data folder, creating parent folders."""
    path = RUNTIME_DIR.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def load_json(name: str) -> Any:
    """Load a JSON seed file from the data folder."""
    with (DATA_DIR / name).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def build_session(
    ctx: JobContext,
    *,
    voice: str = "en-US-matthew",
    style: str | None = "Conversation",
    llm_model: str = DEFAULT_LLM_MODEL,
    userdata: Any = None,
    preemptive_generation: bool = True,
) -> AgentSession:
    """Create the shared STT -> LLM -> TTS pipeline for one call."""
    kwargs: dict[str, Any] = {}
    if userdata is not None:
        kwargs["userdata"] = userdata

    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(model=llm_model),
        tts=murf.TTS(
            voice=voice,
            style=style,
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata.get("vad"),
        preemptive_generation=preemptive_generation,
        **kwargs,
    )

    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent) -> None:
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage() -> None:
        logger.info("Usage: %s", usage_collector.get_summary())

    ctx.add_shutdown_callback(log_usage)
    return session


async def start_session(
    ctx: JobContext,
    session: AgentSession,
    agent: Agent,
    *,
    greeting_instructions: str | None = None,
) -> None:
    """Start the session in the room, connect, and optionally greet first."""
    await session.start(
        agent=agent,
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC()
        ),
    )
    await ctx.connect()
    if greeting_instructions:
        session.generate_reply(instructions=greeting_instructions)
