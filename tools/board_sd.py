#!/usr/bin/env python3
"""Fill a new SD card of a board, or bring one up to date.

The card holds the home of the board (the shell and the touch menu of apps, from the repository
copper-and-code-mcu-boards), the programs of its menu and the apps made with Copper and Code
Studio: the examples of this repository made for the board's screen (examples/480x480 for a
480x480 board), generated for the board as an upload does, each in a folder of its own in /sd/apps. What goes on the card, and the menu, are in a plan of kits/, next
to this file, one for each board (--plan, esp32-4848s040 when it is not given): add an entry
there and run the script again. Its "start" names the app of the menu that starts at power-on
instead of the shell, until one is chosen in the Settings app.

    tools/board_sd.py --boards ~/copper-and-code-mcu-boards /media/you/CARD     # the card in this computer
    tools/board_sd.py --boards ~/copper-and-code-mcu-boards --port /dev/ttyUSB0 # the card in the board
    tools/board_sd.py --boards ~/copper-and-code-mcu-boards --ftp 192.168.1.60  # the card in the board, by WiFi
    tools/board_sd.py --plan stm32h7-core --boards ~/copper-and-code-mcu-boards /media/you/CARD

Only the files that are missing or different are written. In the folder of a Studio app the files
it no longer has are removed; nothing else on the card is removed or touched: photos, settings,
programs and apps that are not in the list stay. The menu, /sd/home.json, is written from the
list, and the one it replaces is kept as home.json.previous.

A program that the kits shipped under another name (kits/retired.json) is removed when it is the
same file as one of the released ones; one that was changed stays, and the script says so. When
it was the app of power-on chosen in the Settings app, the choice moves to the new name.

On the ESP32-4848S040, in the flash, the home needs its main.py (examples/home of the board
repository) and, for the Wi-Fi and the brightness, the boot.py and cac_settings.py of
examples/480x480/settings. An STM32 board runs boot.py and main.py from the card when it has one: there
the plan puts them on the card.

With --ftp the card stays in the board and the files go over the network, to the board's FTP
Server app (examples/<size>/ftp-server), open on its screen with the folder the clients see set to
Flash and SD card, or SD card: the address and the password are on that screen. This is the way
for the STM32H7_CORE V1.3, whose serial port mpremote cannot use. The FTP Server's own files are
written as well, and are new at its next start.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from copper_and_code_studio.core.boards import builtin_profiles, compatible, portable_profile  # noqa: E402
from copper_and_code_studio.core.model import Project  # noqa: E402
from copper_and_code_studio.gen.board_gen import _bytecode_file, generate_board, precompile_board  # noqa: E402

KITS = Path(__file__).with_name("kits")    # a plan for each board, and the texts of its kit
PLAN = KITS / "esp32-4848s040.json"
BOARDS_REPOSITORY = "https://github.com/Copper-And-Code/copper-and-code-mcu-boards"
CARD = "/sd"            # where the home and its apps are, unless the plan says otherwise: "" is the flash
APPS = "apps"           # programs and app folders, on the card
MENU = "home.json"
RETIRED = KITS / "retired.json"   # programs the kits shipped under another name
SETTINGS = "cac_settings.json"    # the shared settings of the apps, in the flash: the app of power-on
HASH_BATCH = 40         # files the board is asked about in one command


class Problem(Exception):
    """Something the person who runs the script has to put right: said in one line, without a traceback."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def plan_path(name):
    """A plan file: a path, or the name of a plan of kits/ (esp32-4848s040, rp2350-touch-lcd-4, stm32h7-core)."""
    path = Path(name)
    if path.is_file():
        return path
    path = KITS / f"{name}.json"
    if not path.is_file():
        known = ", ".join(sorted(item.stem for item in KITS.glob("*.json") if item != RETIRED))
        raise Problem(f"{name}: no such plan; the plans are {known}")
    return path


def load_plan(name=PLAN):
    path = plan_path(name)
    plan = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(plan.get("menu"), list) or not plan["menu"]:
        raise Problem(f"{path}: the menu is missing")
    if not plan.get("board"):
        raise Problem(f"{path}: the board is missing")
    return plan


def card_of(plan):
    return plan.get("card", CARD)


def profile_of(plan):
    wanted = plan["board"]
    profile = next((item for item in builtin_profiles() if item["id"] == wanted), None)
    if profile is None:
        raise Problem(f"unknown board {wanted!r} in the plan")
    return portable_profile(profile)


def local_bytecode_version(folder):
    """The bytecode version of this IDE's compiler, as sys.implementation._mpy has it in its low byte."""
    source = Path(folder) / "probe.py"
    source.write_text("x = 1\n", encoding="utf-8")
    data = _bytecode_file(source, Path(folder) / "probe.mpy")
    return data[1] if data and data[:1] == b"M" else None


def entries(menu):
    """Every app and program of the menu, folders opened."""
    for entry in menu:
        if "apps" in entry:
            yield from entries(entry["apps"])
        else:
            yield entry


def card_path(entry, card=CARD):
    """Where the menu finds an entry, on the board."""
    if "example" in entry:
        return f"{card}/{APPS}/{entry['example']}/app_main.py"
    if "program" in entry:
        return f"{card}/{APPS}/{Path(entry['program']).name}"
    return entry["path"]  # something already on the board: only listed


def start_entry(plan):
    """The entry of the menu that starts at power-on, or None: only one of the first level, not of a folder."""
    name = plan.get("start")
    if not name:
        return None
    entry = next((item for item in plan["menu"] if item.get("name") == name and "apps" not in item), None)
    if entry is None:
        raise Problem(f"start {name!r}: not an app of the first level of the menu")
    return entry


def menu_text(menu, start=None, card=CARD):
    """home.json as the home reads it, one entry on each line so that it is easy to read and to compare.

    start: the entry that starts at power-on, written as its path."""
    def line(entry, indent):
        if "apps" in entry:
            inner = ",\n".join(line(item, indent + "  ") for item in entry["apps"])
            italian = f', "name_it": {json.dumps(entry["name_it"])}' if entry.get("name_it") else ""
            return f'{indent}{{"name": {json.dumps(entry["name"])}{italian}, "apps": [\n{inner}\n{indent}]}}'
        item = {"name": entry["name"], "path": card_path(entry, card)}
        if entry.get("name_it"):
            item["name_it"] = entry["name_it"]
        return indent + json.dumps(item)

    head = f'{{"start": {json.dumps(card_path(start, card))},\n "apps": [\n' if start else '{"apps": [\n'
    return head + ",\n".join(line(entry, "  ") for entry in menu) + "\n]}\n"


def check_plan(plan):
    names = {}
    for entry in entries(plan["menu"]):
        if not entry.get("name") or sum(key in entry for key in ("example", "program", "path")) != 1:
            raise Problem(f"menu entry {entry!r}: a name and one of example, program or path are needed")
        if "path" in entry:
            continue
        stem = entry["example"] if "example" in entry else Path(entry["program"]).stem
        if stem in names and names[stem] != entry:
            # import finds a folder before a module of the same name, and a program is run by its file
            raise Problem(f"{stem}: two entries of the menu would have the same name in /sd/{APPS}")
        names[stem] = entry
    start_entry(plan)


def example_folder(profile):
    """The folder of the examples made for the screen of a board, as 480x480."""
    return f"{profile['logicalWidth']}x{profile['logicalHeight']}"


def build_app(example, profile, folder, bytecode):
    """A Studio example as an upload puts it on the board, in folder. Returns its file names and warnings.
    The examples are in a folder for each screen size: the one of the board is chosen."""
    folder_name = f"examples/{example_folder(profile)}/{example}"
    source = ROOT / folder_name / "project.json"
    if not source.is_file():
        raise Problem(f"{folder_name}: there is no such example in this repository")
    project = Project.load(source)
    project.board = profile
    if not compatible(project, profile):
        raise Problem(f"{folder_name}: made for another screen size, not {example_folder(profile)}")
    generated = generate_board(project, profile, folder, asset_files=True)
    if bytecode is not None:
        generated = precompile_board(generated, folder, bytecode)
    return generated["files"], generated["warnings"]


def build_card(plan, boards, staging, bytecode=None, say=print):
    """The files of the card in staging. Returns ({path on the card: local file}, [app folders on the card])."""
    check_plan(plan)
    boards, staging, profile = Path(boards), Path(staging), profile_of(plan)
    files, folders = {}, []

    def from_boards(relative, target):
        source = boards / relative
        if not source.is_file():
            raise Problem(f"{source}: not found. --boards must be a copy of {BOARDS_REPOSITORY}")
        (staging / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, staging / target)
        files[target] = staging / target

    for target, relative in plan.get("boardFiles", {}).items():
        from_boards(relative, target)
    for target, relative in plan.get("studioFiles", {}).items():   # files of this repository
        (staging / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, staging / target)
        files[target] = staging / target
    for entry in entries(plan["menu"]):
        if "program" in entry:
            from_boards(entry["program"], f"{APPS}/{Path(entry['program']).name}")
        elif "example" in entry:
            folder = f"{APPS}/{entry['example']}"
            if folder in folders:
                continue
            names, warnings = build_app(entry["example"], profile, staging / folder, bytecode)
            for warning in warnings:
                say(f"  {entry['example']}: {warning}")
            files.update({f"{folder}/{name}": staging / folder / name for name in names})
            folders.append(folder)
    (staging / MENU).write_text(menu_text(plan["menu"], start_entry(plan), card_of(plan)), encoding="utf-8", newline="\n")
    files[MENU] = staging / MENU
    return files, folders


# ---- where the card is ----

class Folder:
    """The card in this computer: a folder."""

    def __init__(self, root, card=CARD):
        self.root, self.card = Path(root), card
        if not self.root.is_dir():
            raise Problem(f"{self.root}: not a folder. Give the folder where the card is mounted, or --port for a card in the board")

    def describe(self):
        return str(self.root)

    def digests(self, sizes):
        """The SHA-256 of each file of sizes that the card has with that size; the others are missing or different."""
        found = {}
        for path, size in sizes.items():
            target = self.root / path
            if target.is_file() and target.stat().st_size == size:
                found[path] = digest(target.read_bytes())
        return found

    def read(self, path):
        target = self.root / path
        return target.read_bytes() if target.is_file() else None

    def names(self, folder):
        target = self.root / folder
        return sorted(item.name for item in target.iterdir() if item.is_file()) if target.is_dir() else []

    def write(self, items, say):
        for path, source in items:
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            part = target.with_name(target.name + ".part")  # a card pulled half way keeps the old file, not half a new one
            shutil.copyfile(source, part)
            os.replace(part, target)

    def write_bytes(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def remove(self, path):
        (self.root / path).unlink(missing_ok=True)

    def read_settings(self):
        """The shared settings of the apps, b"" when there are none, None when this target does not reach
        them: a card in this computer is not the flash, where they are."""
        if self.card:
            return None
        return self.read(SETTINGS) or b""

    def write_settings(self, data):
        self.write_bytes(SETTINGS, data)

    def close(self, changed):
        if changed and hasattr(os, "sync"):
            os.sync()  # the card can be taken out when the script has ended


class Board:
    """The card in the board, through the serial port and the IDE's own device code."""

    def __init__(self, port, profile, mounted=None, wait=8, session=None, card=CARD):
        from copper_and_code_studio.device.common import DeviceError
        from copper_and_code_studio.device.service import DeviceSession, mpremote_command

        self.port, self.profile, self.wait, self.card = port, profile, wait, card
        self.error, self.command = DeviceError, mpremote_command
        self.session = session or DeviceSession()
        self._connect()
        if not card:
            mounted = True  # the flash: always there
        if mounted is None:
            mounted = self._mounted()
            if not mounted:  # after a soft reset main.py has not run, and on the ESP32 it is main.py that mounts the card
                self._restart()
                self._connect()
                mounted = self._mounted()
        if not mounted:
            raise Problem(f"the board does not have its card at {card}: is it in, and is the home's main.py on the board?")

    def _connect(self):
        try:
            self.info = self.session.connect(self.port, self.profile)
        except self.error as error:
            raise Problem(f"{self.port}: {error}") from error

    def _mounted(self):
        script = f"import os\na=os.statvfs('/')\ntry:\n b=os.statvfs({self.card!r})\n print('LMS_CARD=%d' % (a[2]!=b[2] or a[0]!=b[0]))\nexcept OSError:\n print('LMS_CARD=0')"
        return "LMS_CARD=1" in self.session.evaluate(script)

    def _restart(self):
        """A reset as at power-on: main.py runs and mounts the card. Then the board needs a moment."""
        self.session.disconnect()
        subprocess.run(self.command() + ["connect", self.port, "reset"], capture_output=True, timeout=30)
        time.sleep(self.wait)

    def describe(self):
        return f"{self.card or 'the flash'} of the board on {self.port}"

    def bytecode(self):
        return self.info.get("mpy") if isinstance(self.info.get("mpy"), int) else None

    def digests(self, sizes):
        found, paths = {}, list(sizes)
        for start in range(0, len(paths), HASH_BATCH):
            batch = {path: sizes[path] for path in paths[start:start + HASH_BATCH]}
            script = f"""import os,json,hashlib,binascii
_r={{}}
_b=bytearray(4096)
_m=memoryview(_b)
for _p,_z in json.loads({json.dumps(batch)!r}).items():
 try:
  if os.stat({self.card + '/'!r}+_p)[6]!=_z:continue
  _d=hashlib.sha256()
  with open({self.card + '/'!r}+_p,'rb') as _f:
   while True:
    _k=_f.readinto(_b)
    if not _k:break
    _d.update(_m[:_k])
  _r[_p]=binascii.hexlify(_d.digest()).decode()
 except OSError:
  pass
print('LMS_CARD_FILES='+json.dumps(_r))"""
            output = self.session.evaluate(script)
            line = next((item for item in output.splitlines() if item.startswith("LMS_CARD_FILES=")), None)
            if line is None:
                raise Problem(f"the board did not answer about its files: {output.strip()[-200:]}")
            found.update(json.loads(line.split("=", 1)[1]))
        return found

    def read(self, path):
        with tempfile.TemporaryDirectory(prefix="copper-and-code-studio-card-") as temporary:
            try:
                return self.session.read_file(f"{self.card}/{path}", Path(temporary) / "file").read_bytes()
            except self.error:
                return None

    def names(self, folder):
        try:
            return sorted(entry["name"] for entry in self.session.list_dir(f"{self.card}/{folder}") if not entry["dir"])
        except self.error:
            return []

    def write(self, items, say):
        total = sum(source.stat().st_size for _path, source in items)
        seen = []

        def progress(sent, _total, name, _size):
            if name and name not in seen:
                seen.append(name)
                say(f"  {name}  ({sent * 100 // max(total, 1)}%)" if len(items) > 1 else f"  {name}")

        try:
            self.session.upload_files([(source, path) for path, source in items], self.card, progress=progress)
        except self.error as error:
            raise Problem(f"copy to the board stopped: {error}") from error

    def write_bytes(self, path, data):
        self.session.write_file(f"{self.card}/{path}", data)

    def remove(self, path):
        self.session.remove_path(f"{self.card}/{path}")

    def _settings(self):
        return f"/flash/{SETTINGS}" if self.card else f"/{SETTINGS}"  # in the flash: /flash on an STM32

    def read_settings(self):
        with tempfile.TemporaryDirectory(prefix="copper-and-code-studio-card-") as temporary:
            try:
                return self.session.read_file(self._settings(), Path(temporary) / "file").read_bytes()
            except self.error:
                return b""

    def write_settings(self, data):
        self.session.write_file(self._settings(), data)

    def close(self, changed):
        if self.card:
            try:
                self.session.evaluate(f"import os\nos.umount({self.card!r})")  # what was written is on the card before the reset
            except self.error:
                pass
        self._restart()  # the shell and the menu again, with the new list


class Ftp:
    """The card in the board, through the board's FTP Server app (examples/<size>/ftp-server) over the
    network: the card stays in the board. One connection at a time, as the Copper and Code Link
    companion of the STM32H7_CORE V1.3 has room for one client. The server has no command for a
    checksum: a file of the same size as the kit's is read back and compared."""

    def __init__(self, address, password, user="mpy", card=CARD, timeout=30, connect=None):
        import ftplib

        self.error = ftplib.all_errors
        host, _, port = address.removeprefix("ftp://").rstrip("/").partition(":")
        self.address = f"{host}:{port or 21}"
        try:
            self.ftp = (connect or ftplib.FTP)()
            self.ftp.connect(host, int(port or 21), timeout=timeout)
            self.ftp.login(user, password)
        except self.error as error:
            raise Problem(f"ftp://{self.address}: {error}. Is the FTP Server app open on the board, with this password?") from error
        self.listed, self.sizes = {}, {}   # what was listed: {folder: {name: kind}}, {path: size}
        top = self._list("/")
        # what the clients see, chosen on the board: the flash and the card (the card is a folder of
        # it), or the card alone; not only the apps
        name = card.strip("/")
        if not card:  # the flash, where the home's main.py is: not a card that the clients see alone
            if top.get("main.py") != "file":
                raise Problem(f"ftp://{self.address} does not show the flash: on the board, set The clients see to Flash and SD card")
            self.root = ""
        elif top.get(name) == "dir":
            self.root = "/" + name
        elif "home.json" in top or top.get("apps") == "dir" and top.get("lib") == "dir":
            self.root = ""
        else:
            raise Problem(f"ftp://{self.address} shows neither the card nor {card}: on the board, set The clients see to Flash and SD card, or SD card")
        self.card = card

    def _list(self, folder):
        """{name: "file" or "dir"} of a folder, with the sizes of its files in self.sizes."""
        if folder in self.listed:
            return self.listed[folder]
        found = {}
        try:
            for name, facts in self.ftp.mlsd(folder, facts=["type", "size"]):
                kind = facts.get("type", "")
                if kind in ("file", "dir"):
                    found[name] = kind
                    if kind == "file":
                        self.sizes[f"{folder.rstrip('/')}/{name}"] = int(facts.get("size", -1))
        except self.error:
            pass  # no such folder
        self.listed[folder] = found
        return found

    def _path(self, path):
        return f"{self.root}/{path}"

    def describe(self):
        return f"{self.card or 'the flash'} of the board at ftp://{self.address}"

    def digests(self, sizes):
        found = {}
        for path, size in sizes.items():
            full = self._path(path)
            self._list(full.rsplit("/", 1)[0] or "/")
            if self.sizes.get(full) == size:
                data = self._get(full)
                if data is not None:
                    found[path] = digest(data)
        return found

    def _get(self, full):
        chunks = []
        try:
            self.ftp.retrbinary(f"RETR {full}", chunks.append)
        except self.error:
            return None
        return b"".join(chunks)

    def read(self, path):
        return self._get(self._path(path))

    def names(self, folder):
        return sorted(name for name, kind in self._list(self._path(folder)).items() if kind == "file")

    def _folders(self, full):
        """Make the folders of a path that are missing, from the top."""
        parts = full.strip("/").split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            folder = "/" + "/".join(parts[:depth])
            parent = folder.rsplit("/", 1)[0] or "/"
            if self._list(parent).get(parts[depth - 1]) != "dir":
                try:
                    self.ftp.mkd(folder)
                except self.error:
                    pass  # made by somebody else in the meantime
                self.listed[parent][parts[depth - 1]] = "dir"
                self.listed[folder] = {}

    def _put(self, full, data):
        """A file written whole: first as .part, so a broken connection leaves the old file, not half a new one."""
        import io

        self._folders(full)
        part = full + ".part"
        try:
            self.ftp.storbinary(f"STOR {part}", io.BytesIO(data))
            try:
                self.ftp.delete(full)  # a FAT card does not rename over a file
            except self.error:
                pass
            self.ftp.rename(part, full)
        except self.error as error:
            raise Problem(f"copy to ftp://{self.address} stopped at {full}: {error}") from error

    def write(self, items, say):
        total = sum(source.stat().st_size for _path, source in items)
        sent = 0
        for path, source in items:
            data = source.read_bytes()
            self._put(self._path(path), data)
            sent += len(data)
            if len(items) > 1:
                say(f"  {path}  ({sent * 100 // max(total, 1)}%)")

    def write_bytes(self, path, data):
        self._put(self._path(path), data)

    def remove(self, path):
        try:
            self.ftp.delete(self._path(path))
        except self.error:
            pass

    def _settings(self):
        """Where the clients see the shared settings, or None: the card alone does not show the flash."""
        if not self.card:
            return f"/{SETTINGS}"
        if self._list("/").get("flash") == "dir":
            return f"/flash/{SETTINGS}"
        return None

    def read_settings(self):
        path = self._settings()
        if path is None:
            return None
        return self._get(path) or b""

    def write_settings(self, data):
        self._put(self._settings(), data)

    def close(self, changed):
        try:
            self.ftp.quit()
        except self.error:
            self.ftp.close()


def update_card(files, folders, target, dry_run=False, say=print):
    """Write on the card the files that are missing or different. Returns (written, removed, kept)."""
    sizes = {path: source.stat().st_size for path, source in files.items()}
    there = target.digests(sizes)
    changed = [(path, source) for path, source in sorted(files.items()) if there.get(path) != digest(source.read_bytes())]
    stale = [f"{folder}/{name}" for folder in folders for name in target.names(folder) if f"{folder}/{name}" not in files]
    kept = len(files) - len(changed)
    for path, _source in changed:
        say(f"  write   {path}")
    for path in stale:
        say(f"  remove  {path}")
    if dry_run or not (changed or stale):
        return len(changed), len(stale), kept
    if any(path == MENU for path, _source in changed):
        previous = target.read(MENU)
        if previous is not None:
            target.write_bytes(MENU + ".previous", previous)
    target.write([(path, source) for path, source in changed if path != MENU], say)
    target.write([(path, source) for path, source in changed if path == MENU], say)  # last: it names what is there by now
    for path in stale:
        target.remove(path)
    return len(changed), len(stale), kept


def load_retired(path=RETIRED):
    """{old path on the card: {"now": new path, "sha256": [the released versions]}}."""
    return json.loads(Path(path).read_text(encoding="utf-8"))["programs"]


def retire(plan, files, target, retired, dry_run=False, say=print):
    """Remove the programs that the plan now has under another name, when they are as a kit shipped
    them; a program changed on the board stays. Returns the number removed (or to remove)."""
    card = card_of(plan)
    moves = {old: item for old, item in sorted(retired.items()) if item["now"] in files}
    gone = []
    for old, item in moves.items():
        there = target.read(old)
        if there is None:
            continue
        if digest(there) in item["sha256"]:
            say(f"  remove  {old} (now {item['now']})")
            gone.append(old)
        else:
            say(f"  keep    {old}: changed since a kit shipped it; the program of the menu is now {item['now']}")
    if not gone:
        return 0
    raw = target.read_settings()
    if raw is None:
        say(f"  the app of power-on is in {SETTINGS} in the flash, which is not reached from here: "
            "if it was one of the programs removed, choose it again in the Settings app")
    else:
        try:
            settings = json.loads(raw) if raw else {}
        except ValueError:
            settings = None
            say(f"  {SETTINGS}: not JSON, left as it is")
        home = settings.get("home") if isinstance(settings, dict) else None
        start = home.get("start") if isinstance(home, dict) else None
        moved = next((f"{card}/{moves[old]['now']}" for old in gone if start == f"{card}/{old}"), None)
        if moved:
            say(f"  app of power-on: {start} -> {moved}")
            if not dry_run:
                home["start"] = moved
                target.write_settings(json.dumps(settings).encode("utf-8"))  # before the old file goes
    if not dry_run:
        for old in gone:
            target.remove(old)
    return len(gone)


def main(arguments=None, say=print):
    parser = argparse.ArgumentParser(description="Fill a new SD card of a board, or bring one up to date.", epilog=f"The plans of what goes on the card are in {KITS}.")
    parser.add_argument("card", nargs="?", help="the folder where the card is mounted on this computer")
    parser.add_argument("--port", help="the serial port of the board, with the card in it, instead of a folder")
    parser.add_argument("--ftp", metavar="ADDRESS", help="the address of the board's FTP Server app (ftp://192.168.1.60 on its screen), with the card in the board, instead of a folder")
    parser.add_argument("--password", default=os.environ.get("CAC_FTP_PASSWORD"), help="the password on the screen of the FTP Server app (or the variable CAC_FTP_PASSWORD; asked when missing)")
    parser.add_argument("--boards", default=os.environ.get("CAC_MCU_BOARDS"), help=f"a copy of {BOARDS_REPOSITORY} (or the variable CAC_MCU_BOARDS)")
    parser.add_argument("--plan", default=str(PLAN), help="the plan of the board: a name of kits/ (esp32-4848s040, rp2350-touch-lcd-4, stm32h7-core) or a file")
    parser.add_argument("--source", action="store_true", help="Python sources instead of bytecode: slower to start, for a firmware of another MicroPython version")
    parser.add_argument("--dry-run", action="store_true", help="say what would be written and removed, and do nothing")
    options = parser.parse_args(arguments)
    try:
        if sum(1 for given in (options.card, options.port, options.ftp) if given) != 1:
            raise Problem("give the folder of the card, or --port or --ftp for a card in the board: one of the three")
        if not options.boards:
            raise Problem(f"--boards is needed: a copy of {BOARDS_REPOSITORY}")
        plan = load_plan(options.plan)
        if options.ftp:
            password = options.password
            if password is None:
                import getpass

                password = getpass.getpass("Password of the FTP Server app: ")
            target = Ftp(options.ftp, password, card=card_of(plan))
        elif options.port:
            target = Board(options.port, profile_of(plan), card=card_of(plan))
        else:
            target = Folder(options.card, card=card_of(plan))
        written = removed = kept = 0
        try:
            with tempfile.TemporaryDirectory(prefix="copper-and-code-studio-card-") as staging:
                bytecode = None
                if not options.source:
                    bytecode = target.bytecode() if options.port else local_bytecode_version(staging)
                    if bytecode is None:
                        say("No bytecode for this firmware: the apps go as sources.")
                say(f"Building the card for {plan['board']}...")
                files, folders = build_card(plan, options.boards, Path(staging) / "card", bytecode, say)
                say(f"{len(files)} files, {sum(source.stat().st_size for source in files.values()) // 1024} kB, to {target.describe()}:")
                written, removed, kept = update_card(files, folders, target, options.dry_run, say)
                removed += retire(plan, files, target, load_retired(), options.dry_run, say)
        finally:
            target.close(bool(written or removed) and not options.dry_run)  # a board is started again whatever happened
        verb = "to write" if options.dry_run else "written"
        say(f"{written} {verb}, {removed} {'to remove' if options.dry_run else 'removed'}, {kept} already there.")
        return 0
    except Problem as problem:
        say(f"board_sd: {problem}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
