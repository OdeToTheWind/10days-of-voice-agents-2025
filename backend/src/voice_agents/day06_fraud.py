"""Day 6 - Fraud alert call from a (fictional) bank.

All data is fake. The agent never asks for card numbers, PINs, OTPs or passwords.
"""

import json
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated, Optional

from livekit.agents import Agent, JobContext, RunContext, function_tool
from pydantic import Field

from .common import DATA_DIR, build_session, runtime_path, start_session

logger = logging.getLogger("voice_agents.day06")

BANK_NAME = "Demo Bank"
FRAUD_DB_FILE = runtime_path("day06_fraud_cases.json")


def load_all_cases() -> list[dict]:
    if not FRAUD_DB_FILE.exists():
        shutil.copy(DATA_DIR / "fraud_cases_seed.json", FRAUD_DB_FILE)
    try:
        return json.loads(FRAUD_DB_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def save_all_cases(cases: list[dict]) -> None:
    FRAUD_DB_FILE.write_text(
        json.dumps(cases, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def find_case_by_username(username: str) -> Optional[dict]:
    wanted = (username or "").strip().lower()
    for c in load_all_cases():
        if (c.get("userName") or "").strip().lower() == wanted and c.get(
            "status"
        ) == "pending_review":
            return c
    return None


def update_case(case_id: int, **changes) -> bool:
    cases = load_all_cases()
    for c in cases:
        if c.get("id") == case_id:
            c.update(changes, updated_at=datetime.now(timezone.utc).isoformat())
            save_all_cases(cases)
            return True
    return False


@dataclass
class FraudData:
    case: Optional[dict] = None
    verified: bool = False


@function_tool
async def load_fraud_case_for_user(
    ctx: RunContext[FraudData],
    user_name: Annotated[str, Field(description="The name provided by the user")],
) -> str:
    """Load the pending fraud case for the customer's name."""
    case = find_case_by_username(user_name)
    if not case:
        return f"No pending fraud alert found for {user_name}. Ask them to confirm the spelling of their name."
    ctx.userdata.case = case
    ctx.userdata.verified = False
    return (
        f"Found a pending alert for {case['userName']}, card ending {case['cardEnding']}. "
        f"Before sharing details, ask this security question: {case['securityQuestion']}"
    )


@function_tool
async def verify_customer_identity(
    ctx: RunContext[FraudData],
    security_answer: Annotated[
        str, Field(description="Answer to the security question")
    ],
) -> str:
    """Check the customer's answer to the security question."""
    case = ctx.userdata.case
    if not case:
        return "No case loaded yet. Ask for the name on the account first."
    if (security_answer or "").strip().lower() == (
        case.get("securityAnswer") or ""
    ).strip().lower():
        ctx.userdata.verified = True
        return "Identity verified. You may now describe the suspicious transaction."
    update_case(case["id"], outcomeNote="Verification failed during call.")
    return (
        "The answer does not match. For security, do not share any details; "
        "ask the customer to call the number on the back of their card, then end the call politely."
    )


@function_tool
async def get_transaction_details(ctx: RunContext[FraudData]) -> str:
    """Read the suspicious transaction details. Only works after verification."""
    case = ctx.userdata.case
    if not case or not ctx.userdata.verified:
        return "Not verified. Do not share any transaction details."
    return (
        f"{case['transactionAmount']} at {case['transactionName']} ({case['transactionSource']}), "
        f"{case['transactionCategory']}, {case['transactionLocation']}, on {case['transactionTime']}, "
        f"card ending {case['cardEnding']}."
    )


@function_tool
async def mark_transaction_status(
    ctx: RunContext[FraudData],
    user_confirmed: Annotated[
        bool, Field(description="True if the customer made the transaction")
    ],
    additional_notes: Annotated[
        str, Field(description="Optional notes from the conversation")
    ] = "",
) -> str:
    """Mark the case as confirmed_safe or confirmed_fraud."""
    case = ctx.userdata.case
    if not case:
        return "No fraud case loaded."
    if not ctx.userdata.verified:
        return "Cannot update the case without successful identity verification."
    if user_confirmed:
        status, note = "confirmed_safe", "Customer confirmed transaction as legitimate."
    else:
        status, note = (
            "confirmed_fraud",
            "Customer denied the transaction. Card blocked and dispute raised (mock).",
        )
    note = f"{note} {additional_notes}".strip()
    update_case(case["id"], status=status, outcomeNote=note)
    case.update(status=status, outcomeNote=note)
    if user_confirmed:
        return f"Marked as legitimate. Card ending {case['cardEnding']} stays active."
    return (
        f"Marked as fraud. Card ending {case['cardEnding']} is blocked and a dispute was raised for "
        f"{case['transactionAmount']} (demo only)."
    )


class FraudAlertAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=f"""
You are a calm, professional fraud alert representative for {BANK_NAME}, calling about a suspicious card transaction.
Follow this secure flow:
1) Introduce yourself and ask who you are speaking with.
2) Call load_fraud_case_for_user with their name.
3) Ask the security question and call verify_customer_identity with the answer.
4) If verified, call get_transaction_details and read the merchant, amount, masked card ending and time.
5) Ask if they made the transaction, then call mark_transaction_status with user_confirmed true or false.
6) Explain the action taken and close the call politely.

Security: never ask for full card numbers, PINs, OTPs, CVV, passwords or other secrets.
Everything here is a fictional demo. Keep replies short and clear. (Demo customer: John.)
""",
            tools=[
                load_fraud_case_for_user,
                verify_customer_identity,
                get_transaction_details,
                mark_transaction_status,
            ],
        )


async def run(ctx: JobContext) -> None:
    session = build_session(ctx, voice="en-US-terrell", userdata=FraudData())
    await start_session(
        ctx,
        session,
        FraudAlertAgent(),
        greeting_instructions=f"Introduce yourself as the {BANK_NAME} fraud prevention team calling about a suspicious transaction, and ask who you are speaking with.",
    )
