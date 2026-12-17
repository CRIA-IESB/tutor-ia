import tempfile
from pathlib import Path

from django.http import Http404
from django.test import RequestFactory, TestCase, override_settings

from .views import page


class FrontTests(TestCase):
    """As telas da pasta frontend/ saem no mesmo endereço da API."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        (root / 'assets').mkdir()
        (root / 'professor').mkdir()
        (root / 'index.html').write_text('<h1>Aluno</h1>', encoding='utf-8')
        (root / 'professor' / 'index.html').write_text(
            '<h1>Professor</h1>', encoding='utf-8'
        )
        (root / 'assets' / 'tutor.css').write_text('body {}', encoding='utf-8')
        # Uma pasta "api" no front não pode esconder as rotas da API
        (root / 'api').mkdir()
        (root / 'api' / 'index.html').write_text('front', encoding='utf-8')
        settings = override_settings(FRONTEND_DIR=root)
        settings.enable()
        self.addCleanup(settings.disable)

    def content(self, response):
        return b''.join(response.streaming_content).decode()

    def test_root_is_the_student_page_with_csrf_cookie(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.content(response), '<h1>Aluno</h1>')
        self.assertEqual(response['Content-Type'], 'text/html')
        # O front lê o cookie para mandar o X-CSRFToken (docs/api.md)
        self.assertIn('csrftoken', response.cookies)

    def test_folder_opens_its_index(self):
        response = self.client.get('/professor/')
        self.assertEqual(self.content(response), '<h1>Professor</h1>')

    def test_folder_without_slash_redirects(self):
        response = self.client.get('/professor')
        self.assertRedirects(
            response, '/professor/', fetch_redirect_response=False
        )

    def test_assets_are_served(self):
        response = self.client.get('/assets/tutor.css')
        self.assertEqual(self.content(response), 'body {}')
        self.assertEqual(response['Content-Type'], 'text/css')

    def test_missing_file_is_404(self):
        self.assertEqual(self.client.get('/nao-existe.html').status_code, 404)

    def test_path_outside_the_front_folder_is_404(self):
        request = RequestFactory().get('/')
        with self.assertRaises(Http404):
            page(request, '../segredo.txt')

    def test_only_get_and_head(self):
        self.assertEqual(self.client.post('/').status_code, 405)
        self.assertEqual(self.client.head('/').status_code, 200)

    def test_api_and_admin_routes_are_not_taken(self):
        # /api/ não abre o api/index.html do front
        response = self.client.get('/api/')
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.streaming)
        response = self.client.get('/api/auth/session/')
        self.assertEqual(response.json()['authenticated'], False)
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)
