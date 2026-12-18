"""Flask entry point: python app.py"""
from flask import Flask, render_template, request, jsonify
from threading import RLock
from home import SmartHome


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 4096
    controller = SmartHome()
    lock = RLock()

    def read_payload(fields):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object.")
        if set(data) != set(fields):
            raise ValueError("Invalid request fields.")
        return data

    @app.errorhandler(ValueError)
    def invalid_request(error):
        return jsonify(error=str(error)), 400

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def state():
        with lock:
            return jsonify(controller.snapshot())

    @app.post("/api/sensors")
    def sensors():
        data = read_payload(("temperature", "lux", "motion", "leak"))
        with lock:
            return jsonify(controller.update_sensors(data))

    @app.post("/api/mode")
    def mode():
        data = read_payload(("mode",))
        with lock:
            return jsonify(controller.set_mode(data["mode"]))

    @app.post("/api/manual")
    def manual():
        data = read_payload(("device", "on"))
        with lock:
            return jsonify(controller.manual(data["device"], data["on"]))

    @app.post("/api/<action>")
    def unknown_action(action):
        return jsonify(error="Unknown action."), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
