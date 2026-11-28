"""Build the downloadable resume from site content.

Requires: python3 -m pip install reportlab
Uses DejaVu Sans for searchable Cyrillic text. Set RESUME_FONT_DIR if needed.
Run from the repository root: python3 scripts/build_resume.py
"""
from pathlib import Path
from html import escape, unescape
import os
import re
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether

ROOT = Path(__file__).resolve().parents[1]
FONT = Path(os.environ.get('RESUME_FONT_DIR', '/usr/share/fonts/truetype/dejavu'))
for face, filename in [('DejaVu', 'DejaVuSans.ttf'), ('DejaVu-Bold', 'DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(face, str(FONT / filename)))
pdfmetrics.registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle('NameRu', fontName='DejaVu-Bold', fontSize=21, leading=28, textColor=colors.HexColor('#5a4a9e'), spaceAfter=12))
styles.add(ParagraphStyle('HeadingRu', fontName='DejaVu-Bold', fontSize=13, leading=18, textColor=colors.HexColor('#5a4a9e'), spaceBefore=13, spaceAfter=8))
styles.add(ParagraphStyle('BodyRu', fontName='DejaVu', fontSize=9, leading=14, alignment=TA_LEFT, spaceAfter=7))
styles.add(ParagraphStyle('SmallRu', parent=styles['BodyRu'], fontSize=8, leading=12, textColor=colors.HexColor('#6b6580')))

def clean(text):
    return unescape(re.sub('<[^>]*>', '', text)).replace('📍', '').strip()

def extract_cards(filename):
    text = (ROOT / filename).read_text()
    result = []
    for card in re.findall(r'<article class="card">.*?</article>', text, re.S):
        title = clean(re.search(r'<h3[^>]*>(.*?)</h3>', card, re.S)[1])
        meta = clean(re.search(r'<p class="card__meta">(.*?)</p>', card, re.S)[1])
        desc = re.search(r'<p class="card__desc">(.*?)</p>', card, re.S)
        result.append((title, meta, clean(desc[1]) if desc else ''))
    return result

def para(text, style='BodyRu'):
    return Paragraph(escape(text), styles[style])

def item(title, meta, desc):
    return KeepTogether([
        Paragraph('<b>' + escape(title) + '</b>', styles['BodyRu']),
        para(meta, 'SmallRu'), para(desc), Spacer(1, 3)
    ])

output = ROOT / 'assets/documents/roman-bugaenko-resume.pdf'
output.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(output), pagesize=A4, rightMargin=42, leftMargin=42, topMargin=35, bottomMargin=40,
                        title='Резюме — Бугаенко Роман Сергеевич', author='Бугаенко Роман Сергеевич')
story = [para('Бугаенко Роман Сергеевич', 'NameRu'),
         para('Курск · Урбанистика · Медиа · Картография · Волонтёрство'),
         Paragraph('Рабочая почта: <link href="mailto:bugromka@vk.com" color="#5a4a9e">bugromka@vk.com</link><br/>'
                   'ВКонтакте: <link href="https://vk.ru/bugromka_pc" color="#5a4a9e">vk.ru/bugromka_pc</link><br/>'
                   'Сайт: <link href="https://bugromka.github.io/personal-site/" color="#5a4a9e">bugromka.github.io/personal-site</link>', styles['BodyRu']),
         para('Ключевой опыт', 'HeadingRu')]
activity = extract_cards('activity.html')
for prefix in ['МХ «КРЯК»', 'Медиашкола', 'Народная карта', 'Мгновения', 'Совет блогеров', 'ММОСО', 'Курский тыл']:
    selected = next(card for card in activity if card[0].startswith(prefix))
    story.append(item(*selected))
story += [para('IT и тестирование', 'HeadingRu')]
for title, meta, desc in activity:
    if title in ['Эксперты ВКонтакте', 'VK Testers', 'VK Crowd']:
        story.append(para(f'{title} · {meta} · {desc}'))
story += [PageBreak(), para('Образование и навыки', 'NameRu')]
for card in extract_cards('education.html'):
    story.append(item(*card))
story.append(para('Самообразование и навыки', 'HeadingRu'))
education = (ROOT / 'education.html').read_text()
skills = re.search(r'<section class="content-panel skills">(.*?)</section>', education, re.S)[1]
for skill in re.findall(r'<li>(.*?)</li>', skills, re.S):
    story.append(para('• ' + clean(skill)))
story += [para('Дополнительная деятельность', 'HeadingRu'),
          para('Волонтёрство и активизм: ЯПомогу, «От сердца к сердцу», первичные отделения Движения Первых. Подробная история проектов и ссылки — на сайте.')]

def footer(canvas, document):
    canvas.setFont('DejaVu', 8)
    canvas.setFillColor(colors.HexColor('#6b6580'))
    canvas.drawString(42, 23, 'Бугаенко Роман Сергеевич · Резюме · 2026')
    canvas.drawRightString(A4[0] - 42, 23, str(document.page))

doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(output.relative_to(ROOT))
