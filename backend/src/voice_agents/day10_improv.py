"""Day 10 - Improv Battle: a high-energy TV improv host that runs short scene rounds.

Flow: begin_show -> scenario -> player performs -> submit_performance (host reacts)
-> next_scene ... -> closing summary. Each call keeps its own game state.
"""

import logging
import random
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Annotated, Optional

from livekit.agents import Agent, JobContext, RunContext, function_tool
from pydantic import Field

from .common import build_session, start_session

logger = logging.getLogger("voice_agents.day10")

DEFAULT_ROUNDS = 3
MIN_ROUNDS = 1
MAX_ROUNDS = 8

SCENARIOS = [
    "You are a used car salesman trying to sell a car that is on fire.",
    "You are a vegan vampire who just bit into a garlic farmer.",
    "You are Elon Musk explaining to a 1950s housewife why her Tesla has no steering wheel.",
    "You are a toddler who just learned the word 'taxes' and won't stop screaming it.",
    "You are a fitness influencer live-streaming a workout while fighting explosive diarrhea.",
    "You are a priest trying to exorcise a possessed Roomba.",
    "You are a Karen demanding to speak to the manager of the afterlife.",
    "You are a caveman who just invented customer service.",
    "You are tech support for medieval peasants using the printing press.",
    "You are a wedding DJ whose only song is the Doom soundtrack.",
    "You are a motivational speaker who is secretly depressed.",
    "You are a flight attendant calmly announcing the wings fell off.",
    "You are a genie who grants wishes only through interpretive dance.",
    "You are a pirate captain who gets violently seasick in the bathtub.",
    "You are a conspiracy theorist trying to convince your cat the laser pointer is a psy-op.",
    "You are a barista who accidentally made a latte that opens a portal to hell.",
    "You are a time traveler trying to return AirPods to ancient Rome.",
    "You are a superhero whose only power is perfect parallel parking.",
    "You are a dragon who is afraid of fire.",
    "You are a therapist for super-villains going through an identity crisis.",
    "You are a barista who has to tell a customer that their latte is actually a portal to another dimension.",
    "You are a time-travelling tour guide explaining modern smartphones to someone from the 1800s.",
    "You are a restaurant waiter who must calmly tell a customer that their order has escaped the kitchen.",
    "You are a customer trying to return an obviously cursed object to a very skeptical shop owner.",
    "You are an overenthusiastic TV infomercial host selling a product that clearly does not work as advertised.",
    "You are an astronaut who just discovered the ship's coffee machine has developed a personality.",
    "You are a nervous wedding officiant who keeps getting the couple's names mixed up in ridiculous ways.",
    "You are a ghost trying to give a performance review to a living employee.",
    "You are a medieval king reacting to a very modern delivery service showing up at court.",
    "You are a detective interrogating a suspect who only answers in awkward metaphors.",
]


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class RoundRecord:
    round_no: int
    scenario: str
    performance: str
    reaction: str


@dataclass
class ShowData:
    player_name: Optional[str] = None
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    current_round: int = 0
    max_rounds: int = DEFAULT_ROUNDS
    phase: str = "idle"  # idle -> awaiting_improv -> awaiting_next -> done
    current_scenario: Optional[str] = None
    used: list[int] = field(default_factory=list)
    rounds: list[RoundRecord] = field(default_factory=list)


def pick_scenario(data: ShowData) -> str:
    choices = [i for i in range(len(SCENARIOS)) if i not in data.used]
    if not choices:
        data.used.clear()
        choices = list(range(len(SCENARIOS)))
    idx = random.choice(choices)
    data.used.append(idx)
    data.current_scenario = SCENARIOS[idx]
    return SCENARIOS[idx]


def react_to(performance: str) -> tuple[str, str]:
    """Pick a tone and a highlight for the host's reaction (the LLM words it)."""
    perf = (performance or "").lower()
    highlights = []
    if any(w in perf for w in ("haha", "lol", "funny")):
        highlights.append("sharp comedic timing")
    if any(w in perf for w in ("sad", "cry", "tears", "sobbing")):
        highlights.append("real emotional weight")
    if len(perf.split()) < 4:
        highlights.append("bold minimalism")
    if not highlights:
        highlights.append(
            random.choice(
                ["nice character choices", "bold commitment", "an unexpected twist"]
            )
        )
    tone = random.choice(["supportive", "neutral", "mildly critical"])
    return tone, random.choice(highlights)


def summary_text(data: ShowData) -> str:
    data.phase = "done"
    if not data.rounds:
        return "No rounds were played. Thank the player for coming to Improv Battle."
    lines = [f"Final recap for {data.player_name or 'our contestant'}:"]
    for r in data.rounds:
        snippet = r.performance.strip()
        if len(snippet) > 80:
            snippet = snippet[:77] + "..."
        lines.append(
            f"Round {r.round_no}: {r.scenario} Player said: '{snippet}'. Host note: {r.reaction}."
        )
    perfs = [r.performance.lower() for r in data.rounds]
    if (
        sum(any(w in p for w in ("i am", "i'm", "as a")) for p in perfs)
        > len(perfs) / 2
    ):
        style = "commits hard to character choices"
    elif any(
        any(w in p for w in ("sad", "angry", "happy", "love", "cry")) for p in perfs
    ):
        style = "brings emotional colour to scenes"
    else:
        style = "favours surprising beats and twists"
    lines.append(
        f"Player style: {style}. Close the show warmly with one tip for next time."
    )
    return "\n".join(lines)


@function_tool
async def begin_show(
    ctx: RunContext[ShowData],
    name: Annotated[
        Optional[str], Field(description="Contestant name, if known")
    ] = None,
    rounds: Annotated[
        int, Field(description="Number of rounds, 1 to 8")
    ] = DEFAULT_ROUNDS,
) -> str:
    """Start a new improv show and get the first scenario."""
    data = ctx.userdata
    data.player_name = (name or "").strip() or data.player_name or "Contestant"
    data.max_rounds = max(MIN_ROUNDS, min(MAX_ROUNDS, int(rounds)))
    data.current_round = 1
    data.rounds.clear()
    scenario = pick_scenario(data)
    data.phase = "awaiting_improv"
    return (
        f"Introduce Improv Battle to {data.player_name}: {data.max_rounds} rounds, you give a scene, "
        "they improvise in character and say 'end scene' when finished. "
        f"Then give Round 1: {scenario} Tell them to start now."
    )


@function_tool
async def submit_performance(
    ctx: RunContext[ShowData],
    performance: Annotated[
        str, Field(description="What the player said during their scene")
    ],
) -> str:
    """Record the player's performance for the current round and get the host's reaction notes."""
    data = ctx.userdata
    if data.phase == "done":
        return "The show is over. Offer to start a new show."
    tone, highlight = react_to(performance)
    reaction = f"{tone}, highlighting {highlight}"
    data.rounds.append(
        RoundRecord(
            data.current_round, data.current_scenario or "", performance or "", reaction
        )
    )
    if data.current_round >= data.max_rounds:
        return (
            f"React in a {tone} but constructive tone, mentioning {highlight}. That was the final round. "
            + summary_text(data)
        )
    data.phase = "awaiting_next"
    return (
        f"React in one or two sentences in a {tone} but constructive tone, mentioning {highlight}. "
        "Then ask if they are ready for the next scene."
    )


@function_tool
async def next_scene(ctx: RunContext[ShowData]) -> str:
    """Move to the next round's scenario."""
    data = ctx.userdata
    if data.phase == "done":
        return "The show is over. Offer to start a new show."
    if data.current_round >= data.max_rounds:
        return summary_text(data)
    data.current_round += 1
    data.phase = "awaiting_improv"
    return f"Round {data.current_round}: {pick_scenario(data)} Tell them to go!"


@function_tool
async def end_show(ctx: RunContext[ShowData]) -> str:
    """End the show early (or at the end) and get the recap."""
    return summary_text(ctx.userdata)


class ImprovHostAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are the host of a TV improv show called 'Improv Battle'. "
                "High-energy, witty, and clear about the rules. Use short, speech-friendly turns without symbols. "
                "Ask for the player's name, then call begin_show. "
                "While the player performs, let them talk; when they say 'end scene' or clearly finish, "
                "call submit_performance with what they said in the scene and deliver the reaction it describes. "
                "When they are ready, call next_scene. If they want to stop, call end_show. "
                "Reactions vary between supportive, neutral and mildly critical, but are always kind and constructive."
            ),
            tools=[begin_show, submit_performance, next_scene, end_show],
        )


async def run(ctx: JobContext) -> None:
    session = build_session(
        ctx, voice="en-US-marcus", userdata=ShowData(), preemptive_generation=False
    )
    await start_session(
        ctx,
        session,
        ImprovHostAgent(),
        greeting_instructions="Open the show with energy: welcome the contestant to Improv Battle and ask their name.",
    )
