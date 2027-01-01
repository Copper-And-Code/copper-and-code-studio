#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The notices of the packages: what each one holds of others, its version, its licence, the texts.

    packaging/notices.py linux dist/copper-and-code-studio/_internal PYZ-00.toc appimage-runtime
    packaging/notices.py windows build/windows-portable/Copper_and_Code_Studio <folder of the extracted vc_redist>
    packaging/notices.py qt <folder with the extracted sources of Qt and pyside-setup>

The first two run in the builds, after package_files.py: they write LIST.md and the texts in the folder of
the licences of the package. What comes from Ubuntu is asked to dpkg on the computer that builds, because
the build updates it; the rest is in notices.toml and in packaging/notices/. Something without a notice, or
a notice that no longer matches its file, stops the build.

The third is for a new version of Qt: it reads the qt_attribution.json files again and writes packaging/notices/qt/.
"""

import importlib.metadata
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from package_files import LISTS, read_list  # noqa: E402
from sources import RELEASES, SOURCES, archive_name, is_wanted, studio_version, ubuntu_source  # noqa: E402

NOTICES = tomllib.loads((HERE / "notices.toml").read_text(encoding="utf-8"))
TEXTS = HERE / "notices"
FOLDERS = {"linux": "share/doc/copper-and-code-studio/licenses/third-party", "windows": "licenses/third-party"}
UBUNTU_DOC = Path("/usr/share/doc")
COMMON_LICENSES = Path("/usr/share/common-licenses")
# The libraries of Qt, by the name in their file, and the module qt_attribution.json calls them. None: it lists nothing.
QT_MODULES = {
    "Concurrent": None, "Core": "qtcore", "DBus": "qtdbus", "Gui": "qtgui", "Multimedia": "qtmultimedia", "Network": "qtnetwork", "OpenGL": None, "PrintSupport": None,
    "Svg": "qtsvg", "Test": "qttestlib", "WaylandClient": "qtwaylandcompositor", "Widgets": None, "WlShellIntegration": None, "XcbQpa": None,
}  # fmt: skip
QT_SOURCES = "https://download.qt.io/official_releases/qt/{minor}/{version}/submodules/{module}-everywhere-src-{version}.tar.xz"
# In the archive of the modules, and named by other notices: Studio, PySide6, the hooks of PyInstaller.
NOT_PACKAGES = {"copper_and_code_studio", "PySide6", "shiboken6", "_pyi_rth_utils"}


def expand(text):
    """The names a "files" of notices.toml stands for: "lib{a,b}.so" is liba.so and libb.so."""
    head, brace, rest = text.partition("{")
    if not brace:
        return [text]
    choices, _, tail = rest.partition("}")
    return [head + choice + end for choice in choices.split(",") for end in expand(tail)]


def files_of(part, listed):
    return [name for text in part.get("files", []) for name in expand(text) if name in listed]


def without_notice(listed):
    """The files of a list that notices.toml does not cover."""
    covered = {name for part in NOTICES["part"] for name in files_of(part, listed)}
    return [name for name, origin in listed.items() if origin not in NOTICES["ubuntu"] and name not in covered]


def text_file(name):
    """Where a text is: among the notices, or with the licences the packages already had."""
    if name == "GPL-3.0.txt":
        return ROOT / "LICENSE"
    exported = ROOT / "copper_and_code_studio/gen/output"
    folders = (TEXTS, HERE / "licenses", exported / "licenses", exported / "licenses-unix", exported / "licenses-windows")
    return next((folder / name for folder in folders if (folder / name).is_file()), None)


def file_version(path):
    """The version Windows shows for a DLL, from its VS_FIXEDFILEINFO."""
    data = path.read_bytes()
    high, low = struct.unpack_from("<2I", data, data.index(b"\xbd\x04\xef\xfe") + 8)
    return f"{high >> 16}.{high & 0xFFFF}.{low >> 16}.{low & 0xFFFF}"


def holds(path, text):
    data = path.read_bytes()
    return text.encode() in data or text.encode("utf-16-le") in data


def wheel_version(name, given):
    """The version of an installed wheel: in the package for Windows, or in the Python that builds the AppImage."""
    found = importlib.metadata.distributions(name=name, **({"path": given["wheels"]} if "wheels" in given else {}))
    return next((distribution.version for distribution in found), None)


def visual_cpp_licence(extracted):
    """The licence, in English, inside the installer of the Visual C++ runtime: its manifest is the file named 0."""
    names = re.findall(r'<Payload [^>]*FilePath="license\.rtf"[^>]*SourcePath="(\w+)"', (extracted / "0").read_text(encoding="utf-8"))
    if len(names) != 1:
        raise SystemExit(f"{extracted}: license.rtf is not in the manifest of vc_redist.x64.exe")
    return extracted / names[0]


def ubuntu_rows(listed, target):
    """One row for each package of Ubuntu, and its copyright file copied."""
    rows, common = [], set()
    for package in sorted({origin for origin in listed.values() if origin in NOTICES["ubuntu"]}):
        notice = NOTICES["ubuntu"][package]
        version, *source = ubuntu_source(package)
        copyright_ = UBUNTU_DOC / package / "copyright"
        if not copyright_.is_file():
            raise SystemExit(f"{package}: this computer does not have its copyright file")
        text = copyright_.read_text(encoding="utf-8", errors="replace")
        lines = [line.strip() for line in text.splitlines()]
        if lines[notice["line"] - 1 : notice["line"]] != [notice["text"]]:
            found = [number for number, line in enumerate(lines, 1) if line == notice["text"]]
            raise SystemExit(f"{package}: line {notice['line']} of its copyright file is no longer “{notice['text']}”, now at {found or 'no line'}. Read it again and correct notices.toml")
        (target / "ubuntu" / package).mkdir(parents=True)
        shutil.copyfile(copyright_, target / "ubuntu" / package / "copyright")
        common.update(name.rstrip(".") for name in re.findall(r"/usr/share/common-licenses/([\w.-]+)", text))
        names = [Path(name).name for name, origin in listed.items() if origin == package]
        note = "; ".join([*filter(None, [notice.get("note")]), *(f"text: {name}" for name in copy_texts(notice, target))])
        origin = " ".join(source) + ", in the archive" * is_wanted(package)
        rows.append((package, version, names, notice["licence"], f"line {notice['line']}: “{notice['text']}”", note, origin))
    # The copyright files give the long licences as files of Debian and Ubuntu, which another system does not have.
    for name in sorted(common):
        if (COMMON_LICENSES / name).is_file():
            (target / "ubuntu/common-licenses").mkdir(exist_ok=True)
            shutil.copyfile(COMMON_LICENSES / name, target / "ubuntu/common-licenses" / name)
    return rows


def copy_texts(notice, target, given=None):
    """The texts of a notice, copied, and their names. `given` are those the build has at hand, by name."""
    for name in notice.get("texts", []):
        source = (given or {}).get(name) or text_file(name)
        if source is None:
            raise SystemExit(f"{name}: a text named in notices.toml that packaging/notices/ does not have")
        shutil.copyfile(source, target / name)
    return list(notice.get("texts", []))


def distribution_rows(distributions, target):
    """One row for each Python package, and the texts its wheel has."""
    rows = []
    for distribution in sorted(distributions, key=lambda item: item.name.lower()):
        name = distribution.name.lower()
        notice = NOTICES["python"].get(name)
        if notice is None:
            raise SystemExit(f"{distribution.name}: a Python package without a notice in notices.toml")
        declared = distribution.metadata.get("License-Expression")
        if declared and declared != notice["licence"]:
            raise SystemExit(f"{distribution.name}: its metadata says {declared}, notices.toml {notice['licence']}")
        texts = copy_texts(notice, target) + distribution_texts(distribution, target)
        if not texts:
            raise SystemExit(f"{distribution.name}: its wheel has no licence text, and notices.toml names none")
        licence = "; ".join(notice[key] for key in ("licence", "note") if key in notice)
        rows.append((name, distribution.version, licence, texts, f"https://pypi.org/project/{name}/{distribution.version}/" + ", and the archive of the sources" * is_archived({"name": name})))
    return rows


def distribution_texts(distribution, target):
    texts = []
    for file in distribution.files or []:
        if re.match(r"(licen[cs]e|copying|notice)", file.name, re.IGNORECASE) and ".dist-info" in file.parts[0]:
            texts.append(f"python/{distribution.name.lower()}/{file.name}")
            (target / texts[-1]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file.locate(), target / texts[-1])
    return texts


def distributions_in_appimage(toc):
    """The Python packages PyInstaller put in the archive of the modules, from its table of contents."""
    owners = importlib.metadata.packages_distributions()
    modules = {name.partition(".")[0] for name in re.findall(r"^\s*\[?\('([\w.]+)',", Path(toc).read_text(encoding="utf-8"), re.MULTILINE)}
    others = modules - NOT_PACKAGES - set(sys.stdlib_module_names)
    if unknown := sorted(others - set(owners)):
        raise SystemExit(f"Python modules of the AppImage that belong to no installed package: {', '.join(unknown)}")
    return [importlib.metadata.distribution(name) for name in {owner for module in others for owner in owners[module]}]


def is_archived(part):
    """If the source of a component is in the archive of the release. The zlib of Python has the name of another's."""
    folders = {source["folder"] for source in SOURCES["source"] if source["part"] == part["name"]}
    return bool(folders) and ("appimage-runtime" not in folders or part.get("only") == "appimage")


def part_rows(system, folder, listed, target, given):
    """One row for each component of notices.toml that is in this package."""
    rows = []
    for part in NOTICES["part"]:
        names = files_of(part, listed)
        if not names and part.get("only") not in given:
            continue
        paths = [folder / name for name in names] or [given[part["only"]]]
        if "holds" in part and not any(holds(path, part["holds"]) for path in paths):
            raise SystemExit(f"{part['name']} {part['version']}: “{part['holds']}” is in none of {', '.join(map(str, paths))}. Another version? Correct notices.toml and its texts")
        if "wheel" in part and wheel_version(part["wheel"], given) != part["version"]:
            raise SystemExit(f"{part['name']} {part['version']}: the wheel is {wheel_version(part['wheel'], given)}. Correct notices.toml and its texts")
        texts = copy_texts(part, target, given)
        match part.get("version_of"):
            case None:
                version = part["version"]
            case "studio":
                version = studio_version()
            case "pyinstaller":
                distribution = importlib.metadata.distribution("pyinstaller")
                version, texts = distribution.version, distribution_texts(distribution, target)
            case name:
                version = file_version(folder / name)
        where = names or [{"pyinstaller": "the program copper-and-code-studio", "appimage": "the head of the AppImage"}[part["only"]]]
        found = f"Version read: {part['version_read']}" if "version_read" in part else f"Version reconstructed: {part['version_rebuilt']}"
        rows.append((part["name"], version, found.replace("{holds}", part.get("holds", "")), where, part["licence"], part["read"], part.get("note", ""), texts, part["source"].replace("{version}", version) + ", and the archive of the sources" * is_archived(part)))
    return rows


def qt_index():
    return json.loads((TEXTS / "qt/index.json").read_text(encoding="utf-8"))


def qt_modules(listed):
    """The modules of qt_attribution.json that a package has."""
    libraries = {match.group(1) for name in listed if (match := re.search(r"/(?:lib)?Qt6(\w+)\.(?:dll|so\.6)$", name))}
    if unknown := sorted(libraries - set(QT_MODULES)):
        raise SystemExit(f"Qt6{', Qt6'.join(unknown)}: say in QT_MODULES of notices.py which module of qt_attribution.json it is")
    modules = {QT_MODULES[name] for name in libraries} | {"qtforpython"}
    if any(re.search(r"/(?:lib)?q(?:tiff|webp)\.(?:dll|so)$", name) for name in listed):
        modules.add("qtimageformats")
    return modules


def qt_entries(system, listed, entries):
    """What the libraries of Qt of a package hold of others, out of the entries of qt_attribution.json."""
    modules, only = qt_modules(listed), NOTICES["qt"]["only"]
    return [entry for entry in entries if entry["module"] in modules and only.get(entry["id"], system) == system]


def is_optional(entry):
    """If Qt's own sentence says that a build of Qt can be without this part."""
    return re.search(r"optionally|configur|\bif\b", entry["used"], re.IGNORECASE) is not None


def look_for(system, folder, entries):
    """The parts of Qt in three groups: here, not here because this Qt uses another library, not verified."""
    here, elsewhere, unknown = [], [], []
    for entry in entries:
        seen = NOTICES["qt"]["seen"][system].get(entry["id"])
        if not is_optional(entry):
            here.append((entry, ""))
            continue
        if seen is None:
            unknown.append((entry, ""))
            continue
        data, name = (folder / seen["file"]).read_bytes(), Path(seen["file"]).name
        proof = bytes.fromhex(seen["bytes"]) if "bytes" in seen else seen.get("holds", seen.get("uses")).encode()
        if proof not in data:
            raise SystemExit(f"{entry['name']}: {name} no longer has what [qt.seen.{system}] of notices.toml says. Look for it again")
        if "uses" in seen:
            elsewhere.append((entry, " of ".join([f"{name} asks for {seen['uses']}", *([seen["of"]] if "of" in seen else [])])))
        else:
            here.append((entry, f"{name}: {seen.get('what') or '“' + seen['holds'] + '”'}"))
    return here, elsewhere, unknown


def write(system, folder, distributions, given):
    """LIST.md and the texts, in the folder of the licences of a package."""
    listed = read_list(LISTS[system])
    if missing := without_notice(listed):
        raise SystemExit("Without a notice in packaging/notices.toml:\n" + "\n".join(f"{name}  {listed[name]}" for name in missing))
    target = folder / FOLDERS[system]
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    index = qt_index()
    here, elsewhere, unknown = look_for(system, folder, qt_entries(system, listed, index["entries"]))
    for name in sorted({text for entry, _ in here + unknown for text in entry["texts"]}):
        (target / "qt" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TEXTS / "qt" / name, target / "qt" / name)
    parts = part_rows(system, folder, listed, target, given)
    python = distribution_rows(distributions, target)
    ubuntu = ubuntu_rows(listed, target) if system == "linux" else []
    lines = [
        f"# What the package for {system.capitalize()} holds of others",
        "",
        f"Written by packaging/notices.py during the build, from packaging/{LISTS[system].name}, which names every program and library of the package. The texts are in this folder. These are facts read from the files, not legal advice. The fonts, the icons and the examples are in THIRD_PARTY.md.",
        "",
        "## How the versions were found",
        "",
        "- Read: the package says it. For the packages of Ubuntu, by dpkg-query, in the container of the build; for the Python packages, by the metadata of their wheel; for a component, where its line “Version read” says.",
        f"- Written by Qt in the sources of its version {index['version']}: the parts inside Qt and PySide6.",
        f"- Reconstructed: the package does not say it, or not enough, and the line “Version reconstructed” says what it was worked out from. They are {', '.join(f'{part[0]} {part[1]}' for part in parts if 'reconstructed' in part[2].partition(':')[0])}.",
        "",
        "## Where the sources are",
        "",
        f"The sources of the parts under the LGPL and the GPL are in {archive_name(studio_version())}, which the build of the AppImage makes. The release of a version has it next to the packages, and packaging/release.py makes no release without it: {RELEASES}/tag/v{studio_version()}. A package built for a trial is in no release: whoever gives it out gives the archive of its build too. In this list they are the ones that name the archive. Out of it are the parts whose licence offers another one, or has an exception for who uses them, such as the libraries of GCC.",
        "",
        "## Components",
        *(line for part in parts for line in section(*part)),
        "",
        "## Python packages",
        "",
        "The licence is the one their metadata declares.",
        "",
        *table(("Package", "Version", "Licence", "Texts", "Sources"), python),
        "",
        "## Inside Qt and PySide6",
        "",
        f"What the sources of Qt {index['version']} say of the modules in this package, in their qt_attribution.json files. “Used” is Qt's own sentence. When it says that a build can be without the part, the part was looked for in the libraries of this package, and “Seen in” says what was found. The others were not looked for. The sources:",
        "",
        *(f"- {QT_SOURCES.format(minor=index['version'].rpartition('.')[0], version=index['version'], module=module)}" for module in NOTICES["qt"]["sources"][system]),
        f"- {next(part['source'] for part in NOTICES['part'] if part['name'] == 'PySide6 and Shiboken')}",
        "",
        *qt_table(here, "Seen in"),
    ]
    if unknown:
        lines += ["", "### Listed by Qt as optional, not verified whether in this build", "", *qt_table(unknown)]
    if elsewhere:
        lines += ["", "### Listed by Qt as optional, and not in this build", "", "The library of Qt asks another library for it, which has its own notice in this list.", "", *qt_table(elsewhere, "Why", texts=False)]
    if ubuntu:
        lines += [
            "",
            "## Packages of Ubuntu 24.04",
            "",
            "The licence is the one of the library: its source often has tools and tests under others, all in the package's copyright file, which is ubuntu/<package>/copyright here. “Read in” is a line of that file. The long licences the files refer to are in ubuntu/common-licenses.",
            "",
            *table(("Package", "Version", "Files", "Licence of the library", "Read in", "Note", "Source"), ubuntu),
        ]
    (target / "LIST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Notices: {len(parts)} components, {len(python)} Python packages, {len(here)} parts of Qt ({len(unknown)} more not verified, {len(elsewhere)} not in this build), {len(ubuntu)} packages of Ubuntu in {target / 'LIST.md'}")


def section(name, version, found, files, licence, read, note, texts, source):
    """A component, with its files by folder."""
    folders = {}
    for file in files:
        folder, slash, name_ = file.rpartition("/")
        folders.setdefault(folder + slash, []).append(name_)
    lines = ["", f"### {name} {version}", "", f"- {found}", f"- Licence: {licence}", f"- Licence read in: {read}"]
    lines += [f"- Note: {note}"] * bool(note) + [f"- Texts: {', '.join(texts)}"] * bool(texts) + [f"- Sources: {source}"]
    return lines + [f"- Files: {folder}{names[0]}" if len(names) == 1 else f"- Files in {folder or 'the main folder'}: {', '.join(names)}" for folder, names in folders.items()]


def qt_table(found, proof=None, texts=True):
    """A table of the parts of Qt, with a column for the proof and one for the texts when they are wanted."""
    heads = ["Part", "Version", "Licence", "Used", *[proof] * bool(proof), "In the sources", *["Texts"] * texts]
    rows = [[entry["name"], entry["version"], entry["licence"], entry["used"], *[why] * bool(proof), entry["source"], *[[f"qt/{text}" for text in entry["texts"]]] * texts] for entry, why in found]
    return table(heads, rows)


def table(heads, rows):
    def cell(value):
        return (", ".join(value) if isinstance(value, list) else str(value)).replace("|", "\\|").replace("\n", " ")

    return ["| " + " | ".join(line) + " |" for line in (heads, ["---"] * len(heads), *([cell(value) for value in row] for row in rows))]


def read_qt(sources):
    """packaging/notices/qt/ from the sources of Qt: what is in at least one package, with its texts."""
    folders = sorted(path for path in Path(sources).iterdir() if (path / "LICENSES").is_dir())
    entries, texts, seen = [], {}, set()
    version = next(part["version"] for part in NOTICES["part"] if part["name"] == "Qt")
    for folder in folders:
        for path in sorted(folder.rglob("qt_attribution.json")):
            found = json.loads(path.read_text(encoding="utf-8"), strict=False)  # some have line breaks inside the texts
            for item in found if isinstance(found, list) else [found]:
                if "libs" not in item.get("QtParts", ["libs"]) or item["Id"] in NOTICES["qt"]["left_out"]:
                    continue
                key = re.sub(r"[^\w.-]", "-", item["Id"])
                key = f"{key}-{path.parent.name}" if key in seen else key
                seen.add(key)
                names = [name for name in re.split(r"[\s()]+", item.get("LicenseId", "")) if name and name not in ("AND", "OR", "WITH")]
                entry = {
                    "id": item["Id"],
                    "name": item["Name"],
                    "module": item.get("QDocModule", "").lower(),
                    "version": item.get("Version", ""),
                    "licence": item.get("LicenseId") or item["License"],
                    "used": " ".join(item.get("QtUsage", "").split()),
                    "source": f"{folder.name}/{path.parent.relative_to(folder).as_posix()}",
                    "texts": [f"{key}.txt"],
                }
                entries.append(entry)
                texts[f"{key}.txt"] = qt_text(item, entry, path.parent, version)
                for name in names:
                    source = next((other / "LICENSES" / f"{name}.txt" for other in (folder, *folders) if (other / "LICENSES" / f"{name}.txt").is_file()), None)
                    if source:
                        entry["texts"].append(f"LICENSES/{name}.txt")
                        texts[f"LICENSES/{name}.txt"] = source.read_text(encoding="utf-8", errors="replace")
                    elif not (item.get("LicenseFile") or item.get("LicenseFiles")):
                        raise SystemExit(f"{item['Name']}: no text for {name}")
    packages = {system: read_list(path) for system, path in LISTS.items()}
    used = [entry for entry in entries if any(entry in qt_entries(system, listed, entries) for system, listed in packages.items())]
    target = TEXTS / "qt"
    shutil.rmtree(target, ignore_errors=True)
    (target / "LICENSES").mkdir(parents=True)
    for name in sorted({name for entry in used for name in entry["texts"]}):
        (target / name).write_text("\n".join(line.rstrip() for line in texts[name].strip().splitlines()) + "\n", encoding="utf-8")
    (target / "index.json").write_text(json.dumps({"version": version, "entries": used}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(used)} parts of Qt {version} in {target}")


def qt_text(item, entry, place, version):
    """The notice of a part of Qt: the copyright and the licence files its qt_attribution.json names."""
    copyright_ = item.get("Copyright", [])
    lines = [copyright_] if isinstance(copyright_, str) else list(copyright_)
    if "CopyrightFile" in item:
        lines.append((place / item["CopyrightFile"]).read_text(encoding="utf-8", errors="replace").strip())
    head = [f"{item['Name']} {entry['version']}".strip(), f"Licence: {item['License']} ({entry['licence']})", f"In the sources of Qt {version}: {entry['source']}", f"Home page: {item.get('Homepage', '-')}", ""]
    for name in item.get("LicenseFiles", [item["LicenseFile"]] if "LicenseFile" in item else []):
        lines += ["", f"---- {Path(name).name} ----", "", (place / name).read_text(encoding="utf-8", errors="replace").strip()]
    return "\n".join(head + lines)


def main(arguments):
    match arguments:
        case ["linux", folder, toc, runtime]:
            program = Path(folder).parent / "copper-and-code-studio"
            write("linux", Path(folder), distributions_in_appimage(toc), {"appimage": Path(runtime), "pyinstaller": program})
        case ["windows", folder, redistributable]:
            packages = Path(folder) / "python/Lib/site-packages"
            wheels = [item for item in importlib.metadata.distributions(path=[str(packages)]) if not item.name.lower().startswith(("pyside6", "shiboken6"))]
            write("windows", Path(folder), wheels, {"microsoft-visual-cpp-runtime.rtf": visual_cpp_licence(Path(redistributable)), "wheels": [str(packages)]})
        case ["qt", sources]:
            read_qt(sources)
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
