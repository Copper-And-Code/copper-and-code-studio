#!/usr/bin/env python3
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # the Studio of this tree: the demos are its exports, also when another one is installed

from copper_and_code_studio.build.budget import measure_budget  # noqa: E402
from copper_and_code_studio.build.preview import prepare_page, render_with_log  # noqa: E402
from copper_and_code_studio.build.release import THIRD_PARTY_LICENSES  # noqa: E402
from copper_and_code_studio.build.visual import rgb565_to_rgb, write_png  # noqa: E402
from copper_and_code_studio.build.program import prepare_program, program_board  # noqa: E402
from copper_and_code_studio.build.web import RUNTIME_FILES, build_web, copy_program_files, copy_program_runtime, web_runtime, web_template  # noqa: E402
from copper_and_code_studio.core.model import Project  # noqa: E402
from copper_and_code_studio.platform import RUNTIME_ENTRY, runtime_environment, runtime_path  # noqa: E402

REPOSITORY = "https://github.com/Copper-And-Code/copper-and-code-studio"
FIELDS = {"id", "name", "description", "kind", "page", "prompt", "prompt_note", "order"}
PROGRAM_FIELDS = FIELDS | {"entry"}  # a program without pages: the file to run, in the same folder
OPTIONAL_FIELDS = {"description_it"}  # the description in Italian, for the Italian gallery; English when missing
# The languages of the site besides English, as mkdocs-static-i18n builds them: each in a folder of its own.
LANGUAGES = ("it",)
# Pages of the site that moved: old path -> new path, both relative to the site; each gets a page that redirects.
MOVED = {"ha-panel.it/": "it/ha-panel/", "ha-panel.de/": "ha-panel-de/",
         "demos/breakout/": "demos/bricks/", "demos/simon/": "demos/repeat/"}  # the games got generic names


# The videos of the Videos page, (id, title, text, text in Italian), made by tools/showreel into build/showreel/<id>/; the README shows README_GIF.
VIDEOS = (
    ("eim-01", "EIM-01 industrial monitor", "Five pages and 256 widgets on an STM32H7 board at 1024×600: a property changed, a handler written from the Events tab, the general code, then the app touched in the simulator.",
     "Cinque pagine e 256 widget su una board STM32H7 a 1024×600: una proprietà cambiata, un gestore scritto dalla scheda Eventi, il codice generale, poi l'app toccata nel simulatore."),
    ("weather", "Weather", "A forecast for a 480×480 ESP32 screen, with images, a Python module and a settings page; in the simulator the cities change and the switch moves to °F.",
     "Le previsioni per uno schermo ESP32 480×480, con immagini, un modulo Python e una pagina di impostazioni; nel simulatore cambiano le città e l'interruttore passa a °F."),
    ("snake", "Snake", "A game: a timer moves the snake and touches turn it. The run is played with taps on the simulator screen.",
     "Un gioco: un timer muove il serpente e i tocchi lo fanno girare. La partita è giocata con tocchi sullo schermo del simulatore."),
    ("block-drop", "Block Drop", "A falling-block game for the 480×480 ESP32 screen: the keys call the general code, which turns and drops the pieces; in the simulator the keys are touched.",
     "Un gioco di blocchi che cadono per lo schermo ESP32 480×480: i tasti chiamano il codice generale, che gira e lascia cadere i pezzi; nel simulatore i tasti vengono toccati."),
    ("crossword", "Crossword", "A new puzzle every time, built from a list of words with their clues: a touch on the grid finds the square, the keyboard types, Reveal fills in a word, and the language button starts a puzzle in Italian.",
     "Un cruciverba nuovo ogni volta, costruito da un elenco di parole con le definizioni: un tocco sulla griglia trova la casella, la tastiera scrive, Reveal completa una parola, e il pulsante della lingua avvia un cruciverba in italiano."),
    ("clock", "Clock", "An analog clock drawn by the code: each hand is an LVGL line moved by a timer. In the simulator the time is the PC's.",
     "Un orologio analogico disegnato dal codice: ogni lancetta è una linea LVGL mossa da un timer. Nel simulatore l'ora è quella del PC."),
    ("ha-panel", "HA Panel", "A Home Assistant wall panel: lights, plugs, rooms, weather and energy in five tabs. In the simulator the values are invented; on the board the panel is a device of Home Assistant.",
     "Un pannello a muro per Home Assistant: luci, prese, stanze, meteo ed energia in cinque schede. Nel simulatore i valori sono inventati; sulla board il pannello è un dispositivo di Home Assistant."),
)
README_GIF = ("eim-01-short", "eim-01-short.gif")
SHOWREEL = "build/showreel"
MEDIA = "media/showreel"


class ProgramDemo:
    """What the gallery needs of a program without pages: its name and the size of its screen."""

    def __init__(self, entry):
        self.entry = entry
        self.projectName = entry.parent.name
        board, width, height = program_board()
        self.board = board
        self.display = type("Display", (), {"width": width, "height": height})()


def load_demos(root=ROOT):
    demos = []
    # examples/shell/demo.json, and the projects in a folder for each screen size: examples/480x480/clock
    paths = [*(root / "examples").glob("*/demo.json"), *(root / "examples").glob("[0-9]*x[0-9]*/*/demo.json")]
    for metadata_path in sorted(paths):
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        expected = PROGRAM_FIELDS if metadata.get("kind") == "program" else FIELDS
        if not expected <= set(metadata) <= expected | OPTIONAL_FIELDS:
            raise ValueError(f"{metadata_path}: expected fields {sorted(expected)}, and optionally {sorted(OPTIONAL_FIELDS)}")
        if metadata["id"] != metadata_path.parent.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", metadata["id"]):
            raise ValueError(f"{metadata_path}: id must be a URL-safe name matching its folder")
        for field in ("name", "description", *sorted(OPTIONAL_FIELDS & set(metadata))):
            if not isinstance(metadata[field], str) or not metadata[field].strip():
                raise ValueError(f"{metadata_path}: {field} must be a non-empty string")
        if metadata["kind"] not in ("game", "application", "program"):
            raise ValueError(f"{metadata_path}: kind must be game, application or program")
        if not isinstance(metadata["order"], int) or isinstance(metadata["order"], bool):
            raise ValueError(f"{metadata_path}: order must be an integer")
        if metadata["prompt"] is not None and not isinstance(metadata["prompt"], str):
            raise ValueError(f"{metadata_path}: prompt must be a string or null")
        if metadata["prompt_note"] is not None and not isinstance(metadata["prompt_note"], str):
            raise ValueError(f"{metadata_path}: prompt_note must be a string or null")
        if metadata["prompt"] is None and not metadata["prompt_note"]:
            raise ValueError(f"{metadata_path}: a missing prompt needs prompt_note")
        metadata["folder"] = metadata_path.parent.relative_to(root).as_posix()  # for the link to its source
        if metadata["kind"] == "program":
            entry = metadata_path.parent / str(metadata["entry"])
            if Path(str(metadata["entry"])).name != metadata["entry"] or entry.suffix != ".py" or not entry.is_file():
                raise ValueError(f"{metadata_path}: entry must be a .py file of the folder")
            if metadata["page"] is not None:
                raise ValueError(f"{metadata_path}: a program has no pages: page must be null")
            demos.append((metadata, ProgramDemo(entry)))
            continue
        project = Project.load(metadata_path.with_name("project.json"))
        names = [page.name for page in project.pages]
        if metadata["page"] is not None and metadata["page"] not in names:
            raise ValueError(f"{metadata_path}: page must be null or one of {names}")
        demos.append((metadata, project))
    identifiers = [metadata["id"] for metadata, _project in demos]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Demo ids must be unique: they are the addresses of the demos on the site")
    orders = [metadata["order"] for metadata, _project in demos]
    if len(orders) != len(set(orders)):
        raise ValueError("Demo order values must be unique")
    return sorted(demos, key=lambda item: item[0]["order"])


THUMBNAIL_SECONDS = 1.5  # what a visitor sees once the app has started: Crossword builds its puzzle at the first tick


def running_frame(project, page_index, seconds=THUMBNAIL_SECONDS):
    """The screen of the app after it has run for seconds in real time, and its output; (None, output) without one.

    The headless runtime writes the dump at every frame, so the last complete one is taken while it runs.
    """
    expected = project.display.width * project.display.height * 2
    with tempfile.TemporaryDirectory(prefix="site-thumbnail-") as temporary:
        directory = Path(temporary)
        prepare_page(project, page_index, directory)
        frame, output = directory / "frame.raw", directory / "output.txt"
        environment = runtime_environment(LVSIM_HEADLESS="1", LVSIM_DUMP=str(frame))
        with open(output, "wb") as log:
            process = subprocess.Popen([str(runtime_path()), *RUNTIME_ENTRY], cwd=directory, env=environment, stdout=log, stderr=subprocess.STDOUT)
            pixels = None
            try:
                time.sleep(seconds)
                for _attempt in range(100):  # a dump being written is shorter than a frame
                    data = frame.read_bytes() if frame.exists() else b""
                    if len(data) == expected:
                        pixels = data
                        break
                    if process.poll() is not None:
                        break
                    time.sleep(0.02)
            finally:
                process.kill()
                process.wait()
        text = output.read_text(encoding="utf-8", errors="replace")
    if "Traceback (most recent call last)" in text:
        return None, text
    return pixels, text


def write_thumbnail(project, page_index, path):
    pixels, log = running_frame(project, page_index)
    if pixels is None:  # the first frame, as the designer draws it
        pixels, log = render_with_log(project, page_index, design_only=False)
    if pixels is None:
        raise RuntimeError(f"Could not render {project.projectName}: {log.strip()}")
    save_thumbnail(rgb565_to_rgb(pixels), project.display.width, project.display.height, path)
    return log


def program_thumbnail(program, path, keys=b"ls\r"):
    """The screen of a program in the simulator for Linux, after it has started and typed keys."""
    width, height = program.display.width, program.display.height
    with tempfile.TemporaryDirectory(prefix="site-program-") as temporary:
        temporary = Path(temporary)
        saved = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(temporary / "config")  # the flash of this run, not the user's
        try:
            prepared = prepare_program(program.entry, width, height, program.board)
        finally:
            if saved is None:
                os.environ.pop("XDG_CONFIG_HOME")
            else:
                os.environ["XDG_CONFIG_HOME"] = saved
        frame = temporary / "frame.raw"
        environment = {**os.environ, "MICROPYPATH": ".", "LVSIM_HEADLESS": "1", "LVSIM_DUMP": str(frame), **prepared["environment"]}
        for name in ("LVSIM_CONNECT", "LVSIM_TOKEN", "LVSIM_SOCKET"):
            environment.pop(name, None)
        process = subprocess.Popen([str(runtime_path()), *prepared["arguments"]], cwd=prepared["boot"], env=environment, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(2)
            process.stdin.write(keys)
            process.stdin.flush()
            time.sleep(1.5)
        finally:
            process.kill()
            process.wait()
        data = frame.read_bytes() if frame.exists() else b""
        if len(data) != width * height * 2:
            raise RuntimeError(f"Could not capture {program.projectName}: no frame from the simulator")
    save_thumbnail(rgb565_to_rgb(data), width, height, path)


def save_thumbnail(rgb, width, height, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if width <= 480:
        write_png(path, rgb, width, height)
    else:
        image = QImage(rgb, width, height, width * 3, QImage.Format.Format_RGB888).copy()
        image = image.scaled(480, max(1, round(height * 480 / width)), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        if not image.save(str(path)):
            raise RuntimeError(f"Could not write thumbnail {path}")


# The words of the generated pages, in English and in the languages of LANGUAGES.
WORDS = {
    "en": {
        "gallery_title": "Browser demos",
        "gallery_intro": "These applications and games run locally in your browser on one shared WebAssembly runtime. The flash and RAM figures are measured by the IDE; RAM is a 64-bit simulator estimate and overestimates 32-bit boards.\n\nThe demos made of pages are projects in the `examples/` folder of the repository: open their `project.json` in the IDE on the PC, or choose them from **File → Open Example** in [the IDE in the browser](https://copper-and-code.github.io/copper-and-code-studio-web/), which is experimental.",
        "initial_page": "initial page", "type": "Type", "resolution": "Resolution", "not_measured": "Not measured",
        "play": "Play", "source": "Source project", "prompt": "Creation prompt",
        "kinds": {"game": "Game", "application": "Application", "program": "Program"},
        "videos_title": "Videos",
        "videos_intro": "Short videos of the IDE building an example and running it. Each is a scripted replay: "
                        "[a tool of the repository](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/tools/showreel) "
                        "drives the real IDE, adds the widgets, types the code and plays touches in the simulator. "
                        "The design part is sped up; the run is in real time. They are not recordings of a person at work.",
        "try_it": "Try it in your browser",
    },
    "it": {
        "gallery_title": "Demo nel browser",
        "gallery_intro": "Queste applicazioni e questi giochi girano nel tuo browser, su un unico runtime WebAssembly condiviso. Le cifre di flash e RAM sono misurate dall'IDE; la RAM è una stima del simulatore a 64 bit e sovrastima le board a 32 bit.\n\nLe demo fatte di pagine sono progetti nella cartella `examples/` del repository: apri il loro `project.json` nell'IDE sul PC, oppure sceglile da **File → Open Example** nell'[IDE nel browser](https://copper-and-code.github.io/copper-and-code-studio-web/), che è sperimentale. Le descrizioni sono in italiano; i prompt sono quelli scritti, in inglese.",
        "initial_page": "pagina iniziale", "type": "Tipo", "resolution": "Risoluzione", "not_measured": "Non misurata",
        "play": "Gioca", "source": "Progetto sorgente", "prompt": "Prompt di creazione",
        "kinds": {"game": "Gioco", "application": "Applicazione", "program": "Programma"},
        "videos_title": "Video",
        "videos_intro": "Brevi video dell'IDE che costruisce un esempio e lo esegue. Ognuno è una replica scritta: "
                        "[uno strumento del repository](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/tools/showreel) "
                        "guida il vero IDE, aggiunge i widget, scrive il codice e tocca lo schermo del simulatore. "
                        "La parte di disegno è accelerata; l'esecuzione è in tempo reale. Non sono registrazioni di una persona al lavoro.",
        "try_it": "Provalo nel browser",
    },
}


def to_root(language):
    """The way from a generated page of the language (demos/ or videos/) to the root of the site."""
    return "../" if language == "en" else "../../"


def size_text(value, language="en"):
    return WORDS[language]["not_measured"] if value is None else f"{value / 1024:.1f} KiB"


def gallery(demos, language="en"):
    words = WORDS[language]
    # The demos are built once, in demos/ at the root; the gallery of another language is one folder deeper.
    base = "" if language == "en" else "../../demos/"
    cards = []
    for metadata, project, budget in demos:
        identifier = metadata["id"]
        description = metadata.get(f"description_{language}", metadata["description"])
        prompt = metadata["prompt"] or metadata["prompt_note"]
        note = f'<p>{html.escape(metadata["prompt_note"])}</p>' if metadata["prompt"] and metadata["prompt_note"] else ""
        cards.append(f'''<article class="demo-card" id="{identifier}">
<a href="{base}{identifier}/"><img class="demo-thumbnail" src="{base}{identifier}/thumbnail.png" alt="{html.escape(metadata['name'], quote=True)} {words["initial_page"]}"></a>
<h2>{html.escape(metadata["name"])}</h2>
<p>{html.escape(description)}</p>
<dl class="demo-facts">
<dt>{words["type"]}</dt><dd>{words["kinds"][metadata["kind"]]}</dd>
<dt>{words["resolution"]}</dt><dd>{project.display.width} × {project.display.height}</dd>
<dt>Flash</dt><dd>{size_text(budget["flash"], language)}</dd>
<dt>RAM</dt><dd>{size_text(budget["ram"], language)}</dd>
</dl>
<div class="demo-actions">
<a class="md-button md-button--primary" href="{base}{identifier}/">{words["play"]}</a>
<a class="md-button" href="{REPOSITORY}/tree/main/{metadata['folder']}">{words["source"]}</a>
</div>
<details><summary>{words["prompt"]}</summary><p class="demo-prompt">{html.escape(prompt)}</p>{note}</details>
</article>''')
    return f"# {words['gallery_title']}\n\n{words['gallery_intro']}\n\n" + '<div class="demo-grid">\n' + "\n".join(cards) + "\n</div>\n"


def demo_page(metadata, project):
    if metadata["kind"] == "program":
        return program_demo_page(metadata, project)
    title = html.escape(metadata["name"])
    description = html.escape(metadata["description"])
    width, height = project.display.width, project.display.height
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Copper and Code Studio</title>
<style>
  :root {{ color-scheme: dark; }}
  html, body {{ margin: 0; min-height: 100%; background: #101318; color: #d8dde6; font: 14px system-ui, sans-serif; }}
  main {{ min-height: 100vh; display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 16px; box-sizing: border-box; }}
  header {{ width: min(100%, {width}px); display: flex; align-items: baseline; justify-content: space-between; gap: 16px; }}
  h1 {{ margin: 0; font-size: 20px; }}
  a {{ color: #79bbff; }}
  canvas {{ display: block; width: min(100%, {width}px); height: auto; max-height: calc(100vh - 130px); aspect-ratio: {width} / {height}; background: #000; touch-action: none; image-rendering: pixelated; }}
  #status {{ min-height: 1.2em; white-space: pre-wrap; text-align: center; }}
  #status.failed {{ color: #ff8a80; }}
  .description {{ max-width: 70ch; margin: 0; text-align: center; color: #aeb8c5; }}
</style>
</head>
<body>
<main>
<header><a href="../">← All demos</a><h1>{title}</h1></header>
<canvas id="canvas" width="{width}" height="{height}" oncontextmenu="event.preventDefault()"></canvas>
<div id="status">Loading…</div>
<p class="description">{description}</p>
</main>
<script type="module" src="../runtime/lms_web.js"></script>
</body>
</html>
'''


def program_demo_page(metadata, program):
    """A program without pages: the keyboard of the page is its serial port."""
    title = html.escape(metadata["name"])
    description = html.escape(metadata["description"])
    width, height = program.display.width, program.display.height
    data = f'data-flash="flash/" data-width="{width}" data-height="{height}" data-board="{html.escape(program.board, quote=True)}" data-entry="{html.escape(metadata["entry"], quote=True)}"'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Copper and Code Studio</title>
<style>
  :root {{ color-scheme: dark; }}
  html, body {{ margin: 0; min-height: 100%; background: #101318; color: #d8dde6; font: 14px system-ui, sans-serif; }}
  main {{ min-height: 100vh; display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 16px; box-sizing: border-box; }}
  header {{ width: min(100%, {width}px); display: flex; align-items: baseline; justify-content: space-between; gap: 16px; }}
  h1 {{ margin: 0; font-size: 20px; }}
  a {{ color: #79bbff; }}
  canvas {{ display: block; width: min(100%, {width}px); height: auto; max-height: calc(100vh - 150px); aspect-ratio: {width} / {height}; background: #000; touch-action: none; image-rendering: pixelated; }}
  #status {{ min-height: 1.2em; white-space: pre-wrap; text-align: center; }}
  #status.failed {{ color: #ff8a80; }}
  #typing {{ position: fixed; left: -1000px; top: 0; width: 1px; height: 1px; opacity: 0; }}
  .description {{ max-width: 70ch; margin: 0; text-align: center; color: #aeb8c5; }}
</style>
</head>
<body>
<main {data}>
<header><a href="../">← All demos</a><h1>{title}</h1></header>
<canvas id="canvas" width="{width}" height="{height}" oncontextmenu="event.preventDefault()"></canvas>
<div id="status">Loading…</div>
<textarea id="typing" autocapitalize="off" autocomplete="off" spellcheck="false" aria-label="Keyboard"></textarea>
<p class="description">{description}</p>
</main>
<script type="module" src="../runtime/lms_program.js"></script>
</body>
</html>
'''


def showreel_files(root):
    """The video files of the Videos page, (source, name in the site), or the list of what is missing."""
    files, missing = [], []
    for identifier, *_texts in VIDEOS:
        for name in (f"{identifier}.mp4", f"{identifier}.webm", f"{identifier}-poster.png"):
            files.append((root / SHOWREEL / identifier / name, name))
    files.append((root / SHOWREEL / README_GIF[0] / README_GIF[1], README_GIF[1]))
    missing = [str(source.relative_to(root)) for source, _name in files if not source.is_file()]
    return files, missing


def videos_page(demo_ids, language="en"):
    words = WORDS[language]
    root = to_root(language)
    parts = [f"# {words['videos_title']}\n", words["videos_intro"] + "\n"]
    for identifier, title, text, text_it in VIDEOS:
        text = text_it if language == "it" else text
        demo = f" [{words['try_it']}]({root}demos/{identifier}/)." if identifier in demo_ids else ""
        parts.append(f"## {title}\n\n"
                     f'<video controls preload="none" playsinline width="100%" poster="{root}{MEDIA}/{identifier}-poster.png">\n'
                     f'<source src="{root}{MEDIA}/{identifier}.webm" type="video/webm">\n'
                     f'<source src="{root}{MEDIA}/{identifier}.mp4" type="video/mp4">\n'
                     f"</video>\n\n{text}{demo}\n")
    return "\n".join(parts)


def suffix(language):
    """The ending of a page of the language in docs/, as mkdocs-static-i18n reads it: demos.md, demos.it.md."""
    return ".md" if language == "en" else f".{language}.md"


def redirect_page(target):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Moved</title>
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{target}">
</head>
<body><p>This page moved: <a href="{target}">{target}</a></p></body>
</html>
'''


UNTRANSLATED = {
    "it": '!!! note "In inglese"\n    Questa pagina non è ancora tradotta in italiano: segue il testo inglese.\n',
}


def nav_pages(nav):
    """The Markdown pages named in the nav of mkdocs.yml."""
    for entry in nav:
        for value in (entry.values() if isinstance(entry, dict) else [entry]):
            if isinstance(value, list):
                yield from nav_pages(value)
            elif isinstance(value, str) and value.endswith(".md"):
                yield value


def mark_untranslated(docs, pages, language):
    """Give each page of the nav without a translation one made of the English text under a note,
    so that the site in that language says the page is in English."""
    for name in pages:
        english, translated = docs / name, docs / (name[:-3] + suffix(language))
        if translated.exists() or not english.exists():
            continue
        text = english.read_text(encoding="utf-8")
        title, _, rest = text.partition("\n") if text.startswith("# ") else ("", "", text)
        translated.write_text(f"{title}\n\n{UNTRANSLATED[language]}\n{rest}", encoding="utf-8", newline="\n")


def build_documentation(root, output, galleries, videos=None):
    """Build the pages with mkdocs. galleries maps each language to its gallery page; videos is
    (pages by language, video files), or None when the videos were not made, and a short page says so."""
    import yaml

    with tempfile.TemporaryDirectory(prefix="site-docs-", dir=root / "build") as temporary:
        temporary = Path(temporary)
        docs = temporary / "docs"
        shutil.copytree(root / "docs", docs)
        shutil.copy2(root / "CHANGELOG.md", temporary / "CHANGELOG.md")
        for language, markdown in galleries.items():
            (docs / f"demos{suffix(language)}").write_text(markdown, encoding="utf-8", newline="\n")
        config = yaml.safe_load((root / "mkdocs.yml").read_text(encoding="utf-8"))
        if videos:
            pages, files = videos
            (docs / MEDIA).mkdir(parents=True)
            for source, name in files:
                shutil.copy2(source, docs / MEDIA / name)
        else:
            pages = {"en": "# Videos\n\nThe videos are not in this build of the site: make them with tools/showreel first.\n"}
        for language, markdown in pages.items():
            (docs / f"videos{suffix(language)}").write_text(markdown, encoding="utf-8", newline="\n")
        for language in LANGUAGES:
            mark_untranslated(docs, nav_pages(config["nav"]), language)
        config["docs_dir"] = str(docs)
        config["site_dir"] = str(output)
        config_path = temporary / "mkdocs.yml"
        config_path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8", newline="\n")
        environment = os.environ.copy()
        environment["NO_MKDOCS_2_WARNING"] = "1"
        subprocess.run([sys.executable, "-m", "mkdocs", "build", "--strict", "--config-file", str(config_path)], cwd=root, env=environment, check=True)
    for language in LANGUAGES:
        translate_anchors(output, language)
    # The language switcher of the home pages links by absolute path; the site can live under any path.
    site_path = urlsplit(config["site_url"]).path
    for page in output.rglob("index.html"):
        text = page.read_text(encoding="utf-8")
        if f'href="{site_path}' in text:
            up = "../" * (len(page.relative_to(output).parts) - 1) or "./"
            page.write_text(text.replace(f'href="{site_path}', f'href="{up}'), encoding="utf-8", newline="\n")
    for not_found in [output / "404.html", *(output / language / "404.html" for language in LANGUAGES)]:
        if not_found.is_file():
            not_found.write_text(not_found.read_text(encoding="utf-8").replace("/copper-and-code-studio/", "./"), encoding="utf-8", newline="\n")
    for old, new in MOVED.items():
        page = output / old / "index.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(redirect_page("../" * old.count("/") + new), encoding="utf-8", newline="\n")


class Links(HTMLParser):
    """What a page links to, the places in it a link can name, and its headings in order."""

    def __init__(self, text=""):
        super().__init__()
        self.references, self.anchors, self.headings = [], set(), []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src", "poster") and value:
                self.references.append(value)
            elif name == "id" or (name == "name" and tag == "a"):
                self.anchors.add(value)
                if name == "id" and re.fullmatch("h[1-6]", tag):
                    self.headings.append(value)


def translate_anchors(output, language):
    """In the pages of the language, a link to a section by its English name goes to the same section of
    the translated page: the two have the same headings in the same order (tests/test_site.py)."""
    parsed = {}

    def links(page):
        if page not in parsed:
            parsed[page] = Links(page.read_text(encoding="utf-8"))
        return parsed[page]

    folder = (output / language).resolve()
    for page in sorted(folder.rglob("index.html")):
        text = page.read_text(encoding="utf-8")

        def translated(match):
            path, anchor = match[1], unquote(match[2])
            target = (page.parent / unquote(path) / "index.html").resolve() if path else page
            if urlsplit(path).scheme or not target.is_relative_to(folder) or not target.is_file() or anchor in links(target).anchors:
                return match[0]
            english = output.resolve() / target.relative_to(folder)
            if not english.is_file():
                return match[0]
            names, own = links(english).headings, links(target).headings
            if anchor not in names or len(names) != len(own):
                return match[0]  # check_internal_links names it
            return f'href="{path}#{own[names.index(anchor)]}"'

        changed = re.sub(r'href="([^"#]*)#([^"]+)"', translated, text)
        if changed != text:
            page.write_text(changed, encoding="utf-8", newline="\n")


def check_internal_links(output):
    problems = []
    pages = {page.resolve(): Links(page.read_text(encoding="utf-8")) for page in output.rglob("*.html")}
    for page in output.rglob("*.html"):
        for reference in pages[page.resolve()].references:
            target = urlsplit(reference)
            if target.scheme or target.netloc:
                continue
            if not target.path:
                if target.fragment and unquote(target.fragment) not in pages[page.resolve()].anchors:
                    problems.append(f"{page.relative_to(output)}: missing section {reference}")
                continue
            if target.path.startswith("/"):
                problems.append(f"{page.relative_to(output)}: absolute path {reference}")
                continue
            resolved = (page.parent / unquote(target.path)).resolve()
            try:
                resolved.relative_to(output.resolve())
            except ValueError:
                problems.append(f"{page.relative_to(output)}: path leaves the site: {reference}")
                continue
            if resolved.is_dir():
                resolved = resolved / "index.html"
            if not resolved.is_file():
                problems.append(f"{page.relative_to(output)}: missing target {reference}")
            elif target.fragment and resolved in pages and unquote(target.fragment) not in pages[resolved].anchors:
                problems.append(f"{page.relative_to(output)}: missing section {reference}")
    if problems:
        raise RuntimeError("Broken internal links:\n" + "\n".join(problems))


def check_demos(output):
    """What is given to who opens a demo: no compiled file holds a folder of the computer that built it, and every licence text is there."""
    folders = (b"/opt/", b"/home/", os.fsencode(ROOT))
    compiled = sorted(output.glob("demos/**/*.mpy"))
    problems = [] if compiled else ["demos: no .mpy file to look at"]
    for path in compiled:
        data = path.read_bytes()
        problems += [f"{path.relative_to(output).as_posix()}: holds {os.fsdecode(folder)}" for folder in folders if folder in data]
    for text in sorted(THIRD_PARTY_LICENSES.iterdir()):
        copy = output / "demos/licenses" / text.name
        if not copy.is_file() or copy.read_bytes() != text.read_bytes():
            problems.append(f"demos/licenses/{text.name}: missing, or not the text of this version")
    if problems:
        raise RuntimeError("The demos cannot be published:\n" + "\n".join(problems))


def main():
    root = ROOT
    runtime = web_runtime()
    missing = [name for name in RUNTIME_FILES if not (runtime / name).exists()]
    if missing:
        raise SystemExit("Browser runtime not found: run runtime/build_web.sh before building the site")
    demos = load_demos(root)
    if not demos:
        raise SystemExit("No examples/<size>/*/demo.json files found")
    output = root / "build/site"
    staging = root / "build/site-demos"
    web_staging = root / "build/site-web"
    for directory in (output, staging, web_staging):
        shutil.rmtree(directory, ignore_errors=True)
    staging.mkdir(parents=True)
    web_staging.mkdir(parents=True)
    built = []
    warnings = []
    try:
        for metadata, project in demos:
            identifier = metadata["id"]
            print(f"Building {identifier}…", flush=True)
            if metadata["kind"] == "program":
                target = staging / "demos" / identifier
                names = copy_program_files(project.entry, target / "flash")
                (target / "index.html").write_text(demo_page(metadata, project), encoding="utf-8", newline="\n")
                program_thumbnail(project, target / "thumbnail.png")
                size = sum((target / "flash" / name).stat().st_size for name in names)
                built.append((metadata, project, {"flash": size, "ram": None}))
                continue
            exported = build_web(project, web_staging)
            target = staging / "demos" / identifier
            target.mkdir(parents=True)
            shutil.copytree(exported / "game", target / "game")
            (target / "index.html").write_text(demo_page(metadata, project), encoding="utf-8", newline="\n")
            page_index = 0 if metadata["page"] is None else [page.name for page in project.pages].index(metadata["page"])
            log = write_thumbnail(project, page_index, target / "thumbnail.png")
            if log.strip():
                warnings.append(f"{identifier}: {log.strip()}")
            budget = measure_budget(project)
            if budget is None:
                raise RuntimeError(f"Could not measure {identifier}")
            built.append((metadata, project, budget))
    finally:
        shutil.rmtree(web_staging, ignore_errors=True)
    runtime_target = staging / "demos/runtime"
    runtime_target.mkdir(parents=True)
    shutil.copy2(web_template() / "lms_web.js", runtime_target)
    copy_program_runtime(runtime_target)  # lms_program.js and system/ for the programs without pages
    for name in RUNTIME_FILES:
        shutil.copy2(runtime / name, runtime_target)
    shutil.copytree(THIRD_PARTY_LICENSES, staging / "demos/licenses")
    files, missing = showreel_files(root)
    if missing:
        warnings.append("Videos page left out, missing: " + ", ".join(missing) + "; make them with python -m tools.showreel (see tools/showreel/README.md)")
    languages = ("en", *LANGUAGES)
    demo_ids = {metadata["id"] for metadata, _project, _budget in built}
    videos = None if missing else ({language: videos_page(demo_ids, language) for language in languages}, files)
    build_documentation(root, output, {language: gallery(built, language) for language in languages}, videos)
    shutil.copytree(staging / "demos", output / "demos", dirs_exist_ok=True)
    (output / ".nojekyll").write_bytes(b"")
    check_internal_links(output)
    check_demos(output)
    total = sum(path.stat().st_size for path in output.rglob("*") if path.is_file())
    print(f"Built {len(built)} demos: {', '.join(metadata['id'] for metadata, _project, _budget in built)}")
    print(f"Site: {output} ({total} bytes, {total / 1024 / 1024:.2f} MiB)")
    print("Warnings: " + ("; ".join(warnings) if warnings else "none"))


if __name__ == "__main__":
    main()
