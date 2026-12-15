# Resolve Streamlit AppTest paths from the project root, as the existing page
# checks use project-relative paths while AppTest resolves paths from tests/.
from pathlib import Path
from streamlit.testing.v1 import AppTest

_original_from_file = AppTest.from_file.__func__


def _project_relative_from_file(cls, script_path, *, default_timeout=3):
    path = Path(script_path)
    if not path.is_absolute() and not path.exists():
        path = Path(__file__).resolve().parent / path
    return _original_from_file(cls, path, default_timeout=default_timeout)


AppTest.from_file = classmethod(_project_relative_from_file)
