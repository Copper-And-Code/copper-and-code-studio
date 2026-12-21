# SPDX-License-Identifier: GPL-3.0-or-later
"""What is different between two versions of a project, compared by id: pages, widgets and code."""
from dataclasses import dataclass, field

from copper_and_code_studio.core.i18n import tr

MOST_WIDGETS = 8  # named for each page and kind; the others are counted
MOST_FIELDS = 3
PROJECT_FIELDS = ("projectName", "display", "board", "runTarget", "variables")


@dataclass
class PageChanges:
    id: str
    name: str
    added: list = field(default_factory=list)  # (id, name)
    changed: list = field(default_factory=list)  # (id, name, [what])
    removed: list = field(default_factory=list)  # name


@dataclass
class Changes:
    pages: list = field(default_factory=list)  # PageChanges of the pages with widgets that differ
    pages_added: list = field(default_factory=list)  # (id, name)
    pages_removed: list = field(default_factory=list)  # name
    pages_changed: list = field(default_factory=list)  # name: renamed, resized or moved
    code: list = field(default_factory=list)  # (sign, name): "+", "−" or ""
    project: list = field(default_factory=list)  # settings and assets

    def __bool__(self):
        return any((self.pages, self.pages_added, self.pages_removed, self.pages_changed, self.code, self.project))

    @property
    def page_to_show(self):
        """The id of the page where there is something to look at: a new one, or the first that changed."""
        if self.pages_added:
            return self.pages_added[-1][0]
        return next((page.id for page in self.pages if page.added or page.changed), self.pages[0].id if self.pages else None)

    def text(self):
        """One line, without the words that introduce it."""
        parts = []
        for page in self.pages:
            pieces = [f"+ {_names(name for _id, name in page.added)}"] if page.added else []
            if page.changed:
                pieces.append(_names(f"{name} ({_names(what, MOST_FIELDS)})" for _id, name, what in page.changed))
            if page.removed:
                pieces.append(f"− {_names(page.removed)}")
            parts.append(tr("{changes} on {page}", changes=", ".join(pieces), page=page.name))
        parts += [tr("+ page {name}", name=name) for _id, name in self.pages_added]
        parts += [tr("− page {name}", name=name) for name in self.pages_removed]
        parts += [tr("page {name}", name=name) for name in self.pages_changed]
        if self.code:
            parts.append(tr("code: {names}", names=_names(f"{sign} {name}" if sign else name for sign, name in self.code)))
        if self.project:
            parts.append(tr("project: {names}", names=_names(self.project)))
        return "; ".join(parts)


def _names(names, most=MOST_WIDGETS):
    names = list(names)
    return ", ".join(names[:most]) + (" " + tr("and {count} more", count=len(names) - most) if len(names) > most else "")


def _what(before, after):
    """The names of what differs in a widget: its properties by name, the rest by kind."""
    old, new = before.get("props") or {}, after.get("props") or {}
    found = ["name"] if before["name"] != after["name"] else []
    found += [key for key in dict.fromkeys((*new, *old)) if new.get(key) != old.get(key)]
    return found + [key for key in ("type", "parentId", "events", "customStyles", "animations", "binding") if (before.get(key) or None) != (after.get(key) or None)]


def _by_name(before, after, names=lambda name: name):
    """(sign, name) of what was added to, changed in or removed from a dictionary."""
    found = [("" if key in before else "+", names(key)) for key, value in after.items() if before.get(key) != value]
    return found + [("−", names(key)) for key in before if key not in after]


def compare(before, after):
    """The changes from before to after, both as Project.to_dict gives them."""
    result = Changes()
    old_pages = {page["id"]: page for page in before["pages"]}
    new_pages = {page["id"]: page for page in after["pages"]}
    old_widgets = {widget["id"]: (page["id"], widget) for page in before["pages"] for widget in page["widgets"]}
    new_widgets = {widget["id"] for page in after["pages"] for widget in page["widgets"]}
    result.pages_added = [(key, page["name"]) for key, page in new_pages.items() if key not in old_pages]
    result.pages_removed = [page["name"] for key, page in old_pages.items() if key not in new_pages]
    kept = [key for key in new_pages if key in old_pages]
    moved = kept != [key for key in old_pages if key in new_pages]
    for key, page in new_pages.items():
        old = old_pages.get(key)
        found = PageChanges(key, page["name"])
        for widget in page["widgets"]:
            page_before, widget_before = old_widgets.get(widget["id"], (None, None))
            if widget_before is None:
                found.added.append((widget["id"], widget["name"]))
            else:
                what = _what(widget_before, widget) + (["page"] if page_before != key else [])
                if what:
                    found.changed.append((widget["id"], widget["name"], what))
        if old is not None:
            found.removed = [widget["name"] for widget in old["widgets"] if widget["id"] not in new_widgets]
            order = [widget["id"] for widget in page["widgets"]]
            before_order = [widget["id"] for widget in old["widgets"]]
            same_order = [item for item in order if item in set(before_order)] == [item for item in before_order if item in set(order)]
            if any(old.get(name) != page.get(name) for name in ("name", "canvasSize", "designSize")) or not same_order or (moved and kept.index(key) != [item for item in old_pages if item in new_pages].index(key)):
                result.pages_changed.append(page["name"])
        if found.added or found.changed or found.removed:
            result.pages.append(found)
    old_code, new_code = before["code"], after["code"]
    if old_code.get("module") != new_code.get("module"):
        result.code.append(("", tr("(General)")))
    result.code += _by_name(old_code.get("handlers") or {}, new_code.get("handlers") or {})
    old_modules, new_modules = ({item["name"]: item.get("source") for item in data.get("modules") or []} for data in (before, after))
    result.code += _by_name(old_modules, new_modules, lambda name: f"{name}.py")
    result.project = [key for key in PROJECT_FIELDS if before.get(key) != after.get(key)]
    result.project += [key for key in dict.fromkeys((*after["assets"], *before["assets"])) if key != "blocks" and before["assets"].get(key) != after["assets"].get(key)]
    return result
