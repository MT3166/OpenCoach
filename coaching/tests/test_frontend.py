import tempfile
from pathlib import Path
from django.test import SimpleTestCase, override_settings

class FrontendTests(SimpleTestCase):
    def test_all_product_routes_serve_the_same_h5_entry_without_a_switch(self):
        with tempfile.TemporaryDirectory(prefix='opencoach-spa-test-') as directory:
            root=Path(directory)
            (root/'index.html').write_text('<html><div id="app">Vue entry</div></html>',encoding='utf-8')
            paths = (
                '/', '/login/', '/invite/example/', '/coach/', '/coach/reports/',
                '/coach/lessons/', '/coach/lessons/new/', '/coach/lessons/batch/', '/coach/lessons/1/',
                '/coach/students/', '/coach/students/1/', '/coach/sessions/', '/coach/sessions/1/',
                '/coach/bookings/', '/coach/bookings/1/', '/coach/plans/', '/coach/plans/1/',
                '/student/', '/student/sessions/', '/student/bookings/', '/student/profile/',
                '/student/training/', '/student/plans/1/',
            )
            with override_settings(OPENCOACH_FRONTEND_ENABLED=False, FRONTEND_DIST=root, DEBUG=False):
                for path in paths:
                    with self.subTest(path=path):
                        response=self.client.get(path)
                        self.assertEqual(response.status_code,200)
                        self.assertEqual(b''.join(response.streaming_content),b'<html><div id="app">Vue entry</div></html>')
                        self.assertEqual(response['Cache-Control'],'no-store')
                        head = self.client.head(path)
                        self.assertEqual(head.status_code, 200)
                        head.close()
                        self.assertEqual(self.client.post(path, {}).status_code, 405)

                missing = self.client.get('/missing-page/', HTTP_ACCEPT='text/html')
                self.assertEqual(missing.status_code, 404)
                self.assertIn(b'id="app"', b''.join(missing.streaming_content))

    def test_api_static_and_unknown_routes_do_not_return_spa(self):
        for path in ['/api/v1/not-real/','/static/h5/missing.js','/coach/not-real/']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code,404)
        self.assertEqual(self.client.get('/logout/').status_code, 404)

    def test_missing_frontend_is_explicitly_unavailable(self):
        with tempfile.TemporaryDirectory(prefix='opencoach-spa-missing-') as directory:
            with override_settings(FRONTEND_DIST=Path(directory)):
                self.assertEqual(self.client.get('/login/').status_code,503)
