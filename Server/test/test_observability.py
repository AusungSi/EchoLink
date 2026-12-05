import unittest
from flask import Flask
import werkzeug

if not hasattr(werkzeug, "__version__"):
    werkzeug.__version__ = "3"

from flask_server.utils.observability import new_request_id


class ObservabilityTest(unittest.TestCase):
    def test_request_id_is_preserved_and_exposed(self):
        app = Flask(__name__)

        @app.before_request
        def begin():
            from flask import g
            g.request_id = new_request_id()

        @app.after_request
        def finish(response):
            from flask import g
            response.headers['X-Request-ID'] = g.request_id
            return response

        @app.get('/health')
        def health():
            return {'ok': True}

        response = app.test_client().get('/health', headers={'X-Request-ID': 'demo-123'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['X-Request-ID'], 'demo-123')

    def test_invalid_request_id_is_replaced(self):
        app = Flask(__name__)

        @app.before_request
        def begin():
            from flask import g
            g.request_id = new_request_id()

        @app.after_request
        def finish(response):
            from flask import g
            response.headers['X-Request-ID'] = g.request_id
            return response

        @app.get('/health')
        def health():
            return {'ok': True}

        response = app.test_client().get('/health', headers={'X-Request-ID': 'bad value with spaces'})
        self.assertEqual(response.status_code, 200)
        self.assertRegex(response.headers['X-Request-ID'], r'^[0-9a-f]{32}$')


if __name__ == '__main__':
    unittest.main()
