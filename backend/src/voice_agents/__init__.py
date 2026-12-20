"""The ten voice agents from the 10 Days of Voice Agents challenge.

`AGENTS` maps each agent's key to the module that runs it. The frontend puts
the key in the room name (`va-<key>-<random>`); `agent.py` reads it back and
starts the matching agent.
"""

import importlib
from types import ModuleType

AGENTS: dict[str, str] = {
    "day01-assistant": "day01_assistant",
    "day02-barista": "day02_barista",
    "day03-wellness": "day03_wellness",
    "day04-tutor": "day04_tutor",
    "day05-sdr": "day05_sdr",
    "day06-fraud": "day06_fraud",
    "day07-grocery": "day07_grocery",
    "day08-game-master": "day08_game_master",
    "day09-ecommerce": "day09_ecommerce",
    "day10-improv": "day10_improv",
}
DEFAULT_AGENT = "day01-assistant"
ROOM_PREFIX = "va-"


def agent_key_from_room(room_name: str) -> str:
    """Return the agent key encoded in a room name, or the default agent."""
    if room_name.startswith(ROOM_PREFIX):
        rest = room_name[len(ROOM_PREFIX) :]
        # Longest key first so a key that is a prefix of another can't shadow it.
        for key in sorted(AGENTS, key=len, reverse=True):
            if rest == key or rest.startswith(key + "-"):
                return key
    return DEFAULT_AGENT


def load_agent_module(key: str) -> ModuleType:
    return importlib.import_module(f"{__name__}.{AGENTS[key]}")
