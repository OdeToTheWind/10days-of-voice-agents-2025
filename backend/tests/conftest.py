import os
import sys
import tempfile
from pathlib import Path

# Agents write orders/leads/logs here instead of the repo during tests.
os.environ.setdefault("VOICE_AGENTS_RUNTIME_DIR", tempfile.mkdtemp(prefix="voice-agents-test-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
