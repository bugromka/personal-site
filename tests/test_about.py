"""Regression checks for the owner-supplied replacement biography."""
import unittest
from test_site import Document, ROOT


class AboutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / 'about.html').read_text()
        cls.doc = Document(cls.html)

    def test_biography_structure(self):
        self.assertTrue(self.doc.select('article', **{'class': 'prose biography', 'aria-label': 'Биография Романа Бугаенко'}))
        self.assertEqual(len(self.doc.select('h2')), 6)
        self.assertEqual(len(self.doc.select('h3')), 16)
        for title in ['Биография', 'Основные направления деятельности',
                      'Конкурсы и общественное признание', 'Личная жизнь и взгляды',
                      'Планы на будущее', 'Примечания']:
            self.assertIn(f'>{title}</h2>', self.html)
        for removed in ['Короткая история', 'Во что я верю', 'Как я работаю',
                        'Маленький факт', 'Искренность важнее формы', 'жизнь\n              города меняется']:
            self.assertNotIn(removed, self.html)

    def test_supplied_milestones_and_qualifications(self):
        for fact in ['21 февраля 2009', 'главный редактор журнала «Светлячок»',
                     'с сентября 2025', 'в 10 класс', '2023–2026', 'JavaScript',
                     '8 участников', '62 выпуска', 'журнал так и не вышел',
                     '18,4 тысячи правок', '52 тысячи правок', 'Mirlain',
                     'Денис Кожинов', 'без команды и внешнего финансирования',
                     '4 августа 2026 года', 'По мировоззрению — атеист.',
                     '«Искренность — это красиво»', 'грант не получал',
                     'На конференциях и форумах не выступал',
                     'В 2027 году планирует', '«Компьютерные науки и технологии»']:
            self.assertIn(fact, self.html)
        self.assertNotIn('прияинам', self.html)
        self.assertIn('по разным причинам', self.html)

    def test_no_name_subtitle(self):
        self.assertFalse(self.doc.select('span', **{'class': 'page-name'}))
        self.assertIn('<h1 class="section__title">Обо мне</h1>', self.html)
        self.assertIn('<strong>Бугаенко Роман Сергеевич</strong>', self.html)

    def test_article_layout_and_contents(self):
        self.assertTrue(self.doc.select('aside', **{'class': 'biography-infobox', 'aria-label': 'Основные сведения'}))
        self.assertTrue(self.doc.select('img', src='assets/images/avatar.jpg'))
        self.assertTrue(self.doc.select('time', datetime='2009-02-21'))
        self.assertTrue(self.doc.select('details', **{'class': 'biography-toc'}))
        self.assertTrue(self.doc.select('nav', **{'aria-label': 'Содержание биографии'}))
        headings = self.doc.select('h2') + self.doc.select('h3')
        for heading in headings:
            self.assertTrue(self.doc.select('a', href='#' + heading['id']))
        self.assertEqual(len(headings), 22)
        self.assertNotIn('cite_note', self.html)
        self.assertNotIn('Материал из Википедии', self.html)

    def test_documented_details_and_references(self):
        for fact in ['144 академических часа', 'четыре модуля по 36 часов',
                     '960-часового курса', 'совместно с Анной Вяликовой',
                     'С 10 по 24 апреля 2025 года', 'а не победу',
                     'не к присуждению ему личной награды',
                     'Марией Федосовой и Екатериной Карпенко',
                     'не являются независимой проверкой всей биографии']:
            self.assertIn(fact, self.html)
        refs = self.doc.select('a')
        references = [a for a in refs if a.get('id', '').startswith('ref-')]
        self.assertEqual(len(references), 8)
        for reference in references:
            target = reference['href'][1:]
            self.assertTrue(self.doc.select('li', id=target))
            self.assertTrue(self.doc.select('a', href='#' + reference['id']))
        self.assertTrue(self.doc.select('ol', **{'class': 'biography-notes'}))
        for file in ['027.pdf', '026.pdf', '040.pdf', '034.pdf', '035.pdf',
                     '120.pdf', '121.pdf', '036.pdf', '006.jpg', '004.jpg', '011.pdf', '124.pdf']:
            self.assertTrue(self.doc.select('a', href='assets/documents/portfolio/document-' + file))

    def test_periods_and_offices(self):
        self.assertTrue(self.doc.select('body', **{'class': 'encyclopedia-page'}))
        self.assertEqual(len(self.doc.select('div', **{'class': 'biography-office'})), 4)
        self.assertEqual(len(self.doc.select('p', **{'class': 'biography-office__period'})), 4)
        for key in ['career-start', 'formation', 'aincrad', 'school-magazine', 'dyujm', 'bloggers-council']:
            self.assertTrue(self.doc.select('h3', id=key))
        keys = ['career-start', 'formation', 'aincrad', 'school-magazine', 'dyujm', 'bloggers-council']
        positions = [self.html.index('<h3 id="' + key + '"') for key in keys]
        self.assertEqual(positions, sorted(positions))
        self.assertTrue(self.doc.select('h3', id='volunteering'))
        self.assertTrue(self.doc.select('figcaption'))

    def test_deniz_name_declension(self):
        self.assertIn('от Дэниза Байрам', self.html)
        self.assertIn('Близким другом считает Дэниза Байрам', self.html)
        self.assertNotIn('от Дэниз Байрам', self.html)
        self.assertNotIn('считает Дэниз Байрам', self.html)
        self.assertNotIn('Байрама', self.html)
        self.assertNotIn('Байрамом', self.html)

    def test_biography_metadata(self):
        for attrs in [{'name': 'description'}, {'property': 'og:description'}]:
            content = self.doc.select('meta', **attrs)[0]['content']
            self.assertIn('Биография Романа Бугаенко', content)
