import asyncio
import hashlib
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import create_teacher


def request(method, path, *, body=None, cookie=None, ajax=False, query=""):
    headers = [(b"host", b"testserver")]
    data = b""
    if body is not None:
        data = json.dumps(body).encode()
        headers.append((b"content-type", b"application/json"))
    if cookie:
        headers.append((b"cookie", cookie.encode()))
    if ajax:
        headers.append((b"x-requested-with", b"XMLHttpRequest"))
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
        "query_string": query.encode(), "root_path": "", "headers": headers,
        "client": ("127.0.0.1", 1234), "server": ("testserver", 80),
    }
    messages = []
    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": data, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        messages.append(message)

    asyncio.run(app.app(scope, receive, send))
    start = next(message for message in messages if message["type"] == "http.response.start")
    response_body = b"".join(message.get("body", b"") for message in messages if message["type"] == "http.response.body")
    return start["status"], dict(start["headers"]), json.loads(response_body)


class AdminModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.original_path = app.TEACHERS_FILE
        app.TEACHERS_FILE = Path(self.tmp.name) / "teachers.json"
        salt = bytes.fromhex("01" * 16)
        digest = hashlib.pbkdf2_hmac("sha256", b"test-password", salt, 600_000)
        app.TEACHERS_FILE.write_text(json.dumps({
            "teacher": {"salt": salt.hex(), "password_hash": digest.hex()}
        }), encoding="utf-8")
        self.participants = app.activities["Chess Club"]["participants"][:]
        app.sessions.clear()

    def tearDown(self):
        app.TEACHERS_FILE = self.original_path
        app.activities["Chess Club"]["participants"][:] = self.participants
        app.sessions.clear()
        self.tmp.cleanup()

    def login(self):
        status, headers, _ = request("POST", "/login", body={
            "username": "teacher", "password": "test-password"
        })
        self.assertEqual(status, 200)
        self.assertIn(b"HttpOnly", headers[b"set-cookie"])
        self.assertIn(b"SameSite=strict", headers[b"set-cookie"])
        return headers[b"set-cookie"].decode().split(";", 1)[0]

    def test_public_read_and_mutations_require_login(self):
        self.assertEqual(request("GET", "/activities")[0], 200)
        for method, action in [("POST", "signup"), ("DELETE", "unregister")]:
            status, _, _ = request(method, f"/activities/Chess Club/{action}",
                                   query="email=michael%40mergington.edu", ajax=True)
            self.assertEqual(status, 401)
        self.assertEqual(app.activities["Chess Club"]["participants"], self.participants)

    def test_login_registration_logout_and_csrf_header(self):
        cookie = self.login()
        self.assertTrue(request("GET", "/session", cookie=cookie)[2]["authenticated"])
        url = "/activities/Chess Club/signup"
        query = "email=new%40mergington.edu"
        self.assertEqual(request("POST", url, cookie=cookie, query=query)[0], 403)
        self.assertEqual(request("POST", url, cookie=cookie, ajax=True, query=query)[0], 200)
        self.assertIn("new@mergington.edu", app.activities["Chess Club"]["participants"])
        self.assertEqual(request("DELETE", "/activities/Chess Club/unregister",
                                 cookie=cookie, ajax=True, query=query)[0], 200)
        self.assertEqual(request("POST", "/logout", cookie=cookie, ajax=True)[0], 200)
        self.assertFalse(request("GET", "/session", cookie=cookie)[2]["authenticated"])
        self.assertEqual(request("POST", url, cookie=cookie, ajax=True, query=query)[0], 401)

    def test_invalid_credentials_and_missing_configuration(self):
        for username, password in [("teacher", "wrong"), ("unknown", "test-password")]:
            self.assertEqual(request("POST", "/login", body={
                "username": username, "password": password
            })[0], 401)
        app.TEACHERS_FILE.unlink()
        self.assertEqual(request("POST", "/login", body={
            "username": "teacher", "password": "test-password"
        })[0], 503)

    def test_expired_session_cannot_change_registrations(self):
        cookie = self.login()
        token = cookie.split("=", 1)[1]
        app.sessions[token] = time.time() - 1
        self.assertFalse(request("GET", "/session", cookie=cookie)[2]["authenticated"])
        self.assertEqual(request("POST", "/activities/Chess Club/signup", cookie=cookie,
                                 ajax=True, query="email=new%40mergington.edu")[0], 401)

    def test_account_creation_stores_hash_and_preserves_existing_accounts(self):
        with patch.object(create_teacher, "__file__", str(Path(self.tmp.name) / "create_teacher.py")), \
             patch("builtins.input", return_value="second-teacher"), \
             patch("getpass.getpass", side_effect=["another-password", "another-password"]):
            create_teacher.main()
        accounts = json.loads(app.TEACHERS_FILE.read_text(encoding="utf-8"))
        self.assertIn("teacher", accounts)
        record = accounts["second-teacher"]
        self.assertNotIn("another-password", json.dumps(record))
        digest = hashlib.pbkdf2_hmac(
            "sha256", b"another-password", bytes.fromhex(record["salt"]), 600_000
        ).hex()
        self.assertEqual(record["password_hash"], digest)
        self.assertEqual(app.TEACHERS_FILE.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
