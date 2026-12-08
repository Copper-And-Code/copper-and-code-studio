import re
from pathlib import Path

import pytest

from copper_and_code_studio import __version__

ROOT = Path(__file__).parents[1]


@pytest.mark.parametrize(("name", "word"), [("README.md", "Status"), ("README.it.md", "Stato")])
def test_the_status_line_of_the_readme_names_the_current_version(name, word):
    text = (ROOT / name).read_text(encoding="utf-8")
    found = re.findall(rf"^> \*\*{word}: (\S+) \(", text, flags=re.MULTILINE)
    assert found == [__version__], f"{name}: status line says {found}, the package is {__version__}"
