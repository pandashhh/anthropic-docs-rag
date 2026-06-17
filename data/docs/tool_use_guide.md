# Tool Use (Function Calling) mit Claude

## Konzept

Tool Use ermöglicht es Claude, externe Funktionen aufzurufen. Claude entscheidet selbst wann ein Tool nützlich ist, gibt strukturierte Parameter zurück — der eigentliche Funktionsaufruf findet im eigenen Code statt.

**Ablauf:**
```
1. Du definierst Tools als JSON-Schema
2. Claude entscheidet: "Ich brauche Tool X mit Parameter Y"
3. Claude gibt tool_use-Block zurück (kein direkter Aufruf!)
4. Dein Code führt die Funktion aus
5. Du gibst das Ergebnis zurück (tool_result)
6. Claude formuliert die finale Antwort
```

---

## Tool-Definition mit JSON Schema

```python
import anthropic

client = anthropic.Anthropic()

# Tool-Definitionen als Liste von Dicts
tools = [
    {
        "name": "get_weather",
        "description": "Ruft das aktuelle Wetter für einen Ort ab. Nutze dieses Tool wenn der Nutzer nach Wetter fragt.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "Stadt und Land, z.B. 'Berlin, Deutschland'"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "Temperatureinheit"
                }
            },
            "required": ["location"]  # Pflichtfelder angeben
        }
    },
    {
        "name": "search_database",
        "description": "Sucht in der Produktdatenbank nach Artikeln.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Suchbegriff"},
                "max_results": {"type": "integer", "description": "Maximale Anzahl Ergebnisse", "default": 10}
            },
            "required": ["query"]
        }
    }
]
```

---

## Vollständiger Tool-Use-Zyklus

```python
def run_tool_loop(user_message: str) -> str:
    """Führt einen vollständigen Tool-Use-Zyklus durch."""
    messages = [{"role": "user", "content": user_message}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            tools=tools,
            messages=messages
        )

        # Kein Tool-Aufruf — fertig
        if response.stop_reason == "end_turn":
            return response.content[0].text

        # Claude möchte ein Tool aufrufen
        if response.stop_reason == "tool_use":
            # Assistant-Antwort mit tool_use-Block merken
            messages.append({"role": "assistant", "content": response.content})

            # Alle Tool-Aufrufe in dieser Antwort verarbeiten
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    # Eigentliche Funktion aufrufen
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": str(result)
                    })

            # Ergebnisse zurück an Claude geben
            messages.append({"role": "user", "content": tool_results})


def execute_tool(name: str, inputs: dict) -> str:
    """Dispatcher — ruft die richtige Funktion auf."""
    if name == "get_weather":
        return get_weather(inputs["location"], inputs.get("unit", "celsius"))
    elif name == "search_database":
        return search_database(inputs["query"], inputs.get("max_results", 10))
    raise ValueError(f"Unbekanntes Tool: {name}")
```

---

## tool_choice — Steuerung des Tool-Einsatzes

```python
# Standard: Claude entscheidet selbst (auto)
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    tool_choice={"type": "auto"},  # Standard
    messages=[...]
)

# Claude MUSS ein Tool aufrufen (any)
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    tool_choice={"type": "any"},  # Irgendein Tool muss aufgerufen werden
    messages=[...]
)

# Claude MUSS dieses spezifische Tool aufrufen (tool)
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    tool_choice={"type": "tool", "name": "get_weather"},  # Genau dieses Tool
    messages=[...]
)

# Kein Tool-Einsatz erlaubt (none)
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    tool_choice={"type": "none"},  # Claude antwortet ohne Tools
    messages=[...]
)
```

---

## Parallele Tool-Aufrufe

Claude kann mehrere Tools in einer Antwort gleichzeitig aufrufen:

```python
# Claude könnte beide Tools parallel aufrufen
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    messages=[{
        "role": "user",
        "content": "Wie ist das Wetter in Berlin und Paris?"
    }]
)

# response.content könnte enthalten:
# [
#   ToolUseBlock(name="get_weather", input={"location": "Berlin"}),
#   ToolUseBlock(name="get_weather", input={"location": "Paris"})
# ]
```

---

## Fehlerbehandlung in Tool Results

```python
tool_results = []
for block in response.content:
    if block.type == "tool_use":
        try:
            result = execute_tool(block.name, block.input)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": str(result)
            })
        except Exception as e:
            # Fehler an Claude zurückmelden — Claude kann darauf reagieren
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": f"Fehler: {str(e)}",
                "is_error": True  # Optionaler Fehler-Flag
            })
```

---

## Best Practices

1. **Klare Tool-Beschreibungen:** Claude wählt das Tool anhand der `description` — je genauer, desto besser.
2. **Required-Felder sorgfältig definieren:** Nur wirklich nötige Parameter als `required` markieren.
3. **Immer Tool-Use-Loop bauen:** Claude kann mehrere Runden brauchen (Recherche → Zusammenfassen → Nochmal suchen).
4. **Idempotente Tools bevorzugen:** Schreibende Operationen (POST, DELETE) extra absichern.
5. **Ergebnisse als String zurückgeben:** `content` im tool_result immer als String formatieren.
