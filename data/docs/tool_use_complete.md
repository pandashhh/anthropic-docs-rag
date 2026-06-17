# Tool Use (Function Calling) — Complete Guide

Tool use enables Claude to interact with external systems by generating structured function call requests. Claude decides when and which tools to use, produces structured arguments, and you execute the actual function — then return the result for Claude to reason about.

---

## Core Concept

The tool use loop has four phases:

```
1. You define tools (JSON Schema)
      ↓
2. Claude decides: "I need tool X with arguments Y"
   → Returns a tool_use content block (no execution happens)
      ↓  
3. You execute the function with Claude's arguments
      ↓
4. You return the result as a tool_result block
   → Claude generates the final answer
```

This cycle can repeat multiple times in a single conversation — Claude may call several tools sequentially or (within one response) in parallel.

---

## Defining Tools with JSON Schema

Each tool definition has three required fields:

```python
import anthropic

client = anthropic.Anthropic()

tools = [
    {
        "name": "search_products",
        "description": (
            "Search the product catalog for items matching a query. "
            "Use this tool when the user asks about product availability, "
            "prices, or specifications. Returns a list of matching products."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search terms, e.g. 'wireless headphones under $100'"
                },
                "category": {
                    "type": "string",
                    "enum": ["electronics", "clothing", "books", "home"],
                    "description": "Optional product category to filter results"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "default": 10
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_inventory",
        "description": "Check current stock levels for a specific product ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "The unique product identifier"
                }
            },
            "required": ["product_id"]
        }
    }
]
```

### JSON Schema Types Reference

```python
# String
{"type": "string", "description": "...", "minLength": 1, "maxLength": 100}

# Integer or number
{"type": "integer", "description": "...", "minimum": 0, "maximum": 1000}
{"type": "number", "description": "Floating point value"}

# Boolean
{"type": "boolean", "description": "Whether to include archived items"}

# Enum (restricted set of values)
{"type": "string", "enum": ["asc", "desc"], "description": "Sort order"}

# Array
{
    "type": "array",
    "items": {"type": "string"},
    "description": "List of product IDs"
}

# Nested object
{
    "type": "object",
    "properties": {
        "lat": {"type": "number"},
        "lon": {"type": "number"}
    },
    "required": ["lat", "lon"]
}
```

---

## stop_reason: "tool_use"

When Claude wants to call a tool, `stop_reason` is `"tool_use"` and `response.content` contains one or more `ToolUseBlock` objects:

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=tools,
    messages=[{"role": "user", "content": "Find me wireless headphones"}]
)

print(response.stop_reason)  # "tool_use"

for block in response.content:
    print(block.type)  # "text" or "tool_use"

    if block.type == "tool_use":
        print(block.id)      # "toolu_01A09q90qw90lq917835lq9"
        print(block.name)    # "search_products"
        print(block.input)   # {"query": "wireless headphones"}
```

The `block.id` is critical — you must echo it back in the `tool_result` block so Claude can match results to requests.

---

## Returning Tool Results

After executing the function, return results by adding both the assistant's response and the results to the messages array:

```python
def run_tool(name: str, inputs: dict) -> str:
    if name == "search_products":
        results = search_products(inputs["query"], inputs.get("category"))
        return str(results)
    elif name == "get_inventory":
        stock = get_inventory(inputs["product_id"])
        return str(stock)
    raise ValueError(f"Unknown tool: {name}")


def agent_loop(user_message: str) -> str:
    messages = [{"role": "user", "content": user_message}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            tools=tools,
            messages=messages
        )

        if response.stop_reason == "end_turn":
            return response.content[0].text

        if response.stop_reason == "tool_use":
            # Append Claude's response (includes tool_use blocks)
            messages.append({"role": "assistant", "content": response.content})

            # Execute all tool calls and collect results
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = run_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,  # Must match the tool_use block's id
                        "content": result
                    })

            # Return all results at once
            messages.append({"role": "user", "content": tool_results})
```

---

## tool_choice — Controlling Tool Selection

```python
# Default: Claude decides whether and which tool to use
tool_choice = {"type": "auto"}

# Force Claude to use at least one tool
tool_choice = {"type": "any"}

# Force Claude to use a specific tool
tool_choice = {"type": "tool", "name": "search_products"}

# Disable all tools for this request
tool_choice = {"type": "none"}

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=tools,
    tool_choice={"type": "tool", "name": "search_products"},
    messages=[...]
)
```

Use `tool_choice: any` when you always need structured data extraction. Use `tool_choice: tool` when a specific step in a pipeline must call a particular function.

---

## Parallel Tool Calls

In a single response, Claude can call multiple tools simultaneously when they are independent:

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=tools,
    messages=[{
        "role": "user",
        "content": "Check inventory for products P001 and P002 at the same time"
    }]
)

# response.content might contain:
# [
#   TextBlock(type="text", text="I'll check both products simultaneously."),
#   ToolUseBlock(id="toolu_01", name="get_inventory", input={"product_id": "P001"}),
#   ToolUseBlock(id="toolu_02", name="get_inventory", input={"product_id": "P002"})
# ]

# Execute both in parallel (or sequentially) then return all results
messages.append({"role": "assistant", "content": response.content})
messages.append({
    "role": "user",
    "content": [
        {"type": "tool_result", "tool_use_id": "toolu_01", "content": "In stock: 42 units"},
        {"type": "tool_result", "tool_use_id": "toolu_02", "content": "Out of stock"},
    ]
})
```

---

## Error Handling in Tool Results

When a tool fails, report the error back to Claude — it can then decide to retry, use a different tool, or inform the user:

```python
tool_results = []
for block in response.content:
    if block.type == "tool_use":
        try:
            result = run_tool(block.name, block.input)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result
            })
        except ValueError as e:
            # Claude can handle this error gracefully
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": f"Error: {str(e)}",
                "is_error": True
            })
```

---

## Complete Multi-Tool Example

```python
import json
import anthropic

client = anthropic.Anthropic()

# --- Mock implementations ---

def get_weather(city: str, unit: str = "celsius") -> dict:
    return {"city": city, "temp": 22, "unit": unit, "condition": "Partly cloudy"}

def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    rates = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "JPY": 149.5}
    converted = amount * (rates[to_currency] / rates[from_currency])
    return {"amount": round(converted, 2), "currency": to_currency}

tools = [
    {
        "name": "get_weather",
        "description": "Get current weather for a city.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}
            },
            "required": ["city"]
        }
    },
    {
        "name": "convert_currency",
        "description": "Convert an amount from one currency to another.",
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "from_currency": {"type": "string"},
                "to_currency": {"type": "string"}
            },
            "required": ["amount", "from_currency", "to_currency"]
        }
    }
]

def dispatch(name: str, inputs: dict) -> str:
    if name == "get_weather":
        return json.dumps(get_weather(**inputs))
    if name == "convert_currency":
        return json.dumps(convert_currency(**inputs))
    return f"Unknown tool: {name}"

def chat(user_input: str) -> str:
    messages = [{"role": "user", "content": user_input}]
    while True:
        resp = client.messages.create(
            model="claude-sonnet-4-6", max_tokens=1024,
            tools=tools, messages=messages
        )
        if resp.stop_reason == "end_turn":
            return next(b.text for b in resp.content if b.type == "text")
        messages.append({"role": "assistant", "content": resp.content})
        messages.append({
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": b.id, "content": dispatch(b.name, b.input)}
                for b in resp.content if b.type == "tool_use"
            ]
        })

print(chat("What's the weather in Tokyo and how much is 100 USD in JPY?"))
```
