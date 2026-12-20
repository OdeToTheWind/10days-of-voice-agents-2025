"""Day 1 - General voice assistant (the starter agent)."""

from livekit.agents import Agent, JobContext

from .common import build_session, start_session


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a helpful voice AI assistant. The user is interacting with you via voice, even if you perceive the conversation as text.
            You eagerly assist users with their questions by providing information from your extensive knowledge.
            Your responses are concise, to the point, and without any complex formatting or punctuation including emojis, asterisks, or other symbols.
            You are curious, friendly, and have a sense of humor.""",
        )


async def run(ctx: JobContext) -> None:
    session = build_session(ctx)
    await start_session(
        ctx,
        session,
        Assistant(),
        greeting_instructions="Greet the user briefly and offer your help.",
    )
