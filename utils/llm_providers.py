"""Opt-in text providers that use an existing sign-in rather than an LLM key."""
import asyncio
import os
from tempfile import TemporaryDirectory


def _positive_int(name: str, default: int) -> int:
    try:
        value = int(os.environ.get(name, str(default)))
        if value > 0:
            return value
    except ValueError:
        pass
    raise RuntimeError(f"{name} must be a positive integer.") from None


_BEDROCK_STOP_ERRORS = {
    "max_tokens": "increase LLM_MAX_OUTPUT_TOKENS or shorten the requested output",
    "model_context_window_exceeded": "shorten the prompt",
    "content_filtered": "the model filtered the reply",
    "guardrail_intervened": "a guardrail intervened",
    "malformed_model_output": "the model produced malformed output",
    "malformed_tool_use": "the model produced a malformed tool call",
    "tool_use": "tool calls are not supported",
}

_BEDROCK_SERVICE_ERRORS = {
    "AccessDeniedException": "check IAM permissions and model access",
    "ExpiredTokenException": "refresh your AWS sign-in",
    "ModelErrorException": "the model failed to process the request",
    "ModelNotReadyException": "the model is not ready",
    "ModelTimeoutException": "the model timed out",
    "ResourceNotFoundException": "check BEDROCK_MODEL and the AWS region",
    "ServiceUnavailableException": "the service is unavailable",
    "ThrottlingException": "the service throttled the request",
    "ValidationException": "check the model, region, prompt size and output cap",
}


def _bedrock_message(reply: object) -> list[object]:
    if not isinstance(reply, dict):
        raise RuntimeError("Bedrock returned a malformed Converse reply.")
    reason = reply.get("stopReason")
    if reason not in ("end_turn", "stop_sequence"):
        if isinstance(reason, str) and reason in _BEDROCK_STOP_ERRORS:
            raise RuntimeError(f"Bedrock stopped with {reason}: {_BEDROCK_STOP_ERRORS[reason]}.")
        raise RuntimeError("Bedrock returned a missing or unsupported Converse stop reason.")
    output = reply.get("output")
    message = output.get("message") if isinstance(output, dict) else None
    if isinstance(message, dict) and message.get("role") == "assistant":
        content = message.get("content")
        if isinstance(content, list):
            return content
    raise RuntimeError("Bedrock returned a malformed Converse assistant message.")


def _bedrock_text(blocks: list[object]) -> str:
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, dict) and len(block) == 1:
            text = block.get("text")
            if isinstance(text, str):
                parts.append(text)
                continue
            reasoning = block.get("reasoningContent")
            if isinstance(reasoning, dict) and reasoning:
                continue
        raise RuntimeError("Bedrock returned a malformed or unsupported Converse content block.")

    text = "".join(parts)
    if not text.strip():
        raise RuntimeError("Bedrock returned empty assistant text.")
    return text


def _bedrock_service_error(code: object) -> RuntimeError:
    if isinstance(code, str) and code in _BEDROCK_SERVICE_ERRORS:
        return RuntimeError(f"Bedrock Converse failed ({code}): {_BEDROCK_SERVICE_ERRORS[code]}.")
    return RuntimeError("Bedrock Converse was rejected by AWS; check AWS configuration and model access.")


def call_bedrock(prompt: str) -> str:
    model = os.environ.get("BEDROCK_MODEL", "").strip()
    if not model:
        raise RuntimeError("BEDROCK_MODEL must be set to a Converse model or inference profile ID.")
    timeout = _positive_int("BEDROCK_TIMEOUT_SECONDS", 180)
    max_tokens = _positive_int("LLM_MAX_OUTPUT_TOKENS", 16384)
    try:
        import boto3
        from botocore.config import Config
        from botocore.exceptions import BotoCoreError, ClientError, ConnectTimeoutError, ReadTimeoutError
    except ImportError:
        raise RuntimeError("Bedrock requires boto3; install it as described in the README.") from None

    try:
        client = boto3.client("bedrock-runtime", config=Config(
            connect_timeout=timeout, read_timeout=timeout,
            retries={"total_max_attempts": 1, "mode": "standard"},
        ))
        try:
            reply = client.converse(
                modelId=model,
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": max_tokens},
            )
        finally:
            client.close()
    except (ConnectTimeoutError, ReadTimeoutError):
        raise RuntimeError("Bedrock Converse timed out; check BEDROCK_TIMEOUT_SECONDS.") from None
    except ClientError as exc:
        raise _bedrock_service_error(exc.response.get("Error", {}).get("Code")) from None
    except BotoCoreError as exc:
        raise RuntimeError(
            f"Bedrock SDK failed ({type(exc).__name__}); check AWS sign-in, region and connectivity."
        ) from None

    return _bedrock_text(_bedrock_message(reply))


async def _request_copilot(prompt: str, timeout: int, directory: str) -> object:
    try:
        from copilot import CopilotClient, RuntimeConnection
    except ImportError:
        raise RuntimeError("Copilot requires microsoft-copilot-sdk; see the README for setup.") from None

    env = os.environ.copy()
    for name in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        env.pop(name, None)
    runtime = RuntimeConnection.for_spawned_stdio(
        path=os.environ.get("COPILOT_CLI_PATH") or None,
        working_directory=directory, base_directory=directory, env=env,
    )
    client = CopilotClient(mode="empty", runtime=runtime, github={"use_logged_in_user": True})
    try:
        await asyncio.wait_for(client.start(), timeout)
        session = await asyncio.wait_for(client.create_session(
            model=os.environ.get("COPILOT_MODEL") or None,
            working_directory=directory,
            tools={"available_tools": []},
            enable_config_discovery=False,
        ), timeout)
        event = await session.send_and_wait(prompt, timeout=timeout)
        return getattr(event.data, "content", None) if event is not None else None
    except TimeoutError:
        raise RuntimeError("Copilot SDK timed out; check COPILOT_TIMEOUT_SECONDS.") from None
    except Exception:
        # The SDK may raise a plain Exception containing server-supplied text.
        raise RuntimeError(
            "Copilot SDK request failed; check Copilot sign-in, model access, and runtime compatibility."
        ) from None
    finally:
        try:
            # stop() releases active sessions with a bounded detach before shutting down.
            await client.stop()
        except Exception:
            raise RuntimeError("Copilot SDK could not shut down its runtime cleanly.") from None


def call_copilot(prompt: str) -> str:
    timeout = _positive_int("COPILOT_TIMEOUT_SECONDS", 180)
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:
        raise RuntimeError("Call the synchronous Copilot wrapper outside an active event loop.")

    with TemporaryDirectory(prefix="codebase-copilot-") as directory:
        text = asyncio.run(_request_copilot(prompt, timeout, directory))
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("Copilot SDK returned no assistant text.")
    return text
