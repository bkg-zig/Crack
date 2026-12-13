# Crack Any Codebase with AI

Companion repo for the book **Crack Any Codebase with AI**.

> You don't need to understand the code. You need to understand the architecture. Mental models plus AI equals 10x faster codebase comprehension.

Each chapter ships either a small bespoke script or a PocketFlow pipeline with an equivalent agent skill file. The same prompts power both routes, so you can run the script when the repo is huge and use the skill file day to day in your agent.

## One command

The chapter workflows are also available collapsed into a single CLI:

```bash
pip install -e ".[anthropic]"
crack all /path/to/repo
```

See [`src/README.md`](src/README.md). The chapter folders are unchanged;
run them directly when following along with the book.

## Chapter map

### Part 1. The AI Toolkit

| Ch  | Title                                                        | Code                               | Format                  |
| --- | ------------------------------------------------------------ | ---------------------------------- | ----------------------- |
| 1   | The Shift. Code Is Free Now. Understanding Isn't.            | _(narrative only)_                 | .                       |
| 2   | Chat. Paste code, get answers.                               | [`ch02-chat/`](ch02-chat/)         | script                  |
| 3   | Workflow. From Ad Hoc Questions to Systematic Understanding. | [`ch03-workflow/`](ch03-workflow/) | workflow + skill (base) |
| 4   | Agent. Stop Telling AI What to Read. Let It Decide.          | [`ch04-agent/`](ch04-agent/)       | script                  |

### Part 2. Understand the Why

| Ch  | Title                                                 | Code                                           | Format           |
| --- | ----------------------------------------------------- | ---------------------------------------------- | ---------------- |
| 5   | Product Intent. Reverse Engineer the PRD.             | [`ch05-product-intent/`](ch05-product-intent/) | workflow + skill |
| 6   | Git History. Your Product Roadmap Is Already Written. | [`ch06-git-history/`](ch06-git-history/)       | workflow + skill |

### Part 3. Understand the What

| Ch  | Title                                          | Code                                       | Format           |
| --- | ---------------------------------------------- | ------------------------------------------ | ---------------- |
| 7   | Schema. A Fossilized Argument.                 | [`ch07-schema/`](ch07-schema/)             | workflow + skill |
| 8   | Interfaces. Where the Product's Verbs Live.    | [`ch08-interfaces/`](ch08-interfaces/)     | workflow + skill |
| 9   | Architecture. The Graph of Programs and Wires. | [`ch09-architecture/`](ch09-architecture/) | workflow + skill |

### Part 4. Understand the How

| Ch  | Title                                     | Code                             | Format           |
| --- | ----------------------------------------- | -------------------------------- | ---------------- |
| 10  | Backend. The Same Six Layers, Every Time. | [`ch10-backend/`](ch10-backend/) | workflow + skill |

Chapters 11 through 18 follow the same shape: one workflow, one set of prompts, one skill file.

## Install once

```bash
git clone https://github.com/zachary62/Crack-Any-Codebase-with-AI
cd Crack-Any-Codebase-with-AI

pip install -r utils/requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...   # or OPENAI_API_KEY, or GEMINI_API_KEY
```

Smoke test the LLM wrapper:

```bash
python -m utils.call_llm
# prints: ready
```

Then `cd` into any chapter directory and follow its `README.md`.

### Use an existing AWS or GitHub Copilot sign-in

Bedrock and Copilot are opt-in. In a virtual environment, install the shared
requirements above and the SDK for your chosen provider (lines are also listed
in [`utils/requirements.txt`](utils/requirements.txt)). Neither provider needs
an `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, or `GEMINI_API_KEY`.

**AWS Bedrock (PowerShell):**

```powershell
python -m pip install "boto3>=1.34.116"
$env:LLM_PROVIDER = "bedrock"
$env:AWS_PROFILE = "your-sso-profile"
$env:AWS_DEFAULT_REGION = "ca-central-1"
$env:BEDROCK_MODEL = "global.amazon.ergo-1.0" # example global inference profile
# For an SSO profile, refresh the login when needed:
aws sso login --profile $env:AWS_PROFILE
$env:BEDROCK_TIMEOUT_SECONDS = "180"
$env:LLM_MAX_OUTPUT_TOKENS = "16384"
python -m utils.call_llm
```

Bedrock uses boto3's standard region and credential chain (including AWS SSO
and IAM roles). Set `BEDROCK_MODEL` to a Converse-capable model ID or inference
profile you may invoke (`bedrock:InvokeModel`). The timeout is applied separately
to connect and read operations, not as a whole-workflow deadline. The output cap
is sent as `maxTokens`; model-specific limits still apply. The wrapper rejects
truncated, filtered and malformed answers rather than passing partial text to a
workflow. The example Ergo profile can route requests **outside Canada** despite
the Canadian endpoint and does not support `CountTokens`; choose a profile
approved for your data and do not assume there is a token-count preflight.

**GitHub Copilot (PowerShell, Python 3.11+):**

```powershell
python -m pip install "microsoft-copilot-sdk==2.0.10"
$env:LLM_PROVIDER = "copilot"
$env:COPILOT_CLI_PATH = Join-Path $env:LOCALAPPDATA "GitHubCopilotCLI\copilot.exe"
$env:COPILOT_TIMEOUT_SECONDS = "180"
# Optional: $env:COPILOT_MODEL = "a-model-enabled-for-your-account"
python -m utils.call_llm
```

Sign in to GitHub Copilot CLI first (`/login` in the CLI if needed). The
wrapper uses that saved sign-in, not GitHub token environment variables.
SDK 2.0.10 was tested with Copilot CLI 1.0.123. `COPILOT_CLI_PATH` is an
optional executable path override; without it the SDK resolves its own runtime,
which may require a download. If download certificate verification fails, fix
the trust configuration or point to an already installed compatible executable;
do not disable TLS verification. Each call starts a fresh tool-free session in
a temporary directory without repository config discovery. The timeout applies
separately to runtime startup, session creation and the response; teardown
takes additional time. `LLM_MAX_OUTPUT_TOKENS` does not apply to Copilot;
the selected model and service decide its limits.

**Privacy and cost:** Both providers send source excerpts and generated context
to a hosted service. Check your organization's data handling, residency and
provider retention policies before running on any non-public code. Bedrock
invocations incur AWS charges; Copilot uses your account's plan, model access
and usage limits. Start with a tiny synthetic repository, inspect what will be
crawled, and put output outside the input tree. Chapter 3 can send a large file
preview, resend selected source and previous chapters, and repeat calls after
workflow-level failures. A timeout does not guarantee a request was not processed
or billed. Chapter 5 text works with either provider; its optional illustration
still requires Gemini (set `CH5_NO_IMAGE=1` to explicitly skip it).

## Try it on a real repo in three commands

```bash
git clone https://github.com/karpathy/micrograd path/to/repo

cd ch03-workflow/workflow
python main.py path/to/repo --out ../output/micrograd-tour
```

You get `index.md` plus one tutorial chapter per abstraction. A sample run is checked in at [`ch03-workflow/output/micrograd-tour/`](ch03-workflow/output/micrograd-tour/).

For a smaller test that finishes in seconds, point Ch5 at the PocketFlow chat example:

```bash
cd ch05-product-intent/workflow
python main.py path/to/repo --out ../output/pocketflow-chat-prd.md
```

That writes a real one page PRD: see [`ch05-product-intent/output/pocketflow-chat-prd.md`](ch05-product-intent/output/pocketflow-chat-prd.md).

## Caching

Anthropic, OpenAI and Gemini use the existing disk response cache under
`utils/.cache/`, keyed by `sha256(provider + model + prompt)`. The directory is
gitignored. Disable with `LLM_CACHE=0`. Bedrock and Copilot never read or write
that cache, even with `LLM_CACHE=1`: incomplete structured answers should not
be replayed across retries or runs. The wrapper doesn't retry either new
provider (including boto3 Converse retries); workflow retries still apply.

## Shared utilities

Every chapter that calls an LLM imports from the same place:

```python
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from utils import call_llm, crawl
```

`utils/call_llm.py` auto-detects Anthropic, OpenAI, Gemini or OpenAI-compatible
from their API keys. Override the text provider with `LLM_PROVIDER=<name>`;
`bedrock` and `copilot` are selected only explicitly.

To run the mocked provider tests, install both optional SDKs and run
`python -m unittest discover -s tests` from the repository root. The tests do not
use credentials or make inference requests.
