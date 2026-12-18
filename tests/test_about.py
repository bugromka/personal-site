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
        self.assertEqual(len(self.doc.select('h3')), 8)
        for title in ['Ранние годы и семья', 'Образование', 'Начало деятельности',
                      'Проектная деятельность', 'Личная жизнь и взгляды', 'Планы на будущее']:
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
        self.assertEqual(len(headings), 14)
        self.assertNotIn('cite_note', self.html)
        self.assertNotIn('Материал из Википедии', self.html)

    def test_biography_metadata(self):
        for attrs in [{'name': 'description'}, {'property': 'og:description'}]:
            content = self.doc.select('meta', **attrs)[0]['content']
            self.assertIn('Биография Романа Бугаенко', content)
