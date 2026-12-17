"""Start the shared UI on loopback. Use existing Go credentials only in this process."""
import json
import os
from pathlib import Path
import sys


def configure():
    if not os.environ.get("OPENCODE_API_KEY") and not Path(".streamlit/secrets.toml").is_file():
        path = Path.home() / ".local/share/opencode/auth.json"
        try:
            entry = json.loads(path.read_text("utf-8-sig")).get("opencode-go", {})
            if entry.get("type") == "api" and isinstance(entry.get("key"), str):
                os.environ["OPENCODE_API_KEY"] = entry["key"]
        except (OSError, ValueError, AttributeError):
            pass


if __name__ == "__main__":
    from streamlit.web import cli

    configure()
    sys.argv = ["streamlit", "run", str(Path(__file__).with_name("cloud_app.py")),
                "--server.address=127.0.0.1", "--server.headless=true", *sys.argv[1:]]
    sys.exit(cli.main())
