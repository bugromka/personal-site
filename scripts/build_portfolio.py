"""Render the static portfolio from the reviewed manifest (standard library only).
Run: python3 scripts/build_portfolio.py
Originals and previews are intentionally not regenerated or altered.
"""
from collections import Counter
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'assets/documents/portfolio/catalog.json'
INTRO = 'Здесь собраны мои дипломы, грамоты, благодарственные письма и сертификаты. Это признание работы в медиа, урбанистике и IT. 🏆'
LABELS = {
    'media': 'Медиа и творчество',
    'urban-volunteering': 'Урбанистика и волонтёрство',
    'it': 'IT и цифровая грамотность',
    'olympiads': 'Олимпиады',
    'learning': 'Обучение и марафоны',
}


def render():
    entries = json.loads(DATA.read_text())
    groups = json.loads((DATA.parent / 'groups.json').read_text())
    counts = Counter(x['category'] for x in entries)
    buttons = ''.join(
        f'<button type="button" data-filter="{key}" aria-pressed="{str(key == "all").lower()}">{label} <span>{count}</span></button>'
        for key, label, count in [('all', 'Все', len(entries))] + [(k, v, counts[k]) for k, v in LABELS.items()]
    )
    cards = {}
    for entry in entries:
        e = {k: escape(v) for k, v in entry.items() if isinstance(v, str)}
        documents = entry['documents']
        links = []
        for doc in documents:
            label = 'Открыть оригинал ↗' if len(documents) == 1 else doc['filename']
            size = (ROOT / doc['path']).stat().st_size
            size_label = f'{size / 1024 / 1024:.1f} МБ' if size >= 1024 * 1024 else f'{max(1, round(size / 1024))} КБ'
            ext = Path(doc['path']).suffix[1:].upper()
            links.append(f'<li><a href="{doc["path"]}" target="_blank" rel="noopener noreferrer">{escape(label)}</a> <span class="portfolio-card__file">{ext} · {size_label}</span></li>')
        preview = documents[0]
        cards[entry['id']] = f'''<article class="portfolio-card" id="{e['id']}" data-category="{e['category']}">
              <a class="portfolio-card__preview" href="{preview['path']}" target="_blank" rel="noopener noreferrer" aria-label="{escape('Открыть документ: ' + entry['title'], quote=True)}">
                <img src="{preview['preview']}" alt="Превью: {e['title']}" width="650" height="850" loading="lazy" decoding="async" />
              </a>
              <div class="portfolio-card__body">
                <p class="portfolio-card__meta">{e['year']} · {e['organizer']}</p>
                <h3>{e['title']}</h3>
                <p class="portfolio-card__scope">{e['scope']}</p>
                <p class="portfolio-card__description">{e['description']}</p>
                <ul class="portfolio-card__documents">{''.join(links)}</ul>
              </div>
            </article>'''
    sections = []
    for group in groups:
        members = [entry for entry in entries if entry['group'] == group['id']]
        assert members and all(entry['category'] == group['category'] for entry in members)
        heading_id = 'group-' + group['id']
        sections.append(
            f'<section class="portfolio-group" data-category="{group["category"]}" aria-labelledby="{heading_id}">'
            f'<h2 id="{heading_id}">{escape(group["title"])}</h2>'
            f'<div class="portfolio-grid">{chr(10).join(cards[entry["id"]] for entry in members)}</div></section>'
        )
    # Reuse the site's shared shell, including its navigation, footer and metadata.
    template = (ROOT / 'education.html').read_text()
    template = template.replace('Учебные заведения, курсы и программы Романа Бугаенко.', 'Дипломы, грамоты, благодарности и сертификаты Романа Бугаенко: медиа, урбанистика и IT.')
    template = template.replace('Образование —', 'Портфолио —')
    template = template.replace('https://bugromka.github.io/personal-site/education.html', 'https://bugromka.github.io/personal-site/portfolio.html')
    template = template.replace('href="education.html" aria-current="page"', 'href="education.html"')
    template = template.replace('href="portfolio.html"', 'href="portfolio.html" aria-current="page"')
    start, rest = template.split('    <main id="main">', 1)
    _, end = rest.split('    </main>', 1)
    main = f'''    <main id="main">
      <section class="section" id="portfolio">
        <div class="container">
          <h1 class="section__title">Портфолио<span class="page-name">Бугаенко Роман Сергеевич</span></h1>
          <p class="section__subtitle">{INTRO}</p>
          <p class="portfolio-note">Личные документы, работы в соавторстве и коллективные достижения отмечены отдельно. Материалы сгруппированы по названию олимпиады, конкурса или сфере деятельности. Внутри каждой группы — по годам. Год без подтверждения не указан.</p>
          <div class="portfolio-filters" role="group" aria-label="Сферы деятельности" hidden>{buttons}</div>
          <p class="portfolio-count" role="status" aria-live="polite">Карточек: {len(entries)} · документов: {sum(len(x['documents']) for x in entries)}</p>
          <noscript><p>Все документы доступны ниже. Для фильтрации по категориям включите JavaScript.</p></noscript>
          <div class="portfolio-groups">
            {chr(10).join(sections)}
          </div>
        </div>
      </section>
    </main>'''
    html = start + main + end
    html = html.replace('    <script src="assets/js/main.js"></script>', '    <script src="assets/js/main.js"></script>\n    <script src="assets/js/portfolio.js"></script>')
    (ROOT / 'portfolio.html').write_text(html)


if __name__ == '__main__':
    render()
