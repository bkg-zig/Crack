import asyncio
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from botocore.exceptions import ClientError

from utils.call_llm import call_llm


class BedrockTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            "LLM_PROVIDER": "bedrock", "BEDROCK_MODEL": "global.example",
            "AWS_PROFILE": "example", "AWS_DEFAULT_REGION": "ca-central-1",
            "BEDROCK_TIMEOUT_SECONDS": "42", "LLM_MAX_OUTPUT_TOKENS": "1234",
            "LLM_CACHE": "1",
        }, clear=True))
        self.client_factory = self.enterContext(patch("boto3.client"))
        self.client = self.client_factory.return_value
        self.enterContext(patch("utils.call_llm._cache_get", side_effect=AssertionError("read cache")))
        self.enterContext(patch("utils.call_llm._cache_put", side_effect=AssertionError("wrote cache")))

    def test_preserves_fenced_text_and_uses_standard_aws_configuration(self):
        self.client.converse.return_value = {
            "stopReason": "end_turn",
            "output": {"message": {"role": "assistant", "content": [
                {"text": "```yaml\n"}, {"reasoningContent": {"redactedContent": b"opaque"}},
                {"text": "answer: yes\n```\n"},
            ]}},
        }
        self.assertEqual(call_llm("prompt"), "```yaml\nanswer: yes\n```\n")
        self.assertEqual(self.client_factory.call_args.args, ("bedrock-runtime",))
        config = self.client_factory.call_args.kwargs["config"]
        self.assertEqual((config.connect_timeout, config.read_timeout), (42, 42))
        self.assertEqual(config.retries["total_max_attempts"], 1)
        self.client.converse.assert_called_once_with(
            modelId="global.example",
            messages=[{"role": "user", "content": [{"text": "prompt"}]}],
            inferenceConfig={"maxTokens": 1234},
        )
        self.client.close.assert_called_once()

    def test_rejects_unusable_answers_even_with_partial_text(self):
        for reason, content, error in [
            ("max_tokens", [{"text": "partial"}], "max_tokens"),
            ("content_filtered", [{"text": "partial"}], "content_filtered"),
            ("guardrail_intervened", [{"text": "partial"}], "guardrail_intervened"),
            ("end_turn", [{"text": "   "}], "empty"),
            ("end_turn", [{"text": "valid"}, {"text": 42}], "malformed"),
            ("end_turn", None, "malformed"),
        ]:
            with self.subTest(reason=reason, content=content):
                self.client.converse.return_value = {
                    "stopReason": reason,
                    "output": {"message": {"role": "assistant", "content": content}},
                }
                with self.assertRaisesRegex(RuntimeError, error):
                    call_llm("prompt")

    def test_sanitizes_service_error_and_does_not_retry(self):
        self.client.converse.side_effect = ClientError(
            {"Error": {"Code": "ValidationException", "Message": "PRIVATE"}}, "Converse"
        )
        with self.assertRaisesRegex(RuntimeError, "ValidationException") as raised:
            call_llm("prompt")
        self.assertNotIn("PRIVATE", str(raised.exception))
        self.assertTrue(raised.exception.__suppress_context__)
        self.client.converse.assert_called_once()
        self.client.close.assert_called_once()


class CopilotTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            "LLM_PROVIDER": "copilot", "COPILOT_CLI_PATH": str(Path("copilot.exe").absolute()),
            "COPILOT_TIMEOUT_SECONDS": "12", "LLM_MAX_OUTPUT_TOKENS": "not-applicable",
            "COPILOT_GITHUB_TOKEN": "not-the-saved-login", "COPILOT_MODEL": "test-model",
            "LLM_CACHE": "1",
        }, clear=True))
        self.runtime = self.enterContext(patch("copilot.RuntimeConnection.for_spawned_stdio"))
        self.client_factory = self.enterContext(patch("copilot.CopilotClient"))
        self.client = self.client_factory.return_value
        self.client.start = AsyncMock()
        self.client.stop = AsyncMock()
        self.session = MagicMock()
        self.session.send_and_wait = AsyncMock()
        self.client.create_session = AsyncMock(return_value=self.session)
        self.enterContext(patch("utils.call_llm._cache_get", side_effect=AssertionError("read cache")))
        self.enterContext(patch("utils.call_llm._cache_put", side_effect=AssertionError("wrote cache")))

    def test_preserves_text_and_isolates_every_call(self):
        text = "```yaml\nanswer: yes\n```\n"
        self.session.send_and_wait.return_value = SimpleNamespace(data=SimpleNamespace(content=text))
        self.assertEqual(call_llm("first"), text)
        self.assertEqual(call_llm("second"), text)
        self.assertEqual(self.client_factory.call_count, 2)
        self.assertEqual(self.client_factory.call_args.kwargs["mode"], "empty")
        self.assertEqual(self.client_factory.call_args.kwargs["github"], {"use_logged_in_user": True})
        first, second = [call.kwargs for call in self.runtime.call_args_list]
        self.assertEqual(first["path"], os.environ["COPILOT_CLI_PATH"])
        self.assertNotIn("COPILOT_GITHUB_TOKEN", first["env"])
        self.assertEqual(first["working_directory"], first["base_directory"])
        self.assertNotEqual(first["base_directory"], second["base_directory"])
        self.assertFalse(Path(second["base_directory"]).exists())
        config = self.client.create_session.call_args.kwargs
        self.assertEqual(config["model"], "test-model")
        self.assertEqual(config["tools"], {"available_tools": []})
        self.assertFalse(config["enable_config_discovery"])
        self.session.send_and_wait.assert_awaited_with("second", timeout=12)
        self.assertEqual(self.client.stop.await_count, 2)

    def test_empty_and_sdk_errors_are_explicit_and_cleanup_runs(self):
        self.session.send_and_wait.return_value = None
        with self.assertRaisesRegex(RuntimeError, "no assistant text"):
            call_llm("prompt")
        self.session.send_and_wait.side_effect = Exception("PRIVATE")
        with self.assertRaisesRegex(RuntimeError, "Copilot.*request") as raised:
            call_llm("prompt")
        self.assertNotIn("PRIVATE", str(raised.exception))
        self.assertEqual(self.client.stop.await_count, 2)

    def test_startup_timeout_stops_client_without_sending(self):
        self.client.start.side_effect = TimeoutError("PRIVATE")
        with self.assertRaisesRegex(RuntimeError, "Copilot.*timed out"):
            call_llm("prompt")
        self.client.stop.assert_awaited_once()
        self.session.send_and_wait.assert_not_awaited()

    def test_running_loop_fails_before_starting_runtime(self):
        async def already_running():
            with self.assertRaisesRegex(RuntimeError, "event loop"):
                call_llm("prompt")

        asyncio.run(already_running())
        self.client_factory.assert_not_called()


class ExistingProviderTests(unittest.TestCase):
    def test_key_autodetection_and_cache_hit_precede_sdk_and_cap(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_API_KEY": "test", "OPENAI_API_KEY": "test",
            "LLM_MAX_OUTPUT_TOKENS": "unused-on-cache-hit",
        }, clear=True), patch("utils.call_llm._cache_get", return_value="cached") as cache:
            self.assertEqual(call_llm("prompt"), "cached")
        cache.assert_called_once_with("anthropic", "claude-sonnet-4-6", "prompt")
