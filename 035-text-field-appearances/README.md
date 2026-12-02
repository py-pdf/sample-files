# Text and choice fields without appearance streams

`text-field-appearances.pdf` is a form of three pages with 21 text and choice
fields. No field has an appearance stream except `old_appearance`, and
`/NeedAppearances` is true, so a viewer has to create the appearances. Each
field shows one entry that decides how its appearance looks (ISO 32000-2:2020,
12.7.4.3), and a label next to it names that entry:

* the flags Comb (with `/MaxLen`), Multiline and Combo, and the alignment `/Q`;
* the default appearance `/DA`: a red font, a `/DA` without a `Tf` operator, a
  field without `/DA` that uses the `/DA` of the interactive form, and fields
  without `/DA` and without a value;
* the border style `/BS` (with `/W 3` and `/S /B`, and empty) and the border and
  background colors of `/MK`;
* list boxes with one selected option, and with two (with the flag
  MultiSelect), without a value and without `/Opt`, and a combo box;
* an old, compressed appearance stream with another `/BBox` and an `/OC` entry,
  which a generated appearance replaces;
* fields with `/MK /R 90` and `270` on pages with the same `/Rotate`, laid out
  as viewers write them, so that the text reads upright.

All fields are 200 by 30 points as seen by the reader, and every field is its
own widget annotation.

The file is PDF 1.7, because PDF 2.0 requires an appearance stream for every
widget annotation and deprecates `/NeedAppearances`.

## Validation

| Tool           | Version | Result    |
|----------------|---------|-----------|
| `qpdf --check` | 11.9.0  | No errors |
| veraPDF Arlington checker, profile `arlington1.7` | 1.30.4 | 8,290 rules pass. Two fail: `/DA` is required in the fields `form_da`, `empty_text`, `empty_list_box` and `empty_list_box_without_options`. They inherit the `/DA` of the interactive form, which ISO 32000-2, 12.7.3 (Table 224) makes the default for all variable text fields; the checker does not look there. |
| Firefox (PDF.js) | 161.0 | Shows every field as its label says, except that `border_style` and `border_color` have no border. |
| MuPDF (`mutool draw`) | 1.23.10 | Shows every field as its label says, except that the list boxes show no selection and `old_appearance` keeps the old appearance. |
| Poppler (`pdftoppm`) | 24.02.0 | Shows every field as its label says, except that `border_color` has no border and `da_without_tf` uses the `/DA` of the interactive form. Warns: "Missing 'Tf' operator in field's DA string". |
| Ghostscript | 10.02.1 | Does not show `right` and `list_box`, does not space the comb field, shows only the selected option of `list_box_with_one_selection`, keeps the old appearance of `old_appearance`, and draws the text of the rotated fields sideways. With `-dPDFSTOPONERROR`, it stops with `/typecheck` at the array `/V` of `list_box`. |

The list boxes are 30 points high, so viewers show only their first two
options.

## Create the file

```
python create_text_field_appearances_pdf.py
```

The script needs no package besides Python 3.9 or later, and creates the same
file every time.
