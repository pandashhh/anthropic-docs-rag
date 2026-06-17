# Claude Models — Complete Guide

Anthropic offers three tiers of Claude models, each optimized for different use cases. All models share the same API interface but differ in capability, speed, and cost.

---

## Current Model Family (Claude 4.x / 3.5)

### Claude Haiku 4.5 — Speed and Economy

**API name:** `claude-haiku-4-5-20251001`

The fastest and most cost-efficient Claude model, designed for high-throughput applications where response time and cost per token are the primary constraints.

**Strengths:**
- Sub-second response times for short inputs
- Handles classification, extraction, and routing tasks extremely well
- Ideal as a sub-agent in multi-agent workflows
- Suitable for real-time applications like autocomplete or chat suggestions
- Very low cost enables high-volume processing

**Context window:** 200,000 tokens (~150,000 words)

**Pricing (approximate):**
- Input: $0.80 per million tokens
- Output: $4.00 per million tokens
- Prompt cache write: $1.00 per million tokens
- Prompt cache read: $0.08 per million tokens

**When to use Haiku:**
- Classifying customer support tickets
- Extracting structured data from large volumes of documents
- Providing quick autocomplete suggestions
- Simple question answering with well-scoped context
- As a fast filter before routing to a more capable model

---

### Claude Sonnet 4.6 — Recommended Default

**API name:** `claude-sonnet-4-6`

The best balance of intelligence, speed, and cost. Claude Sonnet 4.6 is the recommended model for the vast majority of production applications.

**Strengths:**
- Excellent coding capabilities — writes, reviews, and debugs complex code
- Strong reasoning and analysis
- Handles nuanced instructions reliably
- Fast enough for interactive applications (2–5s typical response)
- Significantly cheaper than Opus while delivering comparable quality for most tasks

**Context window:** 200,000 tokens

**Pricing (approximate):**
- Input: $3.00 per million tokens
- Output: $15.00 per million tokens
- Prompt cache write: $3.75 per million tokens
- Prompt cache read: $0.30 per million tokens

**When to use Sonnet:**
- Production chatbots and assistants
- RAG systems where quality matters
- Code generation and review
- Document summarization and analysis
- Tool use and agentic workflows
- Any application where you need good results at a reasonable cost

---

### Claude Opus 4.7 — Maximum Intelligence

**API name:** `claude-opus-4-7`

The most capable Claude model, optimized for complex tasks that require deep reasoning, nuanced understanding, and high-quality output.

**Strengths:**
- Top performance on complex reasoning, mathematics, and science
- Best at following nuanced, multi-step instructions precisely
- Excels at creative writing that requires long-range coherence
- Ideal for tasks where quality is paramount regardless of cost
- Best for agentic loops with many steps and decisions

**Context window:** 200,000 tokens

**Pricing (approximate):**
- Input: $15.00 per million tokens
- Output: $75.00 per million tokens
- Prompt cache write: $18.75 per million tokens
- Prompt cache read: $1.50 per million tokens

**When to use Opus:**
- Highly complex research or analysis tasks
- Long-form creative writing requiring consistency
- Multi-step autonomous agents
- Mathematical proofs or rigorous logical reasoning
- Tasks where you can batch offline and quality > latency

---

## Model Selection Decision Tree

```
Is response time critical (< 1 second)?
  YES → Haiku

Is the task simple (classify, extract, route, summarize short text)?
  YES → Haiku

Is cost per request a primary constraint (> 10k requests/day)?
  YES → Haiku for simple tasks, Sonnet for complex

Is this a production application needing good quality?
  YES → Sonnet (default choice)

Does the task involve deep reasoning, complex code, or nuanced writing?
  YES → Sonnet first; upgrade to Opus if results are insufficient

Is this a batch job where you can trade time for quality?
  YES → Opus
```

---

## Capability Comparison

| Capability | Haiku 4.5 | Sonnet 4.6 | Opus 4.7 |
|------------|-----------|------------|----------|
| Speed | Fastest | Fast | Medium |
| Cost | Lowest | Medium | Highest |
| Coding | Good | Very good | Excellent |
| Reasoning | Basic | Strong | Strongest |
| Long-form writing | Basic | Good | Excellent |
| Instruction following | Good | Very good | Excellent |
| Tool use | Good | Very good | Excellent |
| Context utilization | Good | Very good | Excellent |

---

## Context Window Details

All current Claude models support a **200,000 token context window**. To put this in perspective:

| Content type | Approximate size |
|---|---|
| Tokens | 200,000 |
| English words | ~150,000 |
| Pages of text | ~500 pages |
| Lines of code | ~10,000–15,000 lines |
| Books | ~2–3 average novels |

**Important:** The context window covers *both* input and output. If you send 190,000 input tokens, Claude can only generate up to 10,000 output tokens (though `max_tokens` still caps the output independently).

---

## Extended Thinking

Available on Sonnet 4.6 and Opus 4.7, Extended Thinking lets Claude show its reasoning process before producing a final answer. This is especially useful for complex math, science, and multi-step logic problems.

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=16000,
    thinking={
        "type": "enabled",
        "budget_tokens": 10000  # tokens Claude can use for internal reasoning
    },
    messages=[{"role": "user", "content": "Solve this step by step: ..."}]
)

# Response contains both thinking blocks and the final answer
for block in response.content:
    if block.type == "thinking":
        print(f"Thinking: {block.thinking}")
    elif block.type == "text":
        print(f"Answer: {block.text}")
```

---

## Legacy Models (Being Deprecated)

These models still work but should be migrated to current versions:

| Legacy model | Current replacement |
|---|---|
| `claude-3-opus-20240229` | `claude-opus-4-7` |
| `claude-3-5-sonnet-20241022` | `claude-sonnet-4-6` |
| `claude-3-5-haiku-20241022` | `claude-haiku-4-5-20251001` |
| `claude-3-haiku-20240307` | `claude-haiku-4-5-20251001` |
| `claude-3-sonnet-20240229` | `claude-sonnet-4-6` |

Current generation models offer better performance at the same or lower cost — there is no reason to stay on legacy models.

---

## Choosing Between Models in Practice

### For a RAG system (like this project)
- **Embeddings:** Local HuggingFace model (no Anthropic model needed)
- **Answer generation:** `claude-sonnet-4-6` — best cost/quality trade-off for Q&A

### For a chatbot
- **Simple FAQ bot:** `claude-haiku-4-5-20251001`
- **General assistant:** `claude-sonnet-4-6`
- **Research assistant with complex queries:** `claude-opus-4-7`

### For code generation
- **Autocomplete / small snippets:** `claude-haiku-4-5-20251001`
- **Full function/class generation:** `claude-sonnet-4-6`
- **Complex refactoring / architecture:** `claude-opus-4-7`

### For document processing at scale
- Use `claude-haiku-4-5-20251001` with the **Batch API** (50% cost reduction) for high-volume offline jobs
