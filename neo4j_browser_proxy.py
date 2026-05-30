from __future__ import annotations

from flask import Flask, Response, request
import requests


UPSTREAM = "http://localhost:7480"
app = Flask(__name__)


@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
def proxy(path: str):
    upstream_url = f"{UPSTREAM}/{path}"
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in {"host", "content-length", "accept-encoding"}
    }
    upstream = requests.request(
        request.method,
        upstream_url,
        params=request.args,
        data=request.get_data(),
        headers=headers,
        cookies=request.cookies,
        allow_redirects=False,
        timeout=30,
    )
    excluded = {
        "content-encoding",
        "content-length",
        "transfer-encoding",
        "connection",
        "x-frame-options",
        "content-security-policy",
    }
    response_headers = [
        (key, value)
        for key, value in upstream.headers.items()
        if key.lower() not in excluded
    ]
    response_headers.extend(
        [
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Allow-Headers", "*"),
            ("Access-Control-Allow-Methods", "GET,POST,PUT,PATCH,DELETE,OPTIONS"),
        ]
    )
    return Response(upstream.content, upstream.status_code, response_headers)


if __name__ == "__main__":
    app.run(host="localhost", port=8502, debug=False)
