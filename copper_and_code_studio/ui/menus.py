# SPDX-License-Identifier: GPL-3.0-or-later
"""Groups with a title in a menu."""
from copper_and_code_studio.platform import IS_MACOS


def add_section(menu, title):
    """A line with the title of the entries that follow, as QMenu.addSection.

    The menu bar of macOS draws a section as a line without its title: there the title is an entry
    that cannot be chosen."""
    if not IS_MACOS:
        return menu.addSection(title)
    if menu.actions():
        menu.addSeparator()
    heading = menu.addAction(title)
    heading.setEnabled(False)
    return heading
