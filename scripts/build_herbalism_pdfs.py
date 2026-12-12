"""Build the five editable Herbalism & Fungi lessons as separate, checked PDFs.

Install scripts/requirements-pdf.txt in a virtual environment first.
Each source has seven teaching sections followed by a references section.
"""
import html
import json
import re
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / 'lessons/herbalism-and-fungi-fundamentals'
GREEN = colors.HexColor('#294c3b')
INK = colors.HexColor('#26332c')
MUTED = colors.HexColor('#59685d')
GOLD = colors.HexColor('#a77746')
BODY = ParagraphStyle('Body', fontName='Times-Roman', fontSize=12.2, leading=17.5,
                      textColor=INK, spaceAfter=10, alignment=TA_LEFT)
HEADING = ParagraphStyle('Heading', fontName='Helvetica-Bold', fontSize=18,
                         leading=22, textColor=GREEN, spaceAfter=17)
SUB = ParagraphStyle('Subheading', fontName='Helvetica-Bold', fontSize=11,
                     leading=15, textColor=GREEN, spaceBefore=6, spaceAfter=8)
SMALL = ParagraphStyle('Small', parent=BODY, fontName='Helvetica', fontSize=9,
                       leading=13, textColor=MUTED, spaceAfter=10)
TITLE = ParagraphStyle('Title', parent=HEADING, fontName='Times-Bold',
                       fontSize=30, leading=35, spaceAfter=21)
REF = ParagraphStyle('Reference', parent=BODY, fontSize=10, leading=14,
                     textColor=GREEN, spaceAfter=13)


def inline(text):
    out = []
    cursor = 0
    for link in re.finditer(r'\[([^\]]+)\]\((https://[^\s)]+)\)', text):
        out.append(html.escape(text[cursor:link.start()]))
        out.append('<link href="' + html.escape(link[2], quote=True) +
                   '" color="#294c3b"><u>' + html.escape(link[1]) + '</u></link>')
        cursor = link.end()
    out.append(html.escape(text[cursor:]))
    return ''.join(out)


def blocks(text):
    result = []
    for block in re.split(r'\n\s*\n', text.strip()):
        if block.startswith('### '):
            result.append(Paragraph(inline(block[4:]), SUB))
        elif block.startswith('- '):
            for line in block.splitlines():
                assert line.startswith('- '), 'Unsupported mixed list block'
                result.append(Paragraph('• ' + inline(line[2:]),
                                        REF if '](' in line else BODY))
        else:
            result.append(Paragraph(inline(block.replace('\n', ' ')), BODY))
    return result


def furniture(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor('#ccd5cb'))
    canvas.line(54, 743, 558, 743)
    canvas.setFont('Helvetica-Bold', 8)
    canvas.setFillColor(GREEN)
    canvas.drawString(54, 755, 'TRIPPLE B FARMS  /  FARM LEARNING')
    canvas.setFont('Helvetica', 8)
    canvas.drawRightString(558, 755, 'HERBALISM & FUNGI FUNDAMENTALS')
    canvas.line(54, 46, 558, 46)
    canvas.setFillColor(MUTED)
    canvas.setFont('Helvetica', 8)
    canvas.drawString(54, 32, 'Raber Township, Michigan  |  Beginner independent study')
    canvas.drawRightString(558, 32, f'Lesson {doc.lesson_number:02}  /  {doc.page:02}')
    canvas.restoreState()


def build():
    catalog = []
    for number, path in enumerate(sorted((COURSE / 'sources').glob('lesson-*.md')), 1):
        source = path.read_text()
        title = source.splitlines()[0].removeprefix('# ')
        sections = []
        for section in re.split(r'^## ', source, flags=re.M)[1:]:
            heading, body = section.split('\n', 1)
            sections.append((heading.strip(), body.strip()))
        assert len(sections) == 8
        assert all(len(body.split()) >= 260 for _, body in sections[:7])
        filename = f'part-{number:02}-' + re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-') + '.pdf'
        output = COURSE / 'downloads' / filename
        doc = SimpleDocTemplate(str(output), pagesize=(612, 792), rightMargin=54,
                                leftMargin=54, topMargin=68, bottomMargin=65,
                                title=title + ' — Herbalism & Fungi Fundamentals',
                                author='Tripple B Farms', subject='Beginner lessons for Michigan’s Upper Peninsula')
        doc.lesson_number = number
        story = [Spacer(1, 24), Paragraph(f'LESSON {number:02}', SUB),
                 Paragraph(title, TITLE),
                 Paragraph('Herbalism &amp; Fungi Fundamentals', HEADING),
                 Paragraph('Practical foundations for a beginner in Michigan’s Upper Peninsula.', BODY),
                 Paragraph('Seven teaching pages, practical exercises, review answers, and linked sources. '
                           'Use a notebook as you work; no unfamiliar supplement use or wild-mushroom tasting is required.', BODY),
                 Spacer(1, 12), Paragraph('In this lesson', SUB)]
        for index, (heading, _) in enumerate(sections[:7], 2):
            story.append(Paragraph(f'Page {index}  ·  {inline(heading)}', SMALL))
        story += [Spacer(1, 10), Paragraph('Edition: December 2026. Original educational material prepared with AI assistance; '
                                          'source-checked for this edition. Not a clinical review, professional credential, '
                                          'or edible-mushroom identification guide. Local planning examples are illustrative.', SMALL)]
        for heading, body in sections:
            story += [PageBreak(), Paragraph(inline(heading), HEADING)] + blocks(body)
        doc.build(story, onFirstPage=furniture, onLaterPages=furniture)
        reader = PdfReader(output)
        assert len(reader.pages) == 9, (filename, len(reader.pages), 'Expected cover + 7 teaching + references')
        for page in reader.pages[1:8]:
            assert len(page.extract_text().split()) >= 270, (filename, 'Sparse teaching page')
        assert any('/Annots' in page for page in reader.pages), 'Expected clickable source links'
        catalog.append({'number': number, 'title': title, 'file': output.relative_to(ROOT).as_posix(),
                        'source': path.relative_to(ROOT).as_posix(), 'pages': 9,
                        'words': len(source.split())})
        print(f'{filename}: 9 pages, {len(source.split())} source words')
    assert len(catalog) == 5
    (COURSE / 'build-manifest.json').write_text(json.dumps(catalog, indent=2) + '\n')


if __name__ == '__main__':
    build()
