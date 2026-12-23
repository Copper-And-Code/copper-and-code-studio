# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the IDE keeps its settings (QSettings), and the copy of those saved under an old name."""
from PySide6.QtCore import QSettings

from copper_and_code_studio.platform import IS_MACOS

ORGANIZATION = "CopperAndCode"
APPLICATION = "Copper and Code Studio"
# the names up to 0.7 and up to 0.4, newest first
OLD_APPLICATIONS = ("LVGL MPY Studio", "LVGL IDE")


def _settings(application):
    # not QSettings(organization, application): that one ignores the default format, and the self-test
    # and the tests, which change it, would write in the settings of the person
    settings = QSettings(QSettings.defaultFormat(), QSettings.UserScope, ORGANIZATION, application)
    if IS_MACOS:  # there Qt also lists the preferences of the whole system: ours would never look empty
        settings.setFallbacksEnabled(False)
    return settings


def app_settings():
    return _settings(APPLICATION)


def adopt_old_settings():
    """The settings of the IDE. On the first start under this name, those saved under the newest
    old name are copied, once; the old ones are left for an earlier version of the IDE."""
    settings = app_settings()
    if settings.allKeys():
        return settings
    for name in OLD_APPLICATIONS:
        old = _settings(name)
        keys = old.allKeys()
        if keys:
            for key in keys:
                settings.setValue(key, old.value(key))
            settings.sync()
            break
    return settings
