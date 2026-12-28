import os
import sys
from pathlib import Path

import pytest

outputs = Path(os.environ["TEST_UNDECLARED_OUTPUTS_DIR"])
options = [
    "-c",
    "pytest.ini",
    "--rootdir=.",
    "-p",
    "no:cacheprovider",
    f"--output={outputs / 'failures'}",
    f"--report-json={outputs / 'results.json'}",
]
if os.environ.get("LIGHTPANDA"):
    options += ["--screenshot=off", "--video=off", "--tracing=off"]
sys.exit(pytest.main([*options, *sys.argv[1:]]))
