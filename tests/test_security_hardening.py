#!/usr/bin/env python3
"""Security / protocol-3.0 / send-state tests for muse-wechat-bridge."""
import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA_DIR = tempfile.mkdtemp(prefix="ilink-test-hardening-")
os.environ["ILINK_DATA_DIR"] = DATA_DIR
os.environ["ILINK_HOOK_STATE_DIR"] = tempfile.mkdtemp(prefix="ilink-test-state-")
import ilink  # noqa: E402
REAL_API = ilink.api


def run(fn, *args, **kwargs):
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        code = fn(*args, **kwargs)
    return code, buf.getvalue() + err.getvalue()


class HardeningTest(unittest.TestCase):
    def setUp(self):
        ilink.api = REAL_API
        ilink.BRIDGE = DATA_DIR
        ilink.MEDIA_DIR = os.path.join(DATA_DIR, "media")
        ilink.SESSION_FILE = os.path.join(DATA_DIR, "session.json")
        ilink.CONTACTS_FILE = os.path.join(DATA_DIR, "contacts.json")
        ilink.SEEN_FILE = os.path.join(DATA_DIR, "seen_ids.json")
        ilink.SEND_AUDIT_FILE = os.path.join(DATA_DIR, "send_audit.jsonl")
        ilink.SEND_LEDGER_FILE = os.path.join(DATA_DIR, "send_ledger.json")
        ilink.TOKEN_STALE_FILE = os.path.join(DATA_DIR, "token_stale.json")
        for name in os.listdir(DATA_DIR):
            path = os.path.join(DATA_DIR, name)
            if os.path.isfile(path):
                os.remove(path)
        with open(ilink.SESSION_FILE, "w") as f:
            json.dump({"bot_token": "tok", "cursor": ""}, f)
        with open(os.path.join(DATA_DIR, "owner.json"), "w") as f:
            json.dump({"owner_id": "owner1", "owner_ids": ["owner1"]}, f)
        with open(ilink.CONTACTS_FILE, "w") as f:
            json.dump({"owner1": {"context_token": "ctx",
                                  "updated_at": int(time.time()),
                                  "context_updated_at": int(time.time()),
                                  "last_inbound_at": int(time.time())}}, f)

    def test_url_allowlist(self):
        ok = ["https://ilinkai.weixin.qq.com/ilink/bot/getupdates",
              "https://novac2c.cdn.weixin.qq.com/c2c/download?x=1",
              "https://ilinkai.weixin.qq.com:443/a"]
        for url in ok:
            self.assertIsNotNone(ilink.validate_wechat_url(url), url)
        bad = ["http://ilinkai.weixin.qq.com/a",
               "https://evil.example.com/a",
               "https://ilinkai.weixin.qq.com.evil.com/a",
               "https://user:pass@ilinkai.weixin.qq.com/a",
               "https://ilinkai.weixin.qq.com:8443/a",
               "https://ilinkai.weixin.qq.com/a#frag",
               "https://127.0.0.1/a", "", None, 42]
        for url in bad:
            self.assertIsNone(ilink.validate_wechat_url(url), url)
        self.assertEqual(ilink.validate_redirect_host("ilinkai.weixin.qq.com"),
                         "https://ilinkai.weixin.qq.com")
        for host in ("evil.com", "ilinkai.weixin.qq.com:443",
                     "https://ilinkai.weixin.qq.com", "a/b", ""):
            self.assertIsNone(ilink.validate_redirect_host(host), host)

    def test_protocol_identity_and_headers(self):
        self.assertTrue(ilink.CHANNEL_VERSION.startswith(
            ilink.UPSTREAM_PROTOCOL_VERSION + "/muse-wechat-bridge-"))
        info = ilink.base_info()
        self.assertEqual(info["channel_version"], ilink.CHANNEL_VERSION)
        self.assertEqual(info["bot_agent"],
                         f"MuseWechatBridge/{ilink.VERSION}")
        self.assertEqual(ilink._sanitize_bot_agent("bad agent!"), "")
        self.assertEqual(ilink._sanitize_bot_agent("Name/1.0"), "Name/1.0")
        status_h = ilink.headers(mode="status")
        self.assertEqual(set(status_h),
                         {"iLink-App-Id", "iLink-App-ClientVersion"})
        qr_h = ilink.headers(mode="qrcode")
        self.assertNotIn("Authorization", qr_h)
        self.assertIn("X-WECHAT-UIN", qr_h)
        auth_h = ilink.headers("tok", mode="auth")
        self.assertEqual(auth_h["Authorization"], "Bearer tok")
        self.assertEqual(auth_h["iLink-App-Id"], "bot")

    def test_qrcode_post_body_and_fixed_host(self):
        captured = {}

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps({"qrcode": "QR",
                                   "qrcode_img_content": ""}).encode()

        def fake_open(req, timeout=None):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["body"] = json.loads(req.data.decode())
            captured["headers"] = dict(req.header_items())
            return Resp()

        with mock.patch.object(ilink, "_urlopen", fake_open):
            ilink._fetch_qrcode()
        self.assertEqual(captured["method"], "POST")
        self.assertTrue(captured["url"].startswith(
            "https://ilinkai.weixin.qq.com/ilink/bot/get_bot_qrcode"))
        self.assertEqual(captured["body"], {"local_token_list": ["tok"]})

    def test_login_autobinds_owner_and_validates_baseurl(self):
        os.remove(os.path.join(DATA_DIR, "owner.json"))
        code, out = run(ilink._save_login_session, {
            "bot_token": "tok2", "ilink_user_id": "owner-auto",
            "baseurl": "https://ilinkai.weixin.qq.com"})
        self.assertIn("OWNER_AUTO_BOUND", out)
        self.assertEqual(ilink.load_owner_ids(), {"owner-auto"})
        self.assertEqual(ilink._api_base_url(),
                         "https://ilinkai.weixin.qq.com")
        # Poisoned baseurl is dropped, never used.
        ilink._save_login_session({"bot_token": "tok3",
                                   "baseurl": "https://evil.example.com"})
        self.assertNotIn("baseurl", ilink.load_session())
        self.assertEqual(ilink._api_base_url(), ilink.BASE_URL)

    def test_manual_update_commands_make_no_network_call(self):
        with mock.patch.object(ilink, "api") as api_mock, \
                mock.patch.object(ilink, "_urlopen") as open_mock:
            for cmd in ("version-check", "update-to", "subscribe"):
                code, out = run(ilink.main, ["ilink.py", cmd, "x"])
                self.assertEqual(code, 2)
                self.assertIn("MANUAL_UPDATE_ONLY", out)
            api_mock.assert_not_called()
            open_mock.assert_not_called()

    def test_dead_letter_and_confirm_resend(self):
        with mock.patch.object(ilink, "api",
                               return_value={"ret": 1, "errmsg": "no"}):
            code, out = run(ilink.cmd_send, "owner1", "ctx", "hi",
                            key="dl-1")
        self.assertEqual(code, 1)
        self.assertEqual(ilink._send_state_for("dl-1")["status"],
                         "dead_letter")
        with mock.patch.object(ilink, "api") as api_mock:
            code, out = run(ilink.cmd_send, "owner1", "ctx", "hi",
                            key="dl-1")
            self.assertIn("SEND_DEAD_LETTER", out)
            api_mock.assert_not_called()
        with mock.patch.object(
                ilink, "api",
                return_value={"code": 0, "message_id": "m1"}):
            code, out = run(ilink.cmd_send, "owner1", "ctx", "hi",
                            key="dl-1", confirm_uncertain=True)
        self.assertEqual(code, 0)
        self.assertIsNone(ilink._send_state_for("dl-1"))

    def test_uncertain_pauses_until_confirmed(self):
        with mock.patch.object(ilink, "api",
                               side_effect=RuntimeError("boom")):
            code, out = run(ilink.cmd_proactive, "owner1", "hi",
                            key="un-1")
        self.assertIn("SEND_UNCERTAIN", out)
        self.assertEqual(ilink._send_state_for("un-1")["status"],
                         "uncertain")
        with mock.patch.object(ilink, "api") as api_mock:
            code, out = run(ilink.cmd_proactive, "owner1", "hi",
                            key="un-1")
            self.assertIn("SEND_UNCERTAIN", out)
            api_mock.assert_not_called()

    def test_context_expired_deferred_and_doctor_counts(self):
        with mock.patch.object(
                ilink, "api",
                return_value={"ret": -2, "errmsg": "prepare failed"}):
            code, out = run(ilink.cmd_proactive, "owner1", "hi",
                            key="df-1")
        self.assertEqual(code, 1)
        self.assertIn("PROACTIVE_CONTEXT_EXPIRED", out)
        self.assertEqual(ilink._send_state_for("df-1")["status"],
                         "deferred_context")
        code, out = run(ilink.cmd_doctor)
        self.assertIn("deferred_context: 1", out)
        self.assertIn("owners: 1", out)
        self.assertNotIn("ctx", out)  # no token material

    def test_notify_once_per_session(self):
        with mock.patch.object(ilink, "api",
                               return_value={"ret": 0}) as api_mock:
            self.assertEqual(run(ilink.cmd_notify, "start")[0], 0)
            code, out = run(ilink.cmd_notify, "start")
            self.assertIn("SKIPPED", out)
            self.assertEqual(api_mock.call_count, 1)
            self.assertEqual(run(ilink.cmd_notify, "stop")[0], 0)
            self.assertEqual(api_mock.call_count, 2)

    def test_segments_resume_skips_confirmed(self):
        text = ("第一段。" * 300) + "\n\n" + ("第二段。" * 300)
        calls = []

        def fake_api(*args, **kwargs):
            calls.append(args[2]["msg"]["client_id"])
            if len(calls) == 2:
                return {"ret": 1, "errmsg": "no"}
            return {"code": 0, "message_id": f"m{len(calls)}"}

        with mock.patch.object(ilink, "api", side_effect=fake_api):
            code, out = run(ilink.cmd_send_segments, "owner1", "ctx",
                            text, key="seg")
            self.assertEqual(code, 1)
            code, out = run(ilink.cmd_send_segments, "owner1", "ctx",
                            text, key="seg", confirm_uncertain=True)
        self.assertEqual(code, 0)
        self.assertIn("SEND_SEGMENTS_OK", out)
        # Segment 1 sent once (skipped on resume); segment 2 retried
        # with the same client_id.
        self.assertEqual(calls[0], calls[0])
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[1], calls[2])

    def test_uninstall_preview_and_confirm_preserves_unrelated(self):
        keep = os.path.join(DATA_DIR, "keep-me.txt")
        with open(keep, "w") as f:
            f.write("mine")
        code, out = run(ilink.cmd_uninstall)
        self.assertIn("UNINSTALL_PREVIEW", out)
        self.assertTrue(os.path.exists(ilink.SESSION_FILE))
        code, out = run(ilink.cmd_uninstall, confirm=True)
        self.assertIn("UNINSTALL_OK", out)
        self.assertFalse(os.path.exists(ilink.SESSION_FILE))
        self.assertTrue(os.path.exists(keep))

    def test_private_dir_mode_and_redact(self):
        d = os.path.join(DATA_DIR, "priv")
        ilink._ensure_private_dir(d)
        self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700)
        redacted = ilink._redact(
            "bot_token=abc123 verify_code: 654321 Bearer xyz")
        self.assertNotIn("abc123", redacted)
        self.assertNotIn("654321", redacted)
        self.assertNotIn("xyz", redacted)


if __name__ == "__main__":
    unittest.main()
