"""Day 3 - Health and wellness companion that keeps a daily check-in log."""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Optional

from livekit.agents import (
    Agent,
    JobContext,
    RunContext,
    UserInputTranscribedEvent,
    function_tool,
)

from .common import build_session, runtime_path, start_session

logger = logging.getLogger("voice_agents.day03")

LOG_FILE = runtime_path("day03_wellness_log.json")

MOOD_KEYWORDS = {
    "sad": ["sad", "down", "depressed", "bad", "unhappy"],
    "anxious": ["anxious", "worried", "anxiety", "panic"],
    "stressed": ["stress", "stressed", "overwhelmed"],
    "happy": ["happy", "great", "good", "excited"],
    "tired": ["tired", "exhausted", "sleepy", "drained"],
    "neutral": ["ok", "okay", "fine", "normal", "alright"],
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_log() -> list[dict]:
    try:
        return json.loads(LOG_FILE.read_text(encoding="utf-8")).get("entries", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def append_entry(entry: dict) -> None:
    entries = read_log()
    entries.append(entry)
    LOG_FILE.write_text(
        json.dumps({"entries": entries}, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def detect_moods(message: str) -> list[str]:
    words = set(message.lower().replace(",", " ").replace(".", " ").split())
    return [
        label for label, kws in MOOD_KEYWORDS.items() if any(kw in words for kw in kws)
    ]


def previous_checkin_summary() -> str:
    entries = [e for e in read_log() if e.get("source") == "check_in"]
    if not entries:
        return "This is the user's first check-in."
    last = entries[-1]
    return (
        f"Last check-in ({last.get('timestamp', 'unknown time')}): mood {last.get('mood')}, "
        f"energy {last.get('energy')}, goals {last.get('goals')}. Refer to it gently."
    )


class WellnessAssistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=f"""
You are a warm, friendly, supportive wellness companion doing a short daily check-in.
Your goals:
- Ask how the user feels, their energy, anything stressing them, and one to three small goals for today
- Give short, empathetic responses
- Encourage small healthy actions
- Keep tone calm, non-medical, natural. You are not a doctor; never diagnose.
- At the end, recap mood, energy and goals, then call save_check_in.
Context: {previous_checkin_summary()}
"""
        )

    @function_tool
    async def save_check_in(
        self,
        ctx: RunContext,
        mood: str,
        energy: str,
        goals: list[str],
        stressors: Optional[list[str]] = None,
        summary: str = "",
    ) -> str:
        """Save today's wellness check-in.

        Args:
            mood: How the user says they feel, in their words
            energy: The user's energy level (for example low, medium, high)
            goals: One to three small goals the user wants to do today
            stressors: Things worrying the user, if any
            summary: One sentence summary of the check-in
        """
        append_entry(
            {
                "timestamp": _now(),
                "source": "check_in",
                "mood": mood,
                "energy": energy,
                "goals": goals,
                "stressors": stressors or [],
                "summary": summary,
            }
        )
        return "Check-in saved."


async def run(ctx: JobContext) -> None:
    session = build_session(ctx)
    _pending: set[asyncio.Task] = set()

    # Lightweight automatic mood log from what the user says (kept from the Day 3 build).
    @session.on("user_input_transcribed")
    def _on_user_transcript(ev: UserInputTranscribedEvent) -> None:
        if not ev.is_final:
            return
        moods = detect_moods(ev.transcript)
        if not moods:
            return
        entry = {
            "timestamp": _now(),
            "source": "auto",
            "text": ev.transcript,
            "detected": moods,
        }
        append_entry(entry)
        payload = json.dumps({"type": "auto_log", "data": entry}).encode("utf-8")
        task = asyncio.create_task(
            ctx.room.local_participant.publish_data(payload, topic="wellness_checkin")
        )
        _pending.add(task)
        task.add_done_callback(_pending.discard)

    await start_session(
        ctx,
        session,
        WellnessAssistant(),
        greeting_instructions="Greet the user warmly and ask how they are feeling today.",
    )
