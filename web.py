"""Web version of the chatbot. No extra packages needed.

Usage:
    python web.py          # opens http://localhost:8000 in your browser
"""
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

print("Loading model...")
from predict import predict  # noqa: E402  (loads the model)
from responses import Bot  # noqa: E402

PORT = 8000
PAGE = (Path(__file__).resolve().parent / "index.html").read_bytes()

notifications = []  # timer messages waiting to be shown in the browser
lock = threading.Lock()
bot = Bot(notify=lambda msg: notifications.append(msg))


class Handler(BaseHTTPRequestHandler):
    def _send(self, body, content_type="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send(PAGE, "text/html; charset=utf-8")
        elif self.path == "/events":
            with lock:
                msgs = notifications[:]
                notifications.clear()
            self._send(json.dumps({"messages": msgs}).encode())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/chat":
            return self.send_error(404)
        length = int(self.headers.get("Content-Length", 0))
        text = json.loads(self.rfile.read(length) or b"{}").get("message", "").strip()[:500]
        if not text:
            return self.send_error(400)
        with lock:
            intent, confidence = predict(text, top_k=1)[0]
            reply = bot.respond(text, intent, confidence)
        self._send(json.dumps({
            "reply": reply,
            "bot_name": bot.bot_name,
            "intent": intent,
            "confidence": round(confidence, 3),
        }).encode())

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"Chatbot running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
