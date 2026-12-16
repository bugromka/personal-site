"""Portfolio regressions and byte-for-byte integrity of the supplied originals."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

from test_site import Document, ROOT, PAGES


class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = json.loads((ROOT / 'assets/documents/portfolio/catalog.json').read_text())
        cls.html = (ROOT / 'portfolio.html').read_text()
        cls.doc = Document(cls.html)
        cls.by_id = {entry['id']: entry for entry in cls.entries}

    def test_documents_and_previews(self):
        self.assertEqual(len(self.entries), 110)
        documents = [doc for entry in self.entries for doc in entry['documents']]
        self.assertEqual(len(documents), 123)
        self.assertEqual(len({doc['path'] for doc in documents}), 123)
        for doc in documents:
            with self.subTest(file=doc['path']):
                original = ROOT / doc['path']
                self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), doc['sha256'])
                self.assertTrue((ROOT / doc['preview']).is_file())
                self.assertTrue(self.doc.select('a', href=doc['path']))
        self.assertEqual(len(self.doc.select('article', **{'class': 'portfolio-card'})), 110)
        self.assertEqual(len(self.doc.select('img')), 110)

    def test_reviewed_award_attribution(self):
        def entry(i):
            return self.by_id[f'achievement-{i + 1:03}']
        self.assertNotIn('achievement-033', self.by_id)  # Letter addressed to a colleague.
        self.assertEqual(entry(33)['scope'], 'Достижение проекта')
        self.assertEqual(len(entry(33)['documents']), 2)
        self.assertEqual(len(entry(26)['documents']), 5)
        self.assertEqual(len(entry(10)['documents']), 2)
        for i in [9, 36, 40, 41, 64, 70, 75, 80]:
            self.assertEqual(entry(i)['scope'], 'Коллективное достижение')
        for i in [111, 120]:
            self.assertEqual(entry(i)['scope'], 'В соавторстве')
        self.assertIn('участника', entry(123)['description'])
        self.assertIn('не награда за победу', entry(39)['description'])
        self.assertIn('57 из 60', entry(11)['description'])
        self.assertEqual(entry(5)['year'], '2026')
        self.assertEqual(entry(35)['year'], '2025')

    def test_categories_and_chronology(self):
        categories = {'media', 'urban-volunteering', 'it', 'olympiads', 'learning'}
        self.assertEqual({entry['category'] for entry in self.entries}, categories)
        groups = json.loads((ROOT / 'assets/documents/portfolio/groups.json').read_text())
        self.assertEqual(len({g['id'] for g in groups}), len(groups))
        self.assertEqual({entry['group'] for entry in self.entries}, {g['id'] for g in groups})
        self.assertEqual(len(self.doc.select('section', **{'class': 'portfolio-group'})), len(groups))
        for group in groups:
            members = [entry for entry in self.entries if entry['group'] == group['id']]
            self.assertTrue(all(entry['category'] == group['category'] for entry in members))
            years = [int(x['year'][:4]) if x['year'][:4].isdigit() else 0 for x in members]
            self.assertEqual(years, sorted(years))
            positions = [self.html.index('id="' + entry['id'] + '"') for entry in members]
            self.assertEqual(positions, sorted(positions))
            self.assertTrue(self.doc.select('h2', id='group-' + group['id']))
        for old_type in ['diplomas', 'thanks', 'certificates', 'other']:
            self.assertFalse(self.doc.select('button', **{'data-filter': old_type}))
        for group_id, ids in {'ogni-taigi': [6, 36], 'safe-internet': [3, 88, 89, 90], 'closer-far-east': [59, 60, 61, 62], 'functional-literacy': [49, 50]}.items():
            self.assertEqual({self.by_id[f'achievement-{i:03}']['group'] for i in ids}, {group_id})
        for category in categories | {'all'}:
            self.assertTrue(self.doc.select('button', **{'data-filter': category}))
        self.assertIn('Здесь собраны мои дипломы, грамоты, благодарственные письма и сертификаты. Это признание работы в медиа, урбанистике и IT. 🏆', self.html)

    def test_owner_corrections(self):
        project = self.by_id['achievement-121']['description']
        self.assertIn('Молодёжный холдинг', project)
        self.assertIn('В соавторстве с Анной Вяликовой.', project)
        self.assertNotIn('Алён', project)
        for key in ['achievement-120', 'achievement-121']:
            description = self.by_id[key]['description']
            self.assertIn('в рамках подведения итогов года в Центре детского творчества.', description)
            self.assertNotIn('итоговой аттестации', description)
        self.assertEqual(self.by_id['achievement-040']['title'], 'Справка об участии в образовательной смене по направлению «Наука» в Южно-Сахалинске (24.04.2025)')
        science = self.by_id['achievement-040']['description']
        self.assertIn('по направлению «Наука» в Южно-Сахалинске', science)
        self.assertIn('10–24 апреля 2025 года', science)
        self.assertNotIn('6–24', science)
        school = self.by_id['achievement-038']
        self.assertEqual(school['title'], 'Грамота за успехи в учёбе, 9В класс (май 2025)')
        self.assertNotIn('compressed', school['title'])
        self.assertNotIn('активное участие', school['description'])

    def test_reproducible_render(self):
        subprocess.run(['python3', 'scripts/build_portfolio.py'], cwd=ROOT, check=True)
        self.assertEqual((ROOT / 'portfolio.html').read_text(), self.html)

    def test_unique_social_metadata(self):
        titles, descriptions, urls = [], [], []
        for page in PAGES:
            doc = Document((ROOT / f'{page}.html').read_text())
            titles.append(doc.select('meta', property='og:title')[0]['content'])
            descriptions.append(doc.select('meta', property='og:description')[0]['content'])
            urls.append(doc.select('meta', property='og:url')[0]['content'])
            self.assertTrue(doc.select('meta', property='og:image')[0]['content'].endswith('/assets/images/og-image.jpg'))
        for values in [titles, descriptions, urls]:
            self.assertEqual(len(values), len(set(values)))
