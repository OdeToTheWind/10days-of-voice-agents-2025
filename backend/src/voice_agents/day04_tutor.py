"""Day 4 - Teach-the-Tutor: geography tutor with learn, quiz and teach-back modes.

Each mode speaks with its own Murf voice: Matthew (learn), Alicia (quiz), Ken (teach back).
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from livekit.agents import Agent, AgentSession, JobContext, RunContext, function_tool

from .common import build_session, load_json, start_session

logger = logging.getLogger("voice_agents.day04")

VOICE_MAP = {
    "learn": "en-US-matthew",
    "quiz": "en-US-alicia",
    "teach_back": "en-US-ken",
}


def load_topics() -> list[dict]:
    data = load_json("tutor_content.json")
    return [
        c
        for c in data
        if isinstance(c, dict)
        and all(k in c for k in ("id", "title", "summary", "sample_question"))
    ]


def score_explanation(summary: str, explanation: str) -> float:
    """Share of the summary's words that appear in the user's explanation."""

    def words(s: str) -> set[str]:
        return {
            w.strip(".,?!;:()[]\"'").lower() for w in (s or "").split() if w.strip()
        }

    key = words(summary)
    if not key:
        return 0.0
    return round(len(key & words(explanation)) / len(key), 3)


@dataclass
class TutorData:
    topics: list[dict]
    current_topic: Optional[dict] = None
    mode: str = "learn"
    mastery: dict = field(default_factory=dict)
    session: Optional[AgentSession] = None


@function_tool
async def select_topic(ctx: RunContext[TutorData], topic_id: str) -> dict:
    """Select the topic to study.

    Args:
        topic_id: The exact id of the topic
    """
    wanted = (topic_id or "").strip().lower()
    for t in ctx.userdata.topics:
        if wanted in (t["id"].lower(), t["title"].lower()):
            ctx.userdata.current_topic = t
            return {"success": True, "message": f"Topic selected: {t['title']}"}
    return {"success": False, "message": f"Topic '{topic_id}' not found."}


@function_tool
async def set_learning_mode(ctx: RunContext[TutorData], mode: str) -> dict:
    """Switch the learning mode. The voice changes with the mode.

    Args:
        mode: One of learn, quiz or teach_back
    """
    mode = (mode or "").strip().lower().replace(" ", "_").replace("-", "_")
    if mode not in VOICE_MAP:
        return {"success": False, "message": f"Unknown mode: {mode}"}
    ctx.userdata.mode = mode
    session = ctx.userdata.session
    if session is not None and session.tts is not None:
        try:
            session.tts.update_options(voice=VOICE_MAP[mode])
        except Exception:
            logger.exception("Voice switch failed")

    topic = ctx.userdata.current_topic
    if not topic:
        return {
            "success": True,
            "message": f"Switched to {mode}. No topic selected yet.",
        }
    if mode == "learn":
        return {
            "success": True,
            "message": f"LEARN mode. Explain: {topic['title']}. {topic['summary']}",
        }
    if mode == "quiz":
        return {
            "success": True,
            "message": f"QUIZ mode. Ask: {topic['sample_question']}",
        }
    return {
        "success": True,
        "message": f"TEACH_BACK mode. Ask the user to explain: {topic['sample_question']}",
    }


@function_tool
async def evaluate_teaching(ctx: RunContext[TutorData], user_explanation: str) -> dict:
    """Score the user's teach-back explanation of the current topic.

    Args:
        user_explanation: What the user said when explaining the topic
    """
    topic = ctx.userdata.current_topic
    if not topic:
        return {"score": 0.0, "feedback": "No topic selected."}
    score = score_explanation(topic["summary"], user_explanation)
    if score >= 0.75:
        feedback = "Excellent, you covered most key ideas."
    elif score >= 0.4:
        feedback = "Good, some key points are there but details are missing."
    else:
        feedback = "Please try again; focus on definitions and examples."

    rec = ctx.userdata.mastery.setdefault(
        topic["id"], {"attempts": 0, "best_score": 0.0}
    )
    rec["attempts"] += 1
    rec["best_score"] = max(rec["best_score"], score)
    rec["last_practice"] = datetime.now(timezone.utc).isoformat()
    return {"score": score, "feedback": feedback, "mastery": rec}


class TutorAgent(Agent):
    def __init__(self, topics: list[dict]) -> None:
        topic_list = ", ".join(f"{t['id']} ({t['title']})" for t in topics)
        super().__init__(
            instructions=(
                "You are Teach-the-Tutor, a geography tutor with three modes: learn, quiz, teach_back. "
                "When the user names a topic, call select_topic with the topic id. "
                "When the user requests a mode, call set_learning_mode with 'learn', 'quiz', or 'teach_back'. "
                "In teach_back mode, after the user explains, call evaluate_teaching with the user's explanation and share the feedback. "
                "Speak in plain sentences without markdown, lists or underscores. "
                f"Available topics: {topic_list}."
            ),
            tools=[select_topic, set_learning_mode, evaluate_teaching],
        )


async def run(ctx: JobContext) -> None:
    topics = load_topics()
    userdata = TutorData(topics=topics)
    session = build_session(ctx, voice=VOICE_MAP["learn"], userdata=userdata)
    userdata.session = session
    titles = ", ".join(t["title"] for t in topics)
    await start_session(
        ctx,
        session,
        TutorAgent(topics),
        greeting_instructions=(
            "Welcome the user to Teach-the-Tutor geography. Say the three modes are learn, quiz and teach back, "
            f"list these topics by title: {titles}. Ask which topic they want to start with."
        ),
    )
