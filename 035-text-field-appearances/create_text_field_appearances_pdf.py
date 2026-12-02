"""
Create a PDF form whose text and choice fields have no appearance streams.

Each field shows one entry that decides how the appearance of a variable
text field looks (ISO 32000-2:2020, 12.7.4.3), and a label next to it
names that entry. A PDF processor that generates the appearance streams
can be checked field by field:

* the flags Comb (with /MaxLen), Multiline and Combo, and the alignment /Q;
* the default appearance /DA: its font color, a /DA without a Tf operator,
  no /DA at the field but one in the interactive form, and no /DA at all;
* the border style /BS and the border and background colors of /MK;
* list boxes with one or two selected options (the latter with the flag
  MultiSelect), without a value, and without /Opt;
* an old, compressed appearance stream with another /BBox and an /OC entry,
  which a new appearance replaces;
* fields with /MK /R 90 and 270 on pages with the same /Rotate, as viewers
  write them so that the text reads upright on the rotated page.

All fields have a /Rect of the same size: 200 by 30 points as seen by the
reader. On the rotated pages, that is 30 by 200 points in default user
space. Every field is its own widget annotation. /NeedAppearances is
true, so that viewers generate the appearances.

The file is written without any PDF library, so that every object is
under control. The font is the standard font Helvetica, which is not
embedded.

Usage: python create_text_field_appearances_pdf.py
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

OUTPUT = "text-field-appearances.pdf"

PAGE_WIDTH = 612
PAGE_HEIGHT = 792
DEFAULT_APPEARANCE = "/Helv 12 Tf 0 g"
COMB = 1 << 24
MULTILINE = 1 << 12
COMBO = 1 << 17
MULTI_SELECT = 1 << 21


@dataclass
class Field:
    name: str
    label: str
    entries: str = ""
    value: str | None = "(Jane)"
    default_appearance: str | None = DEFAULT_APPEARANCE
    field_type: str = "/Tx"


FIRST_PAGE_FIELDS = [
    Field("plain", "no further entries"),
    Field("comb", "/Ff Comb, /MaxLen 4", f"/Ff {COMB} /MaxLen 4", "(1234)"),
    Field("multiline", "/Ff Multiline", f"/Ff {MULTILINE}", r"(a\nb)"),
    Field("centered", "/Q 1, centered", "/Q 1"),
    Field("right", "/Q 2, right-aligned", "/Q 2"),
    Field("font_color", "/DA with a red font", default_appearance="/Helv 12 Tf 1 0 0 rg"),
    Field("border_style", "/BS with /W 3 and /S /B, /MK /BC red", "/BS << /W 3 /S /B >> /MK << /BC [1 0 0] >>"),
    Field("empty_border_style", "empty /BS, /MK /BC red", "/BS << >> /MK << /BC [1 0 0] >>"),
    Field("border_color", "/MK /BC red, no /BS", "/MK << /BC [1 0 0] >>"),
    Field("background_color", "/MK /BG gray", "/MK << /BG [0.5] >>"),
    Field(
        "list_box",
        "list box, /Ff MultiSelect, a and c selected",
        f"/Ff {MULTI_SELECT} /Opt [(a) (b) (c)]",
        "[(a) (c)]",
        field_type="/Ch",
    ),
    Field("list_box_with_one_selection", "list box, b selected", "/Opt [(a) (b) (c)]", "(b)", field_type="/Ch"),
    Field("combo_box", "combo box, b selected", f"/Ff {COMBO} /Opt [(a) (b)]", "(b)", field_type="/Ch"),
    Field("form_da", "no /DA, the form has /Helv 7 Tf 0.5 g", default_appearance=None),
    Field("da_without_tf", "/DA without Tf: 0 0 1 rg", default_appearance="0 0 1 rg"),
    Field("old_appearance", "old compressed /AP with /OC", "/AP << /N {old_appearance} 0 R >>"),
    Field("empty_text", "no /V and no /DA", value=None, default_appearance=None),
    Field(
        "empty_list_box",
        "list box without /V and /DA",
        "/Opt [(a) (b)]",
        None,
        default_appearance=None,
        field_type="/Ch",
    ),
    Field(
        "empty_list_box_without_options",
        "list box without /Opt, /V and /DA",
        value=None,
        default_appearance=None,
        field_type="/Ch",
    ),
]
ROTATED_PAGE_FIELDS = {
    90: Field("rotated_page_90", "/MK /R 90 on a page with /Rotate 90", "/MK << /R 90 >>"),
    270: Field("rotated_page_270", "/MK /R 270 on a page with /Rotate 270", "/MK << /R 270 >>"),
}


def stream(dictionary: str, data: bytes) -> bytes:
    return f"<< {dictionary} /Length {len(data)} >>\nstream\n".encode() + data + b"\nendstream"


def widget(field: Field, rect: tuple[int, int, int, int], page: int, old_appearance: int) -> bytes:
    parts = [
        "<< /Type /Annot /Subtype /Widget /F 4",
        f"/P {page} 0 R /FT {field.field_type} /T ({field.name})",
        "/Rect [{} {} {} {}]".format(*rect),
    ]
    if field.default_appearance is not None:
        parts.append(f"/DA ({field.default_appearance})")
    if field.value is not None:
        parts.append(f"/V {field.value}")
    if field.entries:
        parts.append(field.entries.format(old_appearance=old_appearance))
    parts.append(">>")
    return " ".join(parts).encode()


def label(text: str, text_matrix: str) -> str:
    return f"BT /F1 9 Tf {text_matrix} Tm ({text}) Tj ET"


def main() -> None:
    # Object numbers: 1 catalog, 2 page tree, 3 to 5 pages, 6 to 8 contents, 9 font,
    # 10 interactive form, 11 optional content group, 12 old appearance, 13 and up widgets.
    pages = {0: 3, 90: 4, 270: 5}
    contents = {0: 6, 90: 7, 270: 8}
    font, acro_form, optional_content_group, old_appearance = 9, 10, 11, 12
    objects: dict[int, bytes] = {}
    annotations: dict[int, list[int]] = {rotation: [] for rotation in pages}
    labels: dict[int, list[str]] = {rotation: [] for rotation in pages}
    number = 13

    for index, field in enumerate(FIRST_PAGE_FIELDS):
        bottom = 740 - index * 38
        objects[number] = widget(field, (330, bottom, 530, bottom + 30), pages[0], old_appearance)
        annotations[0].append(number)
        labels[0].append(label(f"{field.name}: {field.label}", f"1 0 0 1 40 {bottom + 11}"))
        number += 1
    for rotation, field in ROTATED_PAGE_FIELDS.items():
        # Seen by the reader, the field is 200 points wide and 30 points high.
        objects[number] = widget(field, (300, 320, 330, 520), pages[rotation], old_appearance)
        annotations[rotation].append(number)
        # Rotate the label against the page, so that it reads upright as well.
        text_matrix = "0 1 -1 0 280 320" if rotation == 90 else "0 -1 1 0 350 520"
        labels[rotation].append(label(f"{field.name}: {field.label}", text_matrix))
        number += 1
    widgets = [n for rotation in pages for n in annotations[rotation]]

    objects[1] = (
        b"<< /Type /Catalog /Pages 2 0 R"
        + f" /AcroForm {acro_form} 0 R".encode()
        + f" /OCProperties << /OCGs [{optional_content_group} 0 R] /D << /ON [{optional_content_group} 0 R] >> >>".encode()
        + b" >>"
    )
    objects[2] = f"<< /Type /Pages /Kids [{pages[0]} 0 R {pages[90]} 0 R {pages[270]} 0 R] /Count 3 >>".encode()
    for rotation, page in pages.items():
        objects[page] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] /Rotate {rotation}"
            f" /Resources << /Font << /F1 {font} 0 R >> >> /Contents {contents[rotation]} 0 R"
            f" /Annots [{' '.join(f'{n} 0 R' for n in annotations[rotation])}] >>"
        ).encode()
        objects[contents[rotation]] = stream("", "\n".join([*labels[rotation], ""]).encode())
    objects[font] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    objects[acro_form] = (
        f"<< /Fields [{' '.join(f'{n} 0 R' for n in widgets)}] /NeedAppearances true"
        f" /DA (/Helv 7 Tf 0.5 g) /DR << /Font << /Helv {font} 0 R >> >> >>"
    ).encode()
    objects[optional_content_group] = b"<< /Type /OCG /Name (Fields) >>"
    objects[old_appearance] = stream(
        "/Type /XObject /Subtype /Form /BBox [0 0 10 10] /Filter /FlateDecode"
        f" /Resources << /Font << /Helv {font} 0 R >> >> /OC {optional_content_group} 0 R",
        zlib.compress(b"BT /Helv 12 Tf 0 0 Td (Old) Tj ET", 9),
    )

    out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for object_number in sorted(objects):
        offsets[object_number] = len(out)
        out += f"{object_number} 0 obj\n".encode() + objects[object_number] + b"\nendobj\n"

    count = max(objects) + 1
    xref_position = len(out)
    out += f"xref\n0 {count}\n".encode()
    out += b"0000000000 65535 f \n"
    for object_number in range(1, count):
        out += f"{offsets[object_number]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF\n".encode()

    with open(OUTPUT, "wb") as f:
        f.write(out)


if __name__ == "__main__":
    main()
