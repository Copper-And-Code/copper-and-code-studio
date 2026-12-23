# SPDX-License-Identifier: GPL-3.0-or-later
"""Convert a TrueType or OpenType font to LVGL's binary format, with Qt as the rasteriser.

It does the job of lv_font_conv without Node.js. Compared with LVGL's own Montserrat, which that
tool made, metrics are the same and pixels differ by at most one level of sixteen on fewer than
one in a thousand, and kerning is the same wherever that font has it. This module needs Qt, so it
lives outside the Qt-free packages; copper_and_code_studio.gen.fonts calls it when a project uses its own
fonts.

On a Mac Qt draws glyphs with Apple's engine, whose sizes and pixels are others. There the glyphs
come from FreeType itself, asked for what Qt asks it for on Linux, so that a project gives the same
fonts wherever it is made; the tests compare the two on Linux. Kerning comes there from HarfBuzz,
which is what Qt uses for it: Qt itself stops for ever when a thread takes away a font it had added.
"""

import ctypes
import io
import math

from PySide6.QtCore import QByteArray
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QImage, QRawFont, QTextLayout

from copper_and_code_studio.gen.binfont import write_binfont
from copper_and_code_studio.platform import IS_MACOS

_application = None
KERNING_LIMIT = 400  # above this many characters only Latin, Greek and Cyrillic are kerned


def _qt():
    """Fonts need a Qt application; the command line and the MCP server have none of their own.

    A full QApplication, not the lighter QGuiApplication: the same process may open windows later,
    and Qt aborts if widgets are created on an application that is not one.
    """
    global _application
    if QGuiApplication.instance() is None:
        import os

        from PySide6.QtWidgets import QApplication

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        _application = QApplication([])


def kerned_characters(characters):
    characters = [char for char in dict.fromkeys(characters) if len(char) == 1]
    if len(characters) > KERNING_LIMIT:  # every character against every other one: kept to the scripts that kern
        characters = [char for char in characters if ord(char) < 0x0530]
    return characters


def kerning_with_qt(data, size, characters):
    """{(code, next code): change of the advance in 1/16 pixel} for the pairs of characters the font kerns.

    Qt gives kerning only through text layout, which reads it from the font as a browser would. Each
    character is laid out followed by every other one, at one pixel per font unit and without
    hinting, so the distances are the values the font holds; ligatures are off, to keep one glyph
    per character. A font that cannot be laid out reliably gets no kerning rather than a wrong one.
    """
    _qt()
    characters = kerned_characters(characters)
    identifier = QFontDatabase.addApplicationFontFromData(QByteArray(bytes(data)))
    families = QFontDatabase.applicationFontFamilies(identifier) if identifier >= 0 else []
    if not families or not hasattr(QFont, "setFeature"):
        return {}
    try:
        units = QRawFont(QByteArray(bytes(data)), 64, QFont.PreferNoHinting).unitsPerEm()
        raw = QRawFont(QByteArray(bytes(data)), units, QFont.PreferNoHinting)
        font = QFont(families[0])
        styles = QFontDatabase.styles(families[0])
        if styles:
            font.setStyleName(styles[0])
        font.setPixelSize(round(units))
        font.setHintingPreference(QFont.PreferNoHinting)
        for feature in ("liga", "clig", "dlig", "calt"):
            font.setFeature(QFont.Tag(feature), 0)
        glyph = {char: indexes[0] for char in characters if (indexes := raw.glyphIndexesForString(char)) and indexes[0]}
        advance = {char: raw.advancesForGlyphIndexes([index])[0].x() for char, index in glyph.items()}
        pairs = {}
        for left in glyph:
            text = "".join(left + right for right in glyph)
            layout = QTextLayout(text, font)
            layout.beginLayout()
            layout.createLine().setLineWidth(1e9)
            layout.endLayout()
            runs = layout.glyphRuns()
            indexes = [index for run in runs for index in run.glyphIndexes()]
            positions = [point.x() for run in runs for point in run.positions()]
            expected = [glyph[char] for char in text]
            if indexes != expected or any(run.rawFont().fontTable("head") != raw.fontTable("head") for run in runs):
                continue  # another font answered, or the layout merged glyphs: no kerning for this character
            for number, right in enumerate(glyph):
                value = round((positions[2 * number + 1] - positions[2 * number] - advance[left]) * size / units * 16)
                if value:
                    pairs[ord(left), ord(right)] = value
        return pairs
    finally:
        QFontDatabase.removeApplicationFont(identifier)


def kerning_with_harfbuzz(data, size, characters):
    """What kerning_with_qt gives on Linux, without Qt."""
    import uharfbuzz  # a dependency on a Mac only, and of the tests

    face = uharfbuzz.Face(bytes(data))
    font = uharfbuzz.Font(face)
    units = face.upem
    font.scale = (units, units)  # one unit of the font
    glyph = {char: index for char in kerned_characters(characters) if (index := font.get_nominal_glyph(ord(char)))}
    script = {}
    for char in glyph:
        alone = uharfbuzz.Buffer()
        alone.add_str(char)
        alone.guess_segment_properties()
        script[char] = alone.script  # None for digits, punctuation and the like, which take the script around them
    usual = next((name for name in script.values() if name), "Latn")
    pairs = {}
    for left in glyph:
        for name in dict.fromkeys(script.values()) if script[left] is None else (script[left],):
            rights = [right for right in glyph if script[right] == name or (script[right] is None and (script[left] or name is None))]
            if not rights:
                continue
            buffer = uharfbuzz.Buffer()
            buffer.add_str("".join(left + right for right in rights))
            buffer.direction, buffer.script, buffer.language = "ltr", name or usual, "en"
            uharfbuzz.shape(font, buffer, {"liga": False, "clig": False, "dlig": False, "calt": False})
            if [info.codepoint for info in buffer.glyph_infos] != [glyph[char] for right in rights for char in (left, right)]:
                continue  # glyphs were merged or changed: no kerning for this character
            alone = font.get_glyph_h_advance(glyph[left])
            for number, right in enumerate(rights):
                first, second = buffer.glyph_positions[2 * number:2 * number + 2]
                value = round((first.x_advance - first.x_offset + second.x_offset - alone) * size / units * 16)
                if value:
                    pairs[ord(left), ord(right)] = value
    return pairs


def draw_with_qt(data, size, characters):
    """The font description of write_binfont without its kerning, and the characters without a glyph."""
    _qt()
    raw = QRawFont(QByteArray(bytes(data)), size, QFont.PreferDefaultHinting)
    if not raw.isValid():
        raise ValueError("not a TrueType or OpenType font this program can read")
    units = raw.unitsPerEm()
    design = QRawFont(QByteArray(bytes(data)), units, QFont.PreferNoHinting)  # one pixel per font unit: advances as the font holds them
    glyphs, missing = [], []
    for char in dict.fromkeys(characters):
        if len(char) != 1:
            continue
        indexes = raw.glyphIndexesForString(char)
        if not indexes or indexes[0] == 0:
            missing.append(char)
            continue
        index = indexes[0]
        advance = math.floor(design.advancesForGlyphIndexes([index])[0].x() * size / units * 16 + 0.5)
        image = raw.alphaMapForGlyph(index, QRawFont.PixelAntialiasing)
        if image.isNull() or image.width() == 0 or image.height() == 0:
            glyphs.append({"code": ord(char), "advance": advance, "width": 0, "height": 0, "ofs_x": 0, "ofs_y": 0, "pixels": b""})
            continue
        image = image.convertToFormat(QImage.Format_Alpha8)
        rect = raw.boundingRect(index)
        width, height, stride = image.width(), image.height(), image.bytesPerLine()
        bits = bytes(image.constBits())
        pixels = bytes(bits[row * stride + column] >> 4 for row in range(height) for column in range(width))
        top = math.floor(rect.top())
        glyphs.append({"code": ord(char), "advance": advance, "width": width, "height": height, "ofs_x": math.floor(rect.left()), "ofs_y": -(top + height), "pixels": pixels})
    font = {"size": size, "underline_position": -round(raw.underlinePosition()), "underline_thickness": max(1, round(raw.lineThickness())), "glyphs": glyphs}
    return font, missing


def freetype_index(face, char, symbols):
    """The glyph of a character as Qt looks for it: 0 if there is none."""
    index = face.get_char_index(char)
    if index == 0 and symbols and ord(char) < 0x100:  # a symbol font keeps its characters in the private area
        index = face.get_char_index(chr(0xF000 + ord(char)))
    if index == 0 and char in "\t\u00a0":
        index = freetype_index(face, " ", symbols)
    return index


def draw_with_freetype(data, size, characters):
    """What draw_with_qt gives on Linux, without Qt: same glyphs, same pixels, same measures."""
    import freetype  # a dependency on a Mac only, and of the tests

    # Qt lets FreeType thicken the thin stems of OpenType fonts with PostScript outlines, which FreeType alone does not.
    freetype.raw.FT_Property_Set(freetype.get_handle(), b"cff", b"no-stem-darkening", ctypes.byref(ctypes.c_ubyte(0)))
    try:
        face = freetype.Face(io.BytesIO(bytes(data)))
        style = 1 << 16 if face._FT_Face.contents.style_flags >> 16 else 0  # of a variable font Qt takes the first named style
        face, design = freetype.Face(io.BytesIO(bytes(data)), style), freetype.Face(io.BytesIO(bytes(data)), style)
        if not face.is_scalable:
            raise ValueError("not a TrueType or OpenType font this program can read")
        units = face.units_per_EM
        face.set_char_size(size * 64, size * 64, 72, 72)
        design.set_char_size(units * 64, units * 64, 72, 72)  # one pixel per font unit, as in draw_with_qt
    except freetype.FT_Exception as exc:
        raise ValueError("not a TrueType or OpenType font this program can read") from exc
    maps = {charmap.encoding: charmap for charmap in face.charmaps}
    symbols = maps.get(freetype.FT_ENCODING_MS_SYMBOL) if freetype.FT_ENCODING_UNICODE not in maps else None
    if symbols:  # FreeType leaves such a font without a map of its characters
        face.set_charmap(symbols)
    glyphs, missing = [], []
    for char in dict.fromkeys(characters):
        if len(char) != 1:
            continue
        index = freetype_index(face, char, symbols)
        if index == 0:
            missing.append(char)
            continue
        design.load_glyph(index, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
        advance = math.floor(design.glyph.linearHoriAdvance / 65536 * size / units * 16 + 0.5)
        face.load_glyph(index, freetype.FT_LOAD_TARGET_LIGHT | freetype.FT_LOAD_NO_BITMAP)
        face.glyph.render(freetype.FT_RENDER_MODE_NORMAL)
        bitmap = face.glyph.bitmap
        width, height, stride, bits = bitmap.width, bitmap.rows, bitmap.pitch, bitmap.buffer
        if width == 0 or height == 0:
            glyphs.append({"code": ord(char), "advance": advance, "width": 0, "height": 0, "ofs_x": 0, "ofs_y": 0, "pixels": b""})
            continue
        pixels = bytes(bits[row * stride + column] >> 4 for row in range(height) for column in range(width))
        glyphs.append({"code": ord(char), "advance": advance, "width": width, "height": height, "ofs_x": face.glyph.bitmap_left, "ofs_y": face.glyph.bitmap_top - height, "pixels": pixels})
    # FreeType gives the middle of the line and Qt its top, in 1/64 pixel.
    top, thickness = (round(value * size / units * 64) / 64 for value in (face.underline_position + face.underline_thickness / 2, face.underline_thickness))
    font = {"size": size, "underline_position": round(top), "underline_thickness": max(1, round(thickness)), "glyphs": glyphs}
    return font, missing


def rasterise(data, size, characters):
    """Glyphs of the characters at size pixels: (font description for write_binfont, characters without a glyph)."""
    font, missing = (draw_with_freetype if IS_MACOS else draw_with_qt)(data, size, characters)
    font["kerning"] = (kerning_with_harfbuzz if IS_MACOS else kerning_with_qt)(data, size, [chr(glyph["code"]) for glyph in font["glyphs"]])
    return font, missing


def convert(data, size, characters):
    """{"output": bytes of the LVGL font, "missing": characters the font has no glyph for} or {"error": text}."""
    try:
        font, missing = rasterise(data, size, characters)
        if not font["glyphs"]:
            return {"error": "the font has none of the characters used"}
        return {"output": write_binfont(font), "missing": "".join(missing)}
    except ValueError as exc:
        return {"error": str(exc)}
