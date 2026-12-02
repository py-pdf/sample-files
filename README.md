# PDF Sample Files

This repository provides files for testing software that reads / parses
PDF files.

The `files.json` file contains a list of those PDF files with their metadata.

## Licenses

Every PDF in this repository is under the Creative Commons
Attribution-ShareAlike License (CC-BY-SA-4.0).


## Contributions

Please contribute files to fill this repository! Just create a PR with a
PDF file created by you.

### Validation

A PDF that is written by hand or by a script of its own, and not by a typical
generator such as pdfTeX or a word processor, needs a `README.md` in its
directory with a `Validation` section. That section is a table with one tool
per row: the tool, its version, and what it reports or shows.

A tool can be a validator, for example:

* `qpdf --check`, which checks the syntax and the cross-reference table;
* veraPDF's checker for the [Arlington PDF Model](https://github.com/pdf-association/arlington-pdf-model),
  which checks every object against the PDF specification of the version in
  the header;
* veraPDF's PDF/A or PDF/UA checks, for a file that claims to conform to them.

A tool can also be a viewer, for example the PDF viewer of Chrome or Firefox,
MuPDF, Poppler or Ghostscript. Its row says whether it shows what you expect,
and where it does not.

For example:

| Tool                                              | Version | Result                               |
|---------------------------------------------------|---------|--------------------------------------|
| `qpdf --check`                                    | 11.9.0  | No errors                            |
| veraPDF Arlington checker, profile `arlington1.7` | 1.30.4  | All rules pass                       |
| Firefox (PDF.js)                                  | 161.0   | Shows the picture as described above |
