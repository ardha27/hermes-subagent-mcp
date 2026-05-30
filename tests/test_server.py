import os
import unittest

from mcp_client import MCPClient

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


class TestProtocol(unittest.TestCase):
    def setUp(self):
        self.client = MCPClient()

    def tearDown(self):
        self.client.close()

    def test_initialize_returns_server_info(self):
        resp = self.client.request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0"},
        }, rid=1)
        self.assertEqual(resp["result"]["serverInfo"]["name"], "hermes-subagent")
        self.assertIn("tools", resp["result"]["capabilities"])

    def test_tools_list_exposes_hermes_delegate(self):
        self.client.request("initialize", {}, rid=1)
        self.client.notify("notifications/initialized")
        resp = self.client.request("tools/list", {}, rid=2)
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertIn("hermes_delegate", names)


class TestDelegateHappyPath(unittest.TestCase):
    def _client(self):
        fake = os.path.join(FIXTURES, "fake_hermes_ok.py")
        return MCPClient(env={"HERMES_BIN": fake})

    def test_delegate_returns_hermes_stdout(self):
        client = self._client()
        try:
            client.request("initialize", {}, rid=1)
            resp = client.request("tools/call", {
                "name": "hermes_delegate",
                "arguments": {"prompt": "say hello"},
            }, rid=2)
            result = resp["result"]
            self.assertFalse(result.get("isError"))
            text = result["content"][0]["text"]
            self.assertIn("ANSWER: say hello", text)
        finally:
            client.close()

    def test_delegate_passes_optional_flags(self):
        client = self._client()
        try:
            client.request("initialize", {}, rid=1)
            resp = client.request("tools/call", {
                "name": "hermes_delegate",
                "arguments": {"prompt": "go", "worktree": True, "model": "fast"},
            }, rid=2)
            text = resp["result"]["content"][0]["text"]
            self.assertIn("FLAG: worktree", text)
            self.assertIn("FLAG: model=fast", text)
        finally:
            client.close()

    def test_unknown_tool_is_error(self):
        client = self._client()
        try:
            client.request("initialize", {}, rid=1)
            resp = client.request("tools/call", {"name": "nope", "arguments": {}}, rid=2)
            self.assertIn("error", resp)
        finally:
            client.close()


class TestDelegateErrors(unittest.TestCase):
    def test_nonzero_exit_returns_is_error_with_stderr_tail(self):
        fake = os.path.join(FIXTURES, "fake_hermes_fail.py")
        client = MCPClient(env={"HERMES_BIN": fake})
        try:
            client.request("initialize", {}, rid=1)
            resp = client.request("tools/call", {
                "name": "hermes_delegate",
                "arguments": {"prompt": "do it"},
            }, rid=2)
            result = resp["result"]
            self.assertTrue(result.get("isError"))
            text = result["content"][0]["text"]
            self.assertIn("exit=2", text)
            self.assertIn("provider unavailable", text)
        finally:
            client.close()

    def test_timeout_returns_is_error(self):
        fake = os.path.join(FIXTURES, "fake_hermes_sleep.py")
        client = MCPClient(env={"HERMES_BIN": fake})
        try:
            client.request("initialize", {}, rid=1)
            resp = client.request("tools/call", {
                "name": "hermes_delegate",
                "arguments": {"prompt": "slow", "timeout_sec": 1},
            }, rid=2)
            result = resp["result"]
            self.assertTrue(result.get("isError"))
            self.assertIn("timeout", result["content"][0]["text"].lower())
        finally:
            client.close()

    def test_missing_prompt_returns_is_error(self):
        fake = os.path.join(FIXTURES, "fake_hermes_ok.py")
        client = MCPClient(env={"HERMES_BIN": fake})
        try:
            client.request("initialize", {}, rid=1)
            resp = client.request("tools/call", {
                "name": "hermes_delegate",
                "arguments": {"prompt": "   "},
            }, rid=2)
            result = resp["result"]
            self.assertTrue(result.get("isError"))
            self.assertIn("prompt is required", result["content"][0]["text"])
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
