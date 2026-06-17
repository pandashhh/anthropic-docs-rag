# Prompt Engineering Best Practices for Claude

Effective prompting is the single most impactful skill when working with Claude. Well-crafted prompts reliably produce better results than switching to a larger model.

---

## System Prompts

The system prompt establishes Claude's role, behavior, constraints, and persona for the entire conversation. It is processed before any user message and persists across all turns.

### Structure of an effective system prompt

```python
import anthropic

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    system="""You are a senior Python engineer specializing in data pipelines and async systems.

Your responses must:
- Always include type hints and docstrings
- Prefer async/await for I/O-bound operations
- Point out potential performance bottlenecks
- Format code with black-compatible style

When you are uncertain, say so explicitly rather than guessing.""",
    messages=[{"role": "user", "content": "How should I read 10,000 JSON files?"}]
)
```

### System prompt best practices

**Define role precisely.** "You are a helpful assistant" is weak. "You are a financial analyst specializing in equity research" is specific and activates relevant domain knowledge.

**Enumerate behavioral rules.** Use bullet points for explicit constraints — what Claude should always do, what it should never do, and how it should handle edge cases.

**Specify output format.** Tell Claude exactly how you want responses structured (markdown, JSON, bullet points, prose). This is especially important for downstream parsing.

**Set the tone.** Academic, casual, technical, empathetic — define it explicitly. Claude adapts well to different communication styles.

---

## Few-Shot Examples

Rather than describing what good output looks like, show it. Few-shot examples (also called in-context learning) are one of the most reliable techniques for getting consistent output.

### When to use few-shot

- Classification tasks with many categories
- Extracting data into a specific JSON schema
- Maintaining a consistent tone or style
- Tasks where "show don't tell" is clearer than rules

### Example: Sentiment classification

```python
prompt = """Classify the sentiment of customer reviews as POSITIVE, NEGATIVE, or NEUTRAL.

Review: "Shipping was fast and the product works perfectly!"
Sentiment: POSITIVE

Review: "Item arrived broken and customer service ignored my emails."
Sentiment: NEGATIVE

Review: "Package arrived on Tuesday as expected."
Sentiment: NEUTRAL

Review: "The battery life is shorter than advertised but the screen quality is excellent."
Sentiment:"""
```

Claude will complete the final example following the demonstrated pattern. Aim for 3–5 diverse examples covering edge cases — a single example may not generalize.

### Example: Structured data extraction

```python
prompt = """Extract product information as JSON.

Text: "The Nike Air Max 90 in size 10 is available for $130."
JSON: {"brand": "Nike", "model": "Air Max 90", "size": 10, "price": 130, "currency": "USD"}

Text: "Adidas Ultraboost 23, women's size 8, currently $180 USD."
JSON: {"brand": "Adidas", "model": "Ultraboost 23", "size": 8, "price": 180, "currency": "USD"}

Text: "On sale: New Balance 990v6 (M size 11) for $175."
JSON:"""
```

---

## Chain of Thought (CoT)

Chain of Thought prompting instructs Claude to reason through a problem step by step before producing a final answer. This significantly improves accuracy for math, logic, and multi-step reasoning tasks.

### Basic CoT

```python
# Without CoT — may jump to wrong answer
"What is 15% of 847?"

# With CoT — higher accuracy
"What is 15% of 847? Think step by step."
```

### Structured CoT

```python
prompt = """Analyze this Python function for bugs and security issues.

<code>
def get_user(user_id):
    query = f"SELECT * FROM users WHERE id = {user_id}"
    return db.execute(query).fetchone()
</code>

Follow this analysis process:
1. Identify all potential bugs or errors
2. Identify all security vulnerabilities
3. Assess severity of each issue (Critical/High/Medium/Low)
4. Provide a corrected version

Work through each step carefully before writing the corrected code."""
```

### When to use CoT

- Mathematical calculations
- Multi-step logic or planning
- Code debugging where the chain of reasoning matters
- Complex decisions with tradeoffs

**Important:** CoT increases output token usage. For simple tasks (classification, extraction), CoT adds cost without benefit.

---

## XML Tags for Structure

Claude is trained to understand XML tags as structural delimiters. Using tags makes prompts unambiguous, especially when mixing instructions with data.

### Separating context from instructions

```python
prompt = """You are analyzing customer feedback for a software product.

<feedback>
The onboarding flow is confusing. I spent 30 minutes trying to find where to add 
team members. Once I found it, the interface made sense, but the discoverability 
is very poor. The core features work well once you learn them.
</feedback>

<task>
1. Identify the main pain point
2. Classify severity: Critical / High / Medium / Low
3. Suggest one specific UX improvement
</task>

<output_format>
Pain point: [one sentence]
Severity: [level]
Suggestion: [one specific, actionable change]
</output_format>"""
```

### Common XML tag patterns

```xml
<!-- Injecting documents -->
<document>...</document>
<context>...</context>
<reference>...</reference>

<!-- Separating multiple inputs -->
<document_1>...</document_1>
<document_2>...</document_2>

<!-- Framing the task -->
<instructions>...</instructions>
<task>...</task>

<!-- Defining output -->
<output_format>...</output_format>
<example_output>...</example_output>

<!-- Few-shot examples -->
<example>
<input>...</input>
<output>...</output>
</example>
```

XML tags prevent Claude from confusing user-provided data (which might contain instructions) with your actual instructions — a technique for mitigating prompt injection.

---

## Structured Output

For applications that parse Claude's responses programmatically, enforce a specific output format.

### JSON output

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=512,
    messages=[{
        "role": "user",
        "content": """Extract the following fields from this text and return valid JSON only.
        No explanation, no markdown, just the JSON object.
        
        Fields: name (string), age (integer), email (string), active (boolean)
        
        Text: John Smith is 34 years old. Reach him at john@example.com. 
              His account is currently active."""
    }]
)
# Response: {"name": "John Smith", "age": 34, "email": "john@example.com", "active": true}
```

### Prefilling the assistant turn

You can start Claude's response yourself to steer its format:

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=512,
    messages=[
        {"role": "user", "content": "List the three most important Python features."},
        {"role": "assistant", "content": "```json\n["}  # Force JSON array start
    ]
)
# Claude continues from where you left off
```

---

## Negative Examples — What Not to Do

Understanding common mistakes prevents them:

| Bad prompt | Problem | Better |
|---|---|---|
| "Help me with my code" | Too vague | "Debug this Python function that raises KeyError on line 12" |
| "Don't give a long answer" | Negative constraint is ambiguous | "Answer in 2–3 sentences maximum" |
| "Be creative and also be precise" | Contradictory goals | Pick one, or specify when each applies |
| Putting instructions after long context | Claude may underweight late instructions | Instructions first, then context |
| "Translate to German unless it's a name" | Too many edge cases inline | Use a system prompt to define all rules |

---

## Prompt Optimization Workflow

1. **Start simple** — write the minimal prompt that describes the task
2. **Test on 5–10 diverse examples** including edge cases
3. **Identify failure modes** — what does Claude get wrong?
4. **Add specificity** — address each failure mode with explicit rules or examples
5. **Measure** — count errors on a held-out test set
6. **Iterate** — repeat until acceptable quality

Avoid over-engineering prompts for hypothetical failures. Fix real failures from real test cases.
