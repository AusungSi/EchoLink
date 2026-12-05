import json
import unittest
import werkzeug

if not hasattr(werkzeug, "__version__"):
    werkzeug.__version__ = "3"

from flask_server.wsgi import app


class WsgiEntrypointTest(unittest.TestCase):
    def test_ready_route_is_registered(self):
        paths = {rule.rule for rule in app.url_map.iter_rules()}
        self.assertIn('/server/control/ready', paths)

    def test_ready_route_returns_json(self):
        response = app.test_client().get('/server/control/ready')
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.get_data(as_text=True))
        self.assertIn('python', payload['data'])


if __name__ == '__main__':
    unittest.main()
