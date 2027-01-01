"""Dependency-free static-site checks: python3 -m unittest discover -s tests -v."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['index', 'about', 'activity', 'education', 'games', 'movies', 'portfolio']
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.stack = []
        self.errors = []
        self.feed(text)
        if self.stack:
            self.errors.append(f'Unclosed tags: {self.stack}')

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f'Unexpected closing tag: {tag}, stack: {self.stack}')
        else:
            self.stack.pop()

    def select(self, tag=None, **attrs):
        return [a for t, a in self.tags if (tag is None or t == tag)
                and all(a.get(k) == v for k, v in attrs.items())]


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = {k: (ROOT / f'{k}.html').read_text() for k in PAGES}
        cls.docs = {k: Document(v) for k, v in cls.text.items()}

    def test_balanced_html_and_unique_ids(self):
        for key, doc in self.docs.items():
            with self.subTest(page=key):
                self.assertEqual(doc.errors, [])
                ids = [a['id'] for _, a in doc.tags if 'id' in a]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertEqual(len(doc.select('h1')), 1)

    def test_shared_layout_and_metadata(self):
        for key, doc in self.docs.items():
            with self.subTest(page=key):
                self.assertEqual(len(doc.select('a', **{'aria-current': 'page'})), 1)
                for p in PAGES:
                    self.assertTrue(doc.select('a', href=f'{p}.html'))
                self.assertFalse(doc.select('span', **{'class': 'header__name'}))
                self.assertFalse(doc.select('a', href='index.html#contacts'))
                self.assertTrue(doc.select('button', **{'class': 'theme-toggle'}))
                self.assertTrue(doc.select('meta', property='og:image'))
                self.assertTrue(doc.select('link', rel='canonical'))
                self.assertIn('© Бугаенко Роман Сергеевич, 2026', self.text[key])
                self.assertIn('Использование материалов, размещённых на этом сайте, возможно только при обязательном указании автора и ссылки на источник.', ' '.join(self.text[key].split()))
                self.assertNotIn('Наверх ↑', self.text[key])

    def test_local_links_and_fragments(self):
        for key, doc in self.docs.items():
            for tag, attrs in doc.tags:
                for attr in ['href', 'src']:
                    value = attrs.get(attr)
                    if not value:
                        continue
                    url = urlsplit(value)
                    if url.scheme or url.netloc:
                        if tag == 'a' and attrs.get('target') == '_blank':
                            self.assertIn('noopener', attrs.get('rel', ''))
                        continue
                    path = ROOT / unquote(url.path) if url.path else ROOT / f'{key}.html'
                    with self.subTest(page=key, url=value):
                        self.assertTrue(path.is_file(), f'Missing {path}')
                        if url.fragment and path.suffix == '.html':
                            target = Document(path.read_text())
                            self.assertTrue(target.select(id=unquote(url.fragment)))

    def test_game_collection(self):
        doc = self.docs['games']
        covers = doc.select('img', **{'class': 'game__cover'})
        self.assertEqual(len(covers), 28)
        self.assertEqual(len({a['src'] for a in covers}), 28)
        self.assertTrue(all(a['src'].startswith('assets/images/games/') for a in covers))
        self.assertEqual(len(doc.select('p', **{'class': 'game__year'})), 28)
        self.assertEqual(len(doc.select('p', **{'class': 'game__dev'})), 28)
        self.assertEqual(len(doc.select('p', **{'class': 'game__note'})), 4)
        self.assertIn('Mmoclassic Entertainment', self.text['games'])
        self.assertTrue(doc.select('a', href='https://pwclassic.ru/'))

    def test_projects_and_links(self):
        doc = self.docs['activity']
        self.assertEqual(len(doc.select('article', **{'class': 'card'})), 19)
        self.assertEqual(len(doc.select('section', **{'class': 'category'})), 5)
        for url in ['https://max.ru/channel_tilkursk', 'https://max.ru/channel_yacluster_kryak',
                    'https://max.ru/channel_mediaschuledyujm', 'https://www.cdtkursk-dyuym.ru/',
                    'https://www.yacluster-kryak.ru/', 'https://www.mmoson.space/ru/index.html',
                    'https://max.ru/join/DbYLip_YebUk3fnnJGZQdN4dJIPg2SgzgGGDhLxFqfQ',
                    'https://n.maps.yandex.ru/#!/users/bugromka2?z=17&ll=49.686728%2C58.593976&l=nk%23sat']:
            self.assertTrue(doc.select('a', href=url), url)

    def test_kursk_rear_in_volunteering(self):
        text = self.text['activity']
        title = '<h3 class="card__title">Курский тыл</h3>'
        self.assertEqual(text.count(title), 1)
        start = text.index('id="volunteer"')
        end = text.index('</section>', start)
        self.assertIn(title, text[start:end])
        self.assertIn('https://vk.ru/tilkursk', text[start:end])
        self.assertIn('https://max.ru/channel_tilkursk', text[start:end])

    def test_movie_collection(self):
        doc = self.docs['movies']
        self.assertEqual(len(doc.select('img', **{'class': 'game__cover'})), 27)
        self.assertEqual(len(doc.select('p', **{'class': 'game__year'})), 27)
        self.assertTrue(doc.select('a', href='https://www.kinopoisk.ru/film/11826135/?socialAlias=YnVncm9ta2E%3D'))
        for title in ['Кухня', 'Сто лет тому вперёд', 'Простоквашино', 'Винни-Пух', 'Лифт в прошлое', 'Трое из Простоквашино', 'Каникулы в Простоквашино', 'Зима в Простоквашино', 'Весна в Простоквашино', 'Кибердеревня', 'Холоп', 'Холоп 2', 'Отель Элеон', 'Гранд', '#СеняФедя', 'Кибердеревня. Новый год', 'Кибердеревня 2']:
            self.assertIn(title, self.text['movies'])
        movie_links = [a['href'] for a in doc.select('a', **{'class': 'game'})]
        self.assertEqual(len(movie_links), 27)
        self.assertEqual(len(set(movie_links)), 27)
        self.assertIn('https://www.kinopoisk.ru/film/45779/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/42326/?socialAlias=YnVncm9ta2E%3D', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/256551/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/256566/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/1255119/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/series/687595/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/series/988784/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/series/1115407/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/grand-2018-1171652/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/series/1171650/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/1183582/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/series/5019944/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/1334852/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/5047468/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/11826135/?socialAlias=YnVncm9ta2E%3D', movie_links)
        self.assertIn('https://www.kinopoisk.ru/film/5413371/', movie_links)
        self.assertIn('https://www.kinopoisk.ru/series/5019944/season-2/', movie_links)
        self.assertIn('Гарри Поттер и философский камень', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/689/', movie_links)
        self.assertIn('Гарри Поттер и Тайная комната', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/688/', movie_links)
        self.assertIn('Гарри Поттер и узник Азкабана', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/322/', movie_links)
        self.assertIn('Гарри Поттер и Кубок огня', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/8408/', movie_links)
        self.assertIn('Гарри Поттер и Орден Феникса', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/48356/', movie_links)
        self.assertIn('Гарри Поттер и Принц-полукровка', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/89515/', movie_links)
        self.assertIn('Гарри Поттер и Дары Смерти: Часть I', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/276762/', movie_links)
        self.assertIn('Гарри Поттер и Дары Смерти: Часть II', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/407636/', movie_links)
        self.assertIn('Тачки', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/61249/', movie_links)
        self.assertIn('Тачки 2', self.text['movies'])
        self.assertIn('https://www.kinopoisk.ru/film/409013/', movie_links)
        for cover in doc.select('img', **{'class': 'game__cover'}):
            self.assertTrue(cover['src'].startswith('assets/images/movies/'))

    def test_yandex_practicum_courses(self):
        self.assertIn('Яндекс Практикум', self.text['education'])
        self.assertIn('Прохожу бесплатную часть курсов', self.text['education'])
        self.assertIn('Основы Python-разработки', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://practicum.yandex.ru/profile/python-free/'))
        self.assertIn('Курс о профессиях в IT', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://practicum.yandex.ru/profile/career-advisor/'))
        self.assertIn('Инженер по тестированию', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://practicum.yandex.ru/profile/qa-engineer/'))
        self.assertIn('Как составить резюме', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://practicum.yandex.ru/profile/resume/'))
        self.assertIn('Основы работы с Git', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://practicum.yandex.ru/profile/git-basics/'))
        self.assertIn('Основы математики для цифровых профессий', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://practicum.yandex.ru/profile/math-foundations/'))

    def test_poetry_author_page(self):
        links = self.docs['index'].select('a', href='https://stihi.ru/avtor/bugromka')
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]['class'], 'card card--link')
        self.assertEqual(links[0]['target'], '_blank')
        self.assertIn('noopener', links[0]['rel'])
        self.assertIn('<h3 class="card__title">Стихи.ру</h3>', self.text['index'])
        self.assertTrue(self.docs['index'].select('img', src='assets/images/poetry.svg'))

    def test_x_contact_and_access_notice(self):
        self.assertTrue(self.docs['index'].select('a', href='https://x.com/bugromka', **{'aria-describedby': 'x-access-notice'}))
        self.assertTrue(self.docs['index'].select('p', id='x-access-notice'))
        card = self.text['index'].split('<article class="card" id="x-contact">', 1)[1].split('</article>', 1)[0]
        self.assertIn('id="x-access-notice"', card)
        self.assertIn('https://regnum.ru/news/3524809', card)
        self.assertIn('https://tass.ru/obschestvo/23068633', card)
        self.assertIn('Доступ ограничен в РФ', self.text['index'])
        self.assertIn('15.3', self.text['index'])
        self.assertIn('149-ФЗ', self.text['index'])
        self.assertTrue(self.docs['index'].select('a', href='https://regnum.ru/news/3524809'))

    def test_content_and_pdf(self):
        self.assertEqual(len(self.docs['education'].select('article', **{'class': 'card'})), 10)
        self.assertIn('ДоброУниверситет', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://dobro.ru/volunteers/96228201/resume'))
        self.assertTrue(self.docs['education'].select('img', src='assets/images/duolingo.png'))
        self.assertIn('Duolingo', self.text['education'])
        self.assertNotIn('Оценка — 60', self.text['education'])
        self.assertTrue(self.docs['education'].select('a', href='https://www.duolingo.com/profile/bugromka'))
        self.assertFalse((ROOT / 'blog.html').exists())
        for doc in self.docs.values():
            self.assertFalse(doc.select('a', href='blog.html'))
        self.assertEqual(self.text['index'].count('class="card__title"'), 11)
        pdf = ROOT / 'assets/documents/roman-bugaenko-resume.pdf'
        self.assertTrue(pdf.read_bytes().startswith(b'%PDF-'))
        self.assertTrue(self.docs['index'].select('a', href=str(pdf.relative_to(ROOT))))


if __name__ == '__main__':
    unittest.main()
