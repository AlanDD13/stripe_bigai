"""Make `import app` work whether pytest runs from the repo root or from backend/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import os  # noqa: E402

# Tests are hermetic: values from a developer's .env must not switch on approver
# auth or disk persistence. Empty strings win over load_dotenv(), which never overrides.
os.environ["APPROVER_TOKEN"] = ""
os.environ["STATE_FILE"] = ""
