from flask import Flask, request, send_from_directory

app = Flask(__name__)


@app.route("/script.js")
def serve_script():
    return send_from_directory("static_attacker", "script.js")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "http://127.0.0.1:4567"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/api/date", methods=["GET", "POST"])
def api_date():
    print("Request received at /api/date")
    print("Method:", request.method)
    print("Headers:", request.headers)
    print("URL parameters:", request.args)
    print("Form data:", request.form)
    print("Uploaded files:", request.files)
    print("Combined values:", request.values)
    print("JSON data:", request.get_json(silent=True))
    print("Cookies:", request.cookies)

    return "Hello World!"


if __name__ == "__main__":
    app.run(port=5000, debug=True)