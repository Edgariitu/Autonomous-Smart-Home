import unittest
try:
    import flask
except ImportError:
    flask=None
if flask:
    from app import create_app
@unittest.skipUnless(flask, "Install requirements.txt to run Flask tests")
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client()
    def test_index(self):
        self.assertEqual(self.client.get("/").status_code,200)
    def test_valid_event(self):
        response=self.client.post("/api/sensors",json=dict(temperature=30,lux=10,motion=True,leak=True))
        self.assertEqual(response.status_code,200)
        self.assertFalse(response.json["devices"]["valve"])
        self.assertTrue(response.json["devices"]["alarm"])
    def test_invalid_json(self):
        self.assertEqual(self.client.post("/api/mode",json={"mode":"Bad"}).status_code,400)
    def test_manual_safety(self):
        self.client.post("/api/sensors",json=dict(temperature=22,lux=250,motion=False,leak=True))
        self.assertEqual(self.client.post("/api/manual",json={"device":"alarm","on":False}).status_code,400)
    def test_state(self):
        self.assertEqual(self.client.get("/api/state").json["mode"],"Home")
