# Anthropic Messages API — Complete Reference

The Messages API is the primary interface for interacting with Claude. It follows a conversational turn-based structure where you send a list of messages and receive a response.

## Endpoint

```
POST https://api.anthropic.com/v1/messages
```

Required headers:
```
x-api-key: YOUR_API_KEY
anthropic-version: 2023-06-01
content-type: application/json
```

---

## All Request Parameters

### Required Parameters

**`model`** (string)
The Claude model to use. Current model IDs:
- `claude-haiku-4-5-20251001` — fastest, most affordable
- `claude-sonnet-4-6` — best balance of speed and capability
- `claude-opus-4-7` — most powerful, highest cost

**`max_tokens`** (integer)
Maximum number of tokens to generate in the response. Does not guarantee that many tokens will be generated — generation stops naturally at `end_turn`. Range: 1–8192 (up to 32768 for Opus with the `anthropic-beta: max-tokens-3-5-sonnet-2024-07-15` header).

**`messages`** (array)
An ordered list of conversation turns. Each turn is an object with:
- `role`: `"user"` or `"assistant"`
- `content`: string or array of content blocks

The array must alternate between `user` and `assistant` roles and must start with a `user` message.

```python
messages = [
    {"role": "user", "content": "What is the capital of France?"},
    {"role": "assistant", "content": "The capital of France is Paris."},
    {"role": "user", "content": "What is its population?"}
]
```

### Optional Parameters

**`system`** (string or array)
System prompt — sets context, persona, and behavioral guidelines for Claude. Processed before any user message.

```python
system = "You are a helpful Python expert. Always include type hints in code examples."
```

As an array with cache control:
```python
system = [
    {"type": "text", "text": "You are a helpful assistant.", "cache_control": {"type": "ephemeral"}}
]
```

**`temperature`** (float, 0.0–1.0, default 1.0)
Controls randomness of outputs. Lower values produce more deterministic responses; higher values produce more varied and creative outputs.
- `0.0`: fully deterministic, best for classification, extraction, code
- `0.7`: balanced, suitable for most tasks
- `1.0`: most varied, best for creative writing, brainstorming

**`top_p`** (float, 0.0–1.0)
Nucleus sampling — limits token selection to the smallest set of tokens whose cumulative probability exceeds `top_p`. Mutually exclusive with `top_k`; use one or neither.

**`top_k`** (integer)
Limits token selection to the top K most likely tokens at each step. Values between 1–1000.

**`stop_sequences`** (array of strings)
Up to 8192 custom stop sequences. When Claude generates any of these strings, generation halts and `stop_reason` is set to `"stop_sequence"`.

```python
stop_sequences = ["</answer>", "STOP", "\n\nHuman:"]
```

**`stream`** (boolean, default false)
If `true`, returns a stream of server-sent events instead of a single response object.

**`tools`** (array)
List of tool definitions for function calling. Each tool has `name`, `description`, and `input_schema` (JSON Schema).

**`tool_choice`** (object)
Controls how Claude selects tools:
- `{"type": "auto"}` — Claude decides (default)
- `{"type": "any"}` — must use a tool
- `{"type": "tool", "name": "tool_name"}` — must use this specific tool
- `{"type": "none"}` — no tools allowed

**`metadata`** (object)
Optional metadata for the request. Use `user_id` to associate requests with end users for abuse prevention:
```python
metadata = {"user_id": "user_abc123"}
```

---

## Content Block Types

Messages can contain multiple content blocks of different types:

```python
# Text block
{"type": "text", "text": "What is in this image?"}

# Image block (base64)
{
    "type": "image",
    "source": {
        "type": "base64",
        "media_type": "image/jpeg",
        "data": "<base64_encoded_data>"
    }
}

# Image block (URL)
{
    "type": "image",
    "source": {
        "type": "url",
        "url": "https://example.com/photo.jpg"
    }
}

# Document block (PDF, plain text, etc.)
{
    "type": "document",
    "source": {
        "type": "base64",
        "media_type": "application/pdf",
        "data": "<base64_pdf_data>"
    }
}
```

---

## Response Object

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello"}]
)

response.id              # "msg_01XFDUDYJgAACzvnptvVoYEL"
response.type            # "message"
response.role            # "assistant"
response.model           # "claude-sonnet-4-6"
response.content         # List of content blocks
response.stop_reason     # "end_turn" | "max_tokens" | "stop_sequence" | "tool_use"
response.stop_sequence   # The matched stop sequence, if applicable

# Accessing text
response.content[0].text         # The generated text
response.content[0].type         # "text"

# Token usage
response.usage.input_tokens        # Tokens in the request
response.usage.output_tokens       # Tokens generated
response.usage.cache_creation_input_tokens   # Tokens written to cache
response.usage.cache_read_input_tokens       # Tokens read from cache
```

---

## Complete Python Example

```python
import anthropic

client = anthropic.Anthropic(api_key="sk-ant-...")

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=2048,
    temperature=0.7,
    system="You are a concise technical assistant. Reply in bullet points.",
    stop_sequences=["---"],
    messages=[
        {"role": "user", "content": "List the key features of Python 3.12"},
        {"role": "assistant", "content": "Here are the key features:"},
        {"role": "user", "content": "Which one is most impactful for performance?"}
    ]
)

print(response.content[0].text)
print(f"Tokens used: {response.usage.input_tokens} in / {response.usage.output_tokens} out")
```

---

## Streaming

Streaming returns partial results as they are generated, improving perceived latency in user-facing applications.

### Using the Stream Context Manager (Recommended)

```python
import anthropic

client = anthropic.Anthropic()

with client.messages.stream(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Write a poem about the ocean."}]
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)

# Full response available after stream ends
final = stream.get_final_message()
print(f"\nTotal tokens: {final.usage.input_tokens + final.usage.output_tokens}")
```

### Raw Server-Sent Events

```python
with client.messages.stream(...) as stream:
    for event in stream:
        match event.type:
            case "message_start":
                print(f"Message started: {event.message.id}")
            case "content_block_delta":
                print(event.delta.text, end="")
            case "message_delta":
                print(f"\nStop reason: {event.delta.stop_reason}")
            case "message_stop":
                print("\nStream complete")
```

### Streaming with FastAPI

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import anthropic

app = FastAPI()
client = anthropic.Anthropic()

@app.post("/chat/stream")
async def stream_chat(question: str):
    def generate():
        with client.messages.stream(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": question}]
        ) as stream:
            for text in stream.text_stream:
                yield f"data: {text}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
```

---

## Error Types and Handling

```python
import anthropic
from anthropic import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    APIStatusError,
)

client = anthropic.Anthropic()

try:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}]
    )

except AuthenticationError as e:
    # HTTP 401: invalid API key
    print(f"Invalid API key: {e}")

except PermissionDeniedError as e:
    # HTTP 403: no access to the requested resource
    print(f"Permission denied: {e}")

except BadRequestError as e:
    # HTTP 400: malformed request (e.g. invalid model name, bad content)
    print(f"Invalid request: {e.message}")

except NotFoundError as e:
    # HTTP 404: resource not found
    print(f"Not found: {e}")

except RateLimitError as e:
    # HTTP 429: too many requests
    # SDK retries automatically (default: 2 retries with exponential backoff)
    print(f"Rate limit hit: {e}")

except APIConnectionError as e:
    # Network error — no HTTP response received
    print(f"Connection error: {e.__cause__}")

except APIStatusError as e:
    # Any other HTTP error
    print(f"HTTP {e.status_code}: {e.message}")
```

### Configuring Retries

```python
# Increase retries for unreliable network environments
client = anthropic.Anthropic(
    max_retries=5,      # Default: 2
    timeout=60.0,       # Default: 10 minutes total
)

# Disable retries for a single request
response = client.messages.with_options(max_retries=0).create(...)
```

---

## Prompt Caching

Add `cache_control` to reduce costs by up to 90% for repeated context:

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    system=[{
        "type": "text",
        "text": "You are a helpful assistant.\n\n" + very_long_document,
        "cache_control": {"type": "ephemeral"}
    }],
    messages=[{"role": "user", "content": "Summarize the key points."}]
)

# Check cache usage
print(response.usage.cache_creation_input_tokens)  # > 0 on first call
print(response.usage.cache_read_input_tokens)       # > 0 on subsequent calls
```

Cache TTL is 5 minutes by default. Cache reads cost 0.1× the normal input token price.

---

## Rate Limits

| Tier | Requests/min | Tokens/min | Tokens/day |
|------|-------------|------------|------------|
| Tier 1 | 50 | 40,000 | 1,000,000 |
| Tier 2 | 1,000 | 80,000 | 2,500,000 |
| Tier 3 | 2,000 | 160,000 | 5,000,000 |
| Tier 4 | 4,000 | 400,000 | Unlimited |

Rate limit headers are returned with every response:
```
anthropic-ratelimit-requests-limit
anthropic-ratelimit-requests-remaining
anthropic-ratelimit-tokens-limit
anthropic-ratelimit-tokens-remaining
anthropic-ratelimit-tokens-reset
```
