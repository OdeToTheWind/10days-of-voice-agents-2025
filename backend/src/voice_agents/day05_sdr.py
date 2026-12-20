"""Day 5 - Sales Development Rep for Razorpay: answers FAQ questions and captures leads."""

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from livekit.agents import Agent, JobContext, RunContext, function_tool

from .common import build_session, load_json, runtime_path, start_session

logger = logging.getLogger("voice_agents.day05")

LEADS_FILE = runtime_path("day05_leads.jsonl")
STOPWORDS = {
    "the",
    "and",
    "for",
    "you",
    "your",
    "does",
    "what",
    "how",
    "can",
    "are",
    "with",
    "long",
    "take",
    "much",
    "about",
    "tell",
    "there",
    "any",
    "have",
    "will",
    "razorpay",
    "is",
    "do",
}
LEAD_FIELDS = ("name", "company", "email", "role", "use_case", "team_size", "timeline")


def find_faq_answer(faq: dict, query: str) -> str:
    """Keyword search over the FAQ; falls back to the company description."""
    q = (query or "").strip().lower()
    if not q:
        return faq.get("company", {}).get("description", "")
    words = [w for w in re.findall(r"\w+", q) if len(w) > 2 and w not in STOPWORDS]
    if not words:  # e.g. "what does Razorpay do?"
        return faq.get("company", {}).get("description", "")
    best, best_score = None, 0
    for entry in faq.get("faqs", []):
        question, answer = entry.get("q", "").lower(), entry.get("a", "").lower()
        # A word found in the FAQ question counts more than one found in the answer.
        score = sum(
            2 if w.rstrip("s") in question else 1 if w.rstrip("s") in answer else 0
            for w in words
        )
        matched = sum(1 for w in words if w.rstrip("s") in question + " " + answer)
        # Most of the user's key words must appear, so "pay with crypto"
        # doesn't match the payments answer on "pay" alone.
        if matched * 2 <= len(words):
            continue
        if score > best_score:
            best, best_score = entry, score
    if best:
        return best["a"]
    return "That is not covered in the FAQ. Offer to have a Razorpay specialist follow up by email."


def persist_lead(lead: dict) -> None:
    with LEADS_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(lead, ensure_ascii=False) + "\n")


@dataclass
class SdrData:
    faq: dict
    lead: dict = field(default_factory=dict)
    saved: bool = False


class SdrAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are an SDR (Sales Development Representative) voice agent representing Razorpay.\n"
                "Greet warmly, ask what brought the visitor here, discover their needs, and answer product, "
                "pricing and company questions only with the find_faq tool. Do not invent facts that are not in the FAQ.\n"
                "Naturally collect these lead fields: name, company, email, role, use_case, team_size, timeline. "
                "Store each one with update_lead_field as soon as you hear it.\n"
                "When the user says they are done, give a short verbal summary of who they are and what they need, "
                "then call save_lead.\n"
                "Keep replies short, friendly and helpful."
            )
        )

    @function_tool
    async def find_faq(self, context: RunContext[SdrData], query: str) -> str:
        """Look up an answer in the Razorpay FAQ.

        Args:
            query: The user's question about Razorpay
        """
        return find_faq_answer(context.userdata.faq, query)

    @function_tool
    async def update_lead_field(
        self, context: RunContext[SdrData], field_name: str, value: str
    ) -> dict:
        """Store one lead field.

        Args:
            field_name: One of name, company, email, role, use_case, team_size, timeline
            value: The value the user gave
        """
        key = (field_name or "").strip().lower().replace(" ", "_")
        if key not in LEAD_FIELDS:
            return {
                "ok": False,
                "message": f"Unknown field. Use one of {', '.join(LEAD_FIELDS)}.",
            }
        context.userdata.lead[key] = value
        missing = [f for f in LEAD_FIELDS if not context.userdata.lead.get(f)]
        return {"ok": True, "lead": context.userdata.lead, "still_missing": missing}

    @function_tool
    async def save_lead(self, context: RunContext[SdrData], summary: str = "") -> dict:
        """Save the lead at the end of the conversation.

        Args:
            summary: One or two sentence summary of the conversation
        """
        lead = {f: context.userdata.lead.get(f, "") for f in LEAD_FIELDS}
        lead["summary"] = summary
        lead["timestamp"] = datetime.now(timezone.utc).isoformat()
        persist_lead(lead)
        context.userdata.saved = True
        return {"saved": True, "lead": lead}


async def run(ctx: JobContext) -> None:
    userdata = SdrData(faq=load_json("razorpay_faq.json"))
    session = build_session(ctx, userdata=userdata)

    async def save_unsaved_lead() -> None:
        # If the user hangs up before save_lead runs, keep whatever was collected.
        if userdata.lead and not userdata.saved:
            persist_lead(
                {
                    **userdata.lead,
                    "summary": "auto-saved at end of call",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )

    ctx.add_shutdown_callback(save_unsaved_lead)
    await start_session(
        ctx,
        session,
        SdrAgent(),
        greeting_instructions="Greet the visitor as a Razorpay representative and ask what brought them here today.",
    )
