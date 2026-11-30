"""
Create a PDF file showing the same image twice: once as a FlateDecode
stream and once as a BrotliDecode stream, both filtered with PNG
predictors (/Predictor 15, ISO 32000-2:2020, 7.4.4.3).

Both images are divided into five bands of 50 rows, one for each of the
PNG filters None, Sub, Up, Average and Paeth. If a PDF processor applies
the predictor parameters to the Brotli stream the same way it does to the
Flate stream, both images look the same. A processor that decompresses
Brotli but ignores the DecodeParms shows stripes and smears on the right
image, starting in the band of the filter it skipped.

The file is written without any PDF library, so that every object is
under control. The font is the standard font Helvetica, which is not
embedded.

Usage: python create_brotli_predictors_pdf.py
"""

from __future__ import annotations

import zlib

import brotli

OUTPUT = "brotli-predictors.pdf"

WIDTH = 256
HEIGHT = 250
BAND_HEIGHT = 50
BANDS = ("None", "Sub", "Up", "Average", "Paeth")

PAGE_WIDTH = 680
PAGE_HEIGHT = 420
IMAGE_BOTTOM = 60
REFERENCE_LEFT = 40
CANDIDATE_LEFT = 344


def pixel(x: int, y: int) -> tuple[int, int, int]:
    """A pattern with sharp edges in every direction, so that each PNG filter has work to do."""
    red = x
    green = 255 - y * 255 // (HEIGHT - 1)
    distance = ((x - WIDTH // 2) ** 2 + (y - HEIGHT // 2) ** 2) ** 0.5
    blue = 255 if int(distance) // 12 % 2 == 0 else 0
    return red, green, blue


def image_rows() -> list[bytes]:
    return [
        bytes(value for x in range(WIDTH) for value in pixel(x, y))
        for y in range(HEIGHT)
    ]


def paeth(left: int, up: int, up_left: int) -> int:
    p = left + up - up_left
    nearest = min(
        ((p - left) ** 2, left),
        ((p - up) ** 2, up),
        ((p - up_left) ** 2, up_left),
    )[1]
    return nearest


def filter_row(filter_type: int, row: bytes, previous: bytes) -> bytes:
    """Apply a PNG filter to a row, as described in section 9 of the PNG specification."""
    filtered = bytearray([filter_type])
    for i, value in enumerate(row):
        left = row[i - 3] if i >= 3 else 0
        up = previous[i]
        up_left = previous[i - 3] if i >= 3 else 0
        if filter_type == 0:  # None
            result = value
        elif filter_type == 1:  # Sub
            result = (value - left) & 0xFF
        elif filter_type == 2:  # Up
            result = (value - up) & 0xFF
        elif filter_type == 3:  # Average
            result = (value - (left + up) // 2) & 0xFF
        elif filter_type == 4:  # Paeth
            result = (value - paeth(left, up, up_left)) & 0xFF
        filtered.append(result)
    return bytes(filtered)


def filtered_image() -> bytes:
    """Filter every row with the PNG filter of its band, each row prefixed with its filter byte."""
    previous = bytes(WIDTH * 3)
    chunks = []
    for y, row in enumerate(image_rows()):
        band = y // BAND_HEIGHT
        chunks.append(filter_row(band, row, previous))
        previous = row
    return b"".join(chunks)


def image_xobject(data: bytes, filter_name: str) -> bytes:
    return b"\n".join(
        [
            b"<< /Type /XObject /Subtype /Image",
            b"   /Width 256 /Height 250 /ColorSpace /DeviceRGB /BitsPerComponent 8",
            f"   /Filter /{filter_name}".encode(),
            b"   /DecodeParms << /Predictor 15 /Colors 3 /BitsPerComponent 8 /Columns 256 >>",
            f"   /Length {len(data)} >>".encode(),
            b"stream",
            data,
            b"endstream",
        ]
    )


def content_stream() -> bytes:
    return "\n".join(
        [
            "BT /F1 11 Tf 40 40 Td (left: FlateDecode, right: BrotliDecode; both use PNG predictors) Tj ET",
            f"q 256 0 0 250 {REFERENCE_LEFT} {IMAGE_BOTTOM} cm /Reference Do Q",
            f"q 256 0 0 250 {CANDIDATE_LEFT} {IMAGE_BOTTOM} cm /Candidate Do Q",
            "",
        ]
    ).encode()


def main() -> None:
    candidates = filtered_image()
    reference = zlib.compress(candidates, 9)
    candidate = brotli.compress(candidates, quality=11)

    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"\n".join(
            [
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 680 420]",
                b"   /Resources << /Font << /F1 4 0 R >>",
                b"                /XObject << /Reference 5 0 R /Candidate 6 0 R >> >>",
                b"   /Contents 7 0 R >>",
            ]
        ),
        4: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        5: image_xobject(reference, "FlateDecode"),
        6: image_xobject(candidate, "BrotliDecode"),
    }
    contents = content_stream()
    objects[7] = (
        f"<< /Length {len(contents)} >>\nstream\n".encode() + contents + b"\nendstream"
    )

    out = bytearray(b"%PDF-2.0\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for number in sorted(objects):
        offsets[number] = len(out)
        out += f"{number} 0 obj\n".encode() + objects[number] + b"\nendobj\n"

    count = len(objects) + 1
    xref_position = len(out)
    out += f"xref\n0 {count}\n".encode()
    out += b"0000000000 65535 f \n"
    for number in sorted(objects):
        out += f"{offsets[number]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF\n".encode()

    with open(OUTPUT, "wb") as file:
        file.write(out)
    print(f"wrote {OUTPUT}: {len(out)} bytes")


if __name__ == "__main__":
    main()
