# -*- coding: utf-8 -*-
"""Mise en page du rapport PFE. N'écrit ni données, ni checkpoints, ni configurations."""

from __future__ import annotations

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor


def _cassable(texte: str) -> str:
    """Autorise la coupure des chemins longs pour éviter les grandes blancs de justification."""
    return texte.replace("/", "/\u200b").replace("\\", "\\\u200b").replace("_", "_\u200b")


NAVY = RGBColor(0x1B, 0x3A, 0x4B)
ACCENT = RGBColor(0x2C, 0x5F, 0x2D)
WARN = RGBColor(0x7A, 0x3E, 0x00)
MUTED = RGBColor(0x33, 0x33, 0x33)


def _shade(cell, hex_color: str) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _nil_table_borders(table) -> None:
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    if tbl_pr is None:
        tbl_pr = OxmlElement("w:tblPr")
        tbl.insert(0, tbl_pr)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)


def _borders(cell, color: str = "1B3A4B", sz: str = "8") -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), sz)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        tc_borders.append(element)
    tc_pr.append(tc_borders)


def _set_run_font(run, name: str, size_pt: float, bold: bool = False, italic: bool = False, color=None) -> None:
    run.bold = bold
    run.italic = italic
    run.font.name = name
    run.font.size = Pt(size_pt)
    if color is not None:
        run.font.color.rgb = color
    r = run._element
    r_pr = r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        r_fonts.set(qn(attr), name)


def _paragraph_format(paragraph, before=6, after=6, line=1.15, align="justify", first_line=None) -> None:
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line
    align_map = {
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }
    paragraph.alignment = align_map[align]
    if first_line is not None:
        fmt.first_line_indent = Cm(first_line)


def _add_field(paragraph, instruction: str) -> None:
    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)
    run_instr = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    run_instr._r.append(instr)
    run_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)
    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def _update_fields_on_open(document: Document) -> None:
    settings = document.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


class Rapport:
    def __init__(self) -> None:
        self.doc = Document()
        self.figures: list[dict] = []
        self.tables: list[dict] = []
        self.equations: list[dict] = []
        self._setup()

    def _setup(self) -> None:
        section = self.doc.sections[0]
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.left_margin = Mm(25)
        section.right_margin = Mm(22)
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        section.header_distance = Mm(8)
        section.footer_distance = Mm(8)
        section.different_first_page_header_footer = True

        normal = self.doc.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(12)
        normal.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
        normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        pf = normal.paragraph_format
        pf.space_after = Pt(6)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.15

        for style_name, size, before, after, color in (
            ("Heading 1", 16, 16, 8, NAVY),
            ("Heading 2", 13, 12, 6, NAVY),
            ("Heading 3", 12, 10, 4, ACCENT),
        ):
            style = self.doc.styles[style_name]
            style.font.name = "Times New Roman"
            style.font.size = Pt(size)
            style.font.bold = True
            style.font.color.rgb = color
            style.font.italic = False
            style.paragraph_format.space_before = Pt(before)
            style.paragraph_format.space_after = Pt(after)
            style.paragraph_format.line_spacing = 1.08
            style.paragraph_format.keep_with_next = True

        header = section.header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = hp.add_run("MedRestore Gen  ·  Rapport de projet de fin d'études  ·  15 décembre 2026")
        _set_run_font(run, "Times New Roman", 9, italic=True, color=NAVY)

        footer = section.footer
        footer.is_linked_to_previous = False
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        left = fp.add_run("Débruitage TDM simulé par diffusion conditionnelle  ·  page ")
        _set_run_font(left, "Times New Roman", 9, color=MUTED)
        _add_field(fp, " PAGE ")
        for run in fp.runs:
            if run.font.size is None:
                _set_run_font(run, "Times New Roman", 9, color=MUTED)

        _update_fields_on_open(self.doc)

    def h(self, level: int, text: str) -> None:
        self.doc.add_heading(text, level=level)

    def p(self, text: str, *, indent: bool = True, align: str = "justify", size: float = 12, italic: bool = False, bold: bool = False, before: int = 2, after: int = 6) -> None:
        paragraph = self.doc.add_paragraph()
        _paragraph_format(paragraph, before=before, after=after, align=align, first_line=0.75 if indent else None)
        run = paragraph.add_run(_cassable(text))
        _set_run_font(run, "Times New Roman", size, bold=bold, italic=italic)

    def bullets(self, items: list[str]) -> None:
        for item in items:
            paragraph = self.doc.add_paragraph(style="List Bullet")
            _paragraph_format(paragraph, before=1, after=2, align="justify", first_line=None)
            run = paragraph.add_run(_cassable(item))
            _set_run_font(run, "Times New Roman", 12)

    def eq(self, numero: str, texte: str, lecture: str | None = None) -> None:
        self.equations.append({"numero": numero, "texte": texte})
        table = self.doc.add_table(rows=1, cols=2)
        table.autofit = True
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        _nil_table_borders(table)
        left, right = table.rows[0].cells
        left.text = ""
        right.text = ""
        lp = left.paragraphs[0]
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = lp.add_run(texte)
        _set_run_font(run, "Cambria Math", 12, italic=True)
        rp = right.paragraphs[0]
        rp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rrun = rp.add_run(f"({numero})")
        _set_run_font(rrun, "Times New Roman", 12)
        right.width = Cm(1.6)
        if lecture:
            self.p(lecture, indent=False, size=11, italic=True, before=2, after=8)

    def fig(self, numero: str, titre: str, description: str, legende: str, source: str, partie: str) -> None:
        self.figures.append(
            {
                "numero": numero,
                "titre": titre,
                "description": description,
                "legende": legende,
                "source": source,
                "partie": partie,
            }
        )
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.text = ""
        _shade(cell, "F4F7F8")
        _borders(cell, "1B3A4B", "12")
        lines = [
            (f"EMPLACEMENT DE FIGURE  {numero}", True, 11, NAVY),
            (titre, True, 12, RGBColor(0x11, 0x11, 0x11)),
            ("", False, 11, MUTED),
            ("Ce cadre est vide. Aucune image n'a été inventée pour le remplir.", False, 11, WARN),
            ("", False, 10, MUTED),
            ("Contenu à insérer. " + description, False, 11, MUTED),
            ("", False, 10, MUTED),
            ("Source connue. " + source, False, 10, NAVY),
        ]
        first = True
        for text, bold, size, color in lines:
            paragraph = cell.paragraphs[0] if first else cell.add_paragraph()
            first = False
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_before = Pt(2)
            paragraph.paragraph_format.space_after = Pt(2)
            run = paragraph.add_run(_cassable(text) if text else " ")
            _set_run_font(run, "Times New Roman", size, bold=bold, color=color)
        caption = self.doc.add_paragraph()
        _paragraph_format(caption, before=4, after=2, align="center", first_line=None)
        cap = caption.add_run(f"Figure {numero}. {titre}")
        _set_run_font(cap, "Times New Roman", 10, bold=True)
        legend = self.doc.add_paragraph()
        _paragraph_format(legend, before=0, after=10, align="justify", first_line=None)
        leg = legend.add_run(_cassable("Légende provisoire. " + legende))
        _set_run_font(leg, "Times New Roman", 10, italic=True, color=MUTED)

    def table(self, numero: str, titre: str, headers: list[str], rows: list[list[str]], note: str | None = None) -> None:
        self.tables.append({"numero": numero, "titre": titre, "headers": headers, "rows": rows, "note": note or ""})
        intro = self.doc.add_paragraph()
        _paragraph_format(intro, before=8, after=3, align="center", first_line=None)
        run = intro.add_run(f"Tableau {numero}. {titre}")
        _set_run_font(run, "Times New Roman", 10, bold=True)
        table = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        for j, header in enumerate(headers):
            cell = table.rows[0].cells[j]
            cell.text = ""
            _shade(cell, "1B3A4B")
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = paragraph.add_run(header)
            _set_run_font(rr, "Times New Roman", 9, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = table.rows[i + 1].cells[j]
                cell.text = ""
                if i % 2 == 1:
                    _shade(cell, "F4F7F8")
                paragraph = cell.paragraphs[0]
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT
                rr = paragraph.add_run(_cassable(value))
                _set_run_font(rr, "Times New Roman", 8, bold=(value.startswith("**")))
                if value.startswith("**"):
                    rr.text = value.strip("*")
                    rr.bold = True
        if note:
            np_ = self.doc.add_paragraph()
            _paragraph_format(np_, before=2, after=8, align="justify", first_line=None)
            nr = np_.add_run(_cassable(note))
            _set_run_font(nr, "Times New Roman", 9, italic=True, color=MUTED)

    def encadre(self, titre: str, texte: str, fill: str = "FFF6E8") -> None:
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.text = ""
        _shade(cell, fill)
        _borders(cell, "8A5A00", "10")
        p1 = cell.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = p1.add_run(titre)
        _set_run_font(r1, "Times New Roman", 11, bold=True, color=WARN)
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r2 = p2.add_run(_cassable(texte))
        _set_run_font(r2, "Times New Roman", 11)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(6)

    def page_break(self) -> None:
        self.doc.add_page_break()

    def save(self, path: str) -> None:
        self.doc.save(path)
