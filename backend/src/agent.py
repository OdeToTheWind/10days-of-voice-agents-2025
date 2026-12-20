"""Entry point for all ten voice agents.

One LiveKit worker serves every agent. The web app chooses an agent by naming
the room `va-<agent-key>-<random>`; this entrypoint reads the key and runs that
agent's module. Rooms without a key get the Day 1 assistant.

Agents live in `src/voice_agents/`, one module per day.
"""

import logging
import sys
from pathlib import Path

from dotenv import load_dotenv
from livekit.agents import JobContext, JobProcess, WorkerOptions, cli
from livekit.plugins import silero

# Make `voice_agents` importable however this file is started
# (`python src/agent.py dev`, the Dockerfile, or pytest).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from voice_agents import AGENTS, agent_key_from_room, load_agent_module

logger = logging.getLogger("agent")

load_dotenv(".env.local")


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext) -> None:
    key = agent_key_from_room(ctx.room.name)
    ctx.log_context_fields = {"room": ctx.room.name, "voice_agent": key}
    logger.info("Starting voice agent %s for room %s", key, ctx.room.name)
    await load_agent_module(key).run(ctx)


if __name__ == "__main__":
    # Import every agent up front so a broken module fails at startup, not mid-call.
    for _key in AGENTS:
        load_agent_module(_key)
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
