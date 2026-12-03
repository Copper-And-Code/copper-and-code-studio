"""Make ha_icons.ttf, the icons of the panel's tabs, routines and notices: a subset of the Material Design Icons font
(Pictogrammers, Apache 2.0) with the icons named in ICONS, at their usual code points, and print
their names and code points for ha_notify.

    python3 examples/480x480/ha-panel/make_icons.py [mdi-webfont.ttf charmap.json]

By default the font is the one QtAwesome brings (materialdesignicons 6.9.96), in the IDE's venv.
It needs fontTools (pip install fonttools). Then add the font again to the project, in place of the
old one: the MCP tool add_font with replace, or Project → Fonts in the IDE; and put the new icons
in ICON_CHARACTERS of ha_notify, so that the widgets that carry the glyphs have them.
"""
import json
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
VENV_FONTS = HERE.parents[1] / ".venv/lib/python3.12/site-packages/qtawesome/fonts"

# Icons for the house; never brand or logo icons, which the licence of the font does not cover.
ICONS = """bell bell-ring bell-alert alert alert-circle information check-circle close-circle home home-alert
shield-home door-open door-closed window-open-variant garage-open lock lock-open-variant washing-machine
tumble-dryer dishwasher fridge stove coffee lightbulb power-plug fire smoke-detector water-alert water
thermometer snowflake weather-sunny weather-rainy weather-lightning weather-windy umbrella
package-variant-closed mailbox doorbell trash-can recycle car battery-alert wifi-off server cellphone
calendar clock-outline pill motion-sensor cctv account dog flower solar-power flash gift robot-vacuum fan
radiator air-conditioner leaf heart message-text
play-circle script-text-play weather-partly-cloudy weather-night movie-open bed sofa home-export-outline
home-import-outline""".split()


def main():
    font_path = Path(sys.argv[1]) if len(sys.argv) > 2 else VENV_FONTS / "materialdesignicons6-webfont-6.9.96.ttf"
    charmap_path = Path(sys.argv[2]) if len(sys.argv) > 2 else VENV_FONTS / "materialdesignicons6-webfont-charmap-6.9.96.json"
    charmap = json.loads(charmap_path.read_text())
    points = {name: int(charmap[name], 16) for name in ICONS}
    options = subset.Options()
    options.layout_features = []
    options.name_IDs = ["*"]
    options.notdef_outline = True
    font = TTFont(str(font_path))
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=points.values())
    subsetter.subset(font)
    target = HERE / "ha_icons.ttf"
    font.save(str(target))
    print("wrote %s, %d bytes, %d icons" % (target, target.stat().st_size, len(points)))
    print("ICONS = {")
    for name, point in points.items():
        print('    "%s": 0x%X,' % (name, point))
    print("}")


if __name__ == "__main__":
    main()
