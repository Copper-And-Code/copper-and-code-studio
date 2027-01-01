import re
from pathlib import Path

from copper_and_code_studio import __version__
from copper_and_code_studio.mcp_server import TOOLS

ROOT = Path(__file__).parents[1]
# The pages a reader meets first: each has a line such as "> **Status: 0.10.0 (".
STATUS_PAGES = {"README.md", "README.it.md", "docs/index.md", "docs/index.it.md"}
STATUS_LINE = re.compile(r"^> \*\*(?:Status|Stato): (\S+)", re.MULTILINE)


def status_lines():
    """The versions in the status lines of every page, by page: a page added later is found too."""
    pages = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]
    found = {page.relative_to(ROOT).as_posix(): STATUS_LINE.findall(page.read_text(encoding="utf-8")) for page in pages}
    return {name: versions for name, versions in found.items() if versions}


def test_every_status_line_names_the_current_version():
    lines = status_lines()
    assert STATUS_PAGES <= lines.keys(), f"no status line in {sorted(STATUS_PAGES - lines.keys())}"
    wrong = {name: versions for name, versions in lines.items() if versions != [__version__]}
    assert not wrong, f"the package is {__version__}, these pages say another version: {wrong}"


def test_the_status_page_names_the_current_version():
    text = (ROOT / "docs/status.md").read_text(encoding="utf-8")
    assert re.findall(r"^Version (\S+) is published", text, flags=re.MULTILINE) == [__version__]


def test_the_two_readmes_say_how_many_tools_the_mcp_server_has():
    said = {name: re.findall(r"\[(?:MCP server|server MCP)\]\(docs/mcp\.md\) (?:with|con) (\d+) (?:tools|strumenti)", (ROOT / name).read_text(encoding="utf-8")) for name in ("README.md", "README.it.md")}
    assert said["README.it.md"] == said["README.md"]
    assert said["README.md"] == [str(len(TOOLS))]  # and the server really has them
