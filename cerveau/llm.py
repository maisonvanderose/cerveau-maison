"""One way to talk to any LLM: Gemini, Groq, OpenAI, Grok or Claude.

The rest of the project only knows three methods: add_user(), step(),
add_tool_results(). Changing providers is one choice in the app's dropdown. That's the "LLM abstraction" Koïno asked for.

Two adapters cover everything:
- OpenAIChat: the OpenAI format, which Gemini, Groq, OpenAI and xAI all speak.
- ClaudeChat: Anthropic's own SDK and format.
"""
import json
import os
import sys
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()  # reads the .env file at the project root into os.environ

PROVIDERS = {
    "gemini": {
        "label": "Gemini 3.5 Flash-Lite (Google, free)",
        "kind": "openai",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_env": "GEMINI_API_KEY",
        "model": "gemini-3.5-flash-lite",  # bench 25 Dec (notes/bench_gemini.py): 2.6 s; 3.5 Flash 43 s, 3.8 Flash 503
        "reasoning_effort": "minimal",  # Gemini 3.x thinks a lot by default: too slow with several tool rounds
    },
    "groq": {
        "label": "GPT-OSS 120B via Groq (free)",
        "kind": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY",
        "model": "openai/gpt-oss-120b",
    },
    "claude": {
        "label": "Claude Opus 5.5 (Anthropic)",
        "kind": "anthropic",
        "key_env": "ANTHROPIC_API_KEY",
        "model": "claude-opus-5-5",
    },
    "openai": {
        "label": "GPT (OpenAI)",
        "kind": "openai",
        "base_url": None,  # None = OpenAI's own servers
        "key_env": "OPENAI_API_KEY",
        "model": "gpt-5.1",  # check with: python -m cerveau.llm models openai
    },
    "grok": {
        "label": "Grok (xAI)",
        "kind": "openai",
        "base_url": "https://api.x.ai/v1",
        "key_env": "XAI_API_KEY",
        "model": "grok-4",  # check with: python -m cerveau.llm models grok
    },
}


class LLMError(Exception):
    """Something went wrong on the provider's side (bad key, limit reached, outage)."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    text: str
    tool_calls: list = field(default_factory=list)


def available_providers():
    """The providers that have a key in .env, in the order of PROVIDERS."""
    return [name for name, cfg in PROVIDERS.items() if os.getenv(cfg["key_env"])]


def model_for(name):
    """The model to use: GEMINI_MODEL in .env wins over the default above."""
    return os.getenv(f"{name.upper()}_MODEL") or PROVIDERS[name]["model"]


def make_chat(name, system, tools):
    """Start a new conversation with provider `name`."""
    if name not in PROVIDERS:
        raise LLMError(f"Unknown provider {name!r}. Choose one of: {', '.join(PROVIDERS)}")
    cfg = PROVIDERS[name]
    key = os.getenv(cfg["key_env"])
    if not key:
        raise LLMError(f"No {cfg['key_env']} in .env")
    if cfg["kind"] == "anthropic":
        return ClaudeChat(key, model_for(name), system, tools)
    return OpenAIChat(key, cfg["base_url"], model_for(name), system, tools, cfg.get("reasoning_effort"))


# ---------------------------------------------------------------------------
# Adapter 1: the OpenAI format (Gemini, Groq, OpenAI, Grok)
# ---------------------------------------------------------------------------
class OpenAIChat:
    def __init__(self, key, base_url, model, system, tools, reasoning_effort=None):
        import openai
        self.openai = openai
        # 30 s, no silent retry: in a demo, a stuck answer must fail fast, not freeze the screen.
        self.client = openai.OpenAI(api_key=key, base_url=base_url, timeout=30, max_retries=0)
        self.reasoning_effort = reasoning_effort
        self.model = model
        self.tools = [{"type": "function", "function": t} for t in tools]
        self.messages = [{"role": "system", "content": system}]

    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})

    def step(self):
        try:
            extra = {"tools": self.tools} if self.tools else {}  # some providers refuse an empty list
            if self.reasoning_effort:
                extra["reasoning_effort"] = self.reasoning_effort
            try:
                response = self.client.chat.completions.create(
                    model=self.model, messages=self.messages, **extra,
                )
            except self.openai.BadRequestError as e:
                # Groq checks the model's tool call itself and refuses a malformed one (400).
                # The model usually gets it right on a second try, so retry once.
                if "tool call validation" not in str(e).lower():
                    raise
                response = self.client.chat.completions.create(
                    model=self.model, messages=self.messages, **extra,
                )
        except self.openai.RateLimitError:
            raise LLMError("Limite de requêtes atteinte. Attends une minute ou change de modèle.")
        except self.openai.AuthenticationError:
            raise LLMError("Clé API refusée. Vérifie la clé dans .env.")
        except self.openai.APITimeoutError:
            raise LLMError("Le modèle met trop de temps à répondre. Réessaie ou change de modèle.")
        except self.openai.InternalServerError:  # 500, 503: the provider's servers, not our code
            raise LLMError("Le service de ce modèle est indisponible pour le moment. Réessaie ou change de modèle.")
        except self.openai.APIError as e:
            raise LLMError(f"Erreur du fournisseur : {e}")

        message = response.choices[0].message
        calls, raw_calls = [], []
        for n, tc in enumerate(message.tool_calls or []):
            raw = tc.model_dump(exclude_none=True)  # keeps provider extras (Gemini's thought signature)
            raw["id"] = tc.id or f"call_{len(self.messages)}_{n}"
            raw_calls.append(raw)
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {"_invalid_json": tc.function.arguments}
            calls.append(ToolCall(raw["id"], tc.function.name, args))

        # Keep the assistant's turn in the history, exactly as the provider needs it back.
        turn = {"role": "assistant", "content": message.content}
        if raw_calls:
            turn["tool_calls"] = raw_calls
        self.messages.append(turn)
        return Reply(message.content or "", calls)

    def add_tool_results(self, results):
        for call, content in results:
            self.messages.append({"role": "tool", "tool_call_id": call.id, "content": content})


# ---------------------------------------------------------------------------
# Adapter 2: Claude (Anthropic SDK)
# ---------------------------------------------------------------------------
class ClaudeChat:
    def __init__(self, key, model, system, tools):
        import anthropic
        self.anthropic = anthropic
        self.client = anthropic.Anthropic(api_key=key)
        self.model = model
        self.system = system
        self.tools = [{"name": t["name"], "description": t["description"],
                       "input_schema": t["parameters"]} for t in tools]
        self.messages = []

    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})

    def step(self):
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=self.system,
                tools=self.tools,
                messages=self.messages,
                output_config={"effort": "medium"},
                # If Claude declines for safety reasons, the API retries on another model.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except self.anthropic.RateLimitError:
            raise LLMError("Limite de requêtes atteinte. Attends une minute ou change de modèle.")
        except self.anthropic.AuthenticationError:
            raise LLMError("Clé API refusée. Vérifie la clé dans .env.")
        except self.anthropic.APIError as e:
            raise LLMError(f"Erreur du fournisseur : {e}")

        if response.stop_reason == "refusal":
            # Nothing is added to the history, so the conversation can go on.
            return Reply("Le modèle a refusé cette demande. Reformule-la ou change de modèle.")

        # Send back ALL of Claude's content next time (thinking blocks included).
        self.messages.append({"role": "assistant", "content": response.content})
        text = "".join(b.text for b in response.content if b.type == "text")
        calls = [ToolCall(b.id, b.name, b.input) for b in response.content if b.type == "tool_use"]
        return Reply(text, calls)

    def add_tool_results(self, results):
        # Claude wants every result of one turn in ONE user message.
        self.messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call.id, "content": content}
            for call, content in results
        ]})


# ---------------------------------------------------------------------------
# Quick checks from the terminal:
#   python -m cerveau.llm ping gemini     -> one tiny real call
#   python -m cerveau.llm models gemini   -> the model ids your key can use
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    command, name = sys.argv[1], sys.argv[2]
    if command == "ping":
        chat = make_chat(name, "Réponds en une phrase courte.", [])
        chat.add_user("Dis bonjour à la Maison Vanderose.")
        print(f"{name} ({model_for(name)}): {chat.step().text}")
    elif command == "models":
        import openai
        cfg = PROVIDERS[name]
        if cfg["kind"] == "anthropic":
            import anthropic
            ids = [m.id for m in anthropic.Anthropic(api_key=os.getenv(cfg["key_env"])).models.list()]
        else:
            client = openai.OpenAI(api_key=os.getenv(cfg["key_env"]), base_url=cfg["base_url"])
            ids = [m.id for m in client.models.list()]
        print("\n".join(sorted(ids)))