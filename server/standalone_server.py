"""Standalone, Zero-Dependency Streaming HTTP Server for PulseChat-Studio."""
import os
import sys
import json
import time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

# Add parent directory to path to locate core and db
SERVER_DIR = Path(__file__).resolve().parent
WEB_CLIENT_DIR = SERVER_DIR.parent / "web_client"
sys.path.insert(0, str(SERVER_DIR))

from db import database
from core import context_manager, llm_router

class PulseChatHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # 1. Static Files (HTML / CSS / JS)
        if path == "/" or path == "/index.html":
            self.serve_file(WEB_CLIENT_DIR / "index.html", "text/html; charset=utf-8")
        elif path.startswith("/css/"):
            self.serve_file(WEB_CLIENT_DIR / path.lstrip("/"), "text/css")
        elif path.startswith("/js/"):
            self.serve_file(WEB_CLIENT_DIR / path.lstrip("/"), "application/javascript")

        # 2. REST API: Models
        elif path == "/api/models":
            self.send_json(llm_router.DEFAULT_MODELS)

        # 3. REST API: List Conversations
        elif path == "/api/conversations":
            convs = database.list_conversations()
            self.send_json(convs)

        # 4. REST API: Get Conversation Details
        elif path.startswith("/api/conversations/"):
            conv_id = path.split("/")[-1]
            conv = database.get_conversation(conv_id)
            if conv:
                self.send_json(conv)
            else:
                self.send_error(404, "Conversation not found")

        else:
            self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # 1. REST API: Create Conversation
        if path == "/api/conversations":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            title = body.get("title", "New Conversation")
            model = body.get("model", "llama-3.3-70b-versatile")
            conv = database.create_conversation(title, model)
            self.send_json(conv, status=201)

        # 2. Server-Sent Events (SSE) Streaming Chat
        elif path == "/api/chat/stream":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

            conv_id = body.get("conversation_id")
            user_message = body.get("message", "")
            model = body.get("model", "llama-3.3-70b-versatile")
            api_key = body.get("api_key") or os.environ.get("GROQ_API_KEY", "")

            if not conv_id:
                conv = database.create_conversation(title=user_message[:30] or "Chat", model=model)
                conv_id = conv["id"]

            # Store user message
            user_tokens = context_manager.count_tokens(user_message)
            database.add_message(conv_id, "user", user_message, tokens=user_tokens)

            # Retrieve and optimize history
            history = database.get_conversation(conv_id)["messages"]
            optimized_history = context_manager.optimize_context(history, max_tokens=4096)

            # Setup SSE Response Headers
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.close_connection = True
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()

            # Emit initial metadata
            self.wfile.write(f"data: {json.dumps({'type': 'start', 'conversation_id': conv_id})}\n\n".encode("utf-8"))
            self.wfile.flush()

            start_time = time.time()
            full_response = []

            # Stream tokens
            for chunk in llm_router.stream_llm(optimized_history, model=model, api_key=api_key):
                full_response.append(chunk)
                payload = json.dumps({"type": "token", "content": chunk})
                self.wfile.write(f"data: {payload}\n\n".encode("utf-8"))
                self.wfile.flush()

            latency = round((time.time() - start_time) * 1000, 2)
            complete_text = "".join(full_response)
            assistant_tokens = context_manager.count_tokens(complete_text)

            # Persist assistant response
            database.add_message(conv_id, "assistant", complete_text, tokens=assistant_tokens, latency_ms=latency)

            # Emit completion event
            done_payload = json.dumps({
                "type": "done",
                "tokens": assistant_tokens,
                "latency_ms": latency
            })
            self.wfile.write(f"data: {done_payload}\n\n".encode("utf-8"))
            self.wfile.flush()

        else:
            self.send_error(404, "Not Found")

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/conversations/"):
            conv_id = path.split("/")[-1]
            database.delete_conversation(conv_id)
            self.send_json({"success": True})
        else:
            self.send_error(404, "Not Found")

    def serve_file(self, filepath: Path, content_type: str):
        if not filepath.exists() or not filepath.is_file():
            self.send_error(404, f"File {filepath.name} not found")
            return
        try:
            data = filepath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.send_error(500, str(e))

    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

def run(port=8000):
    server_address = ("127.0.0.1", port)
    httpd = HTTPServer(server_address, PulseChatHandler)
    print(f"============================================================")
    print(f" PulseChat-Studio running at http://127.0.0.1:{port}")
    print(f" Live Web Client:   http://127.0.0.1:{port}/")
    print(f" SSE Stream API:    http://127.0.0.1:{port}/api/chat/stream")
    print(f" Press Ctrl+C to stop the server.")
    print(f"============================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()

if __name__ == "__main__":
    run(8000)
