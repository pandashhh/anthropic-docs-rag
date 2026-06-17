# Customer Service Agent mit Tool Use — Praxisbeispiel

In diesem Guide bauen wir einen Kundendienst-Chatbot mit Claude und client-seitigen Tools.
Der Bot kann Kundendaten abrufen, Bestelldetails einsehen und Bestellungen stornieren.

## Schritt 1: Umgebung einrichten

```python
import anthropic

client = anthropic.Client()
MODEL_NAME = "claude-opus-4-6"
```

## Schritt 2: Tools definieren

Drei Tools für den Kundendienst-Agenten:

```python
tools = [
    {
        "name": "get_customer_info",
        "description": "Ruft Kundeninformationen anhand der Kunden-ID ab. Gibt Name, E-Mail und Telefonnummer zurück.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Eindeutige Kunden-ID, z.B. 'C1'",
                }
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "get_order_details",
        "description": "Ruft Details einer Bestellung anhand der Bestell-ID ab. Gibt Produkt, Menge, Preis und Status zurück.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Eindeutige Bestell-ID, z.B. 'O1'",
                }
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Storniert eine Bestellung anhand der Bestell-ID. Gibt Bestätigungsmeldung zurück.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Bestell-ID der zu stornierenden Bestellung",
                }
            },
            "required": ["order_id"],
        },
    },
]
```

## Schritt 3: Mock-Daten und Tool-Funktionen

```python
def get_customer_info(customer_id: str) -> dict:
    """Simulierte Kundendatenbank."""
    customers = {
        "C1": {"name": "John Doe", "email": "john@example.com", "phone": "123-456-7890"},
        "C2": {"name": "Jane Smith", "email": "jane@example.com", "phone": "987-654-3210"},
    }
    return customers.get(customer_id, "Kunde nicht gefunden")


def get_order_details(order_id: str) -> dict:
    """Simulierte Bestelldatenbank."""
    orders = {
        "O1": {"id": "O1", "product": "Widget A", "quantity": 2, "price": 19.99, "status": "Shipped"},
        "O2": {"id": "O2", "product": "Gadget B", "quantity": 1, "price": 49.99, "status": "Processing"},
    }
    return orders.get(order_id, "Bestellung nicht gefunden")


def cancel_order(order_id: str) -> bool:
    """Simulierte Bestellstornierung."""
    return order_id in ["O1", "O2"]


def process_tool_call(tool_name: str, tool_input: dict):
    """Dispatcher: leitet Tool-Aufruf an die richtige Funktion weiter."""
    if tool_name == "get_customer_info":
        return get_customer_info(tool_input["customer_id"])
    elif tool_name == "get_order_details":
        return get_order_details(tool_input["order_id"])
    elif tool_name == "cancel_order":
        return cancel_order(tool_input["order_id"])
```

## Schritt 4: Interaktions-Loop

Der zentrale Teil — verarbeitet Tool-Aufrufe iterativ bis Claude fertig ist:

```python
import json


def chatbot_interaction(user_message: str) -> str:
    """Führt eine vollständige Konversation mit Tool-Use-Loop durch."""
    print(f"\n{'=' * 50}\nNutzer: {user_message}\n{'=' * 50}")

    messages = [{"role": "user", "content": user_message}]

    # Loop läuft solange Claude Tools aufrufen will
    while True:
        response = client.messages.create(
            model=MODEL_NAME,
            max_tokens=4096,
            tools=tools,
            messages=messages
        )

        print(f"Stop-Reason: {response.stop_reason}")

        # Kein Tool-Aufruf mehr — fertig
        if response.stop_reason != "tool_use":
            break

        # Tool-Aufruf verarbeiten
        tool_use = next(block for block in response.content if block.type == "tool_use")
        tool_name = tool_use.name
        tool_input = tool_use.input

        print(f"Tool aufgerufen: {tool_name}")
        print(f"Parameter: {json.dumps(tool_input, indent=2)}")

        tool_result = process_tool_call(tool_name, tool_input)
        print(f"Ergebnis: {json.dumps(tool_result, indent=2)}")

        # Antwort und Tool-Ergebnis zur Message-History hinzufügen
        messages.extend([
            {"role": "assistant", "content": response.content},
            {
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": str(tool_result),
                }],
            },
        ])

    # Finalen Text aus der letzten Antwort extrahieren
    final_response = next(
        (block.text for block in response.content if hasattr(block, "text")),
        None,
    )
    print(f"\nAntwort: {final_response}")
    return final_response
```

## Schritt 5: Testen

```python
# Kundeninformation abrufen
chatbot_interaction("Wie lautet die E-Mail-Adresse von Kunde C1?")

# Bestellstatus abfragen
chatbot_interaction("Was ist der Status von Bestellung O2?")

# Bestellung stornieren
chatbot_interaction("Bitte storniere Bestellung O1 für mich.")
```

## Zusammenfassung

Dieses Beispiel zeigt das Grundmuster für jeden Tool-Use-Agenten:

1. **Tools definieren** mit klaren Beschreibungen und JSON-Schema
2. **Mock-Funktionen** (später durch echte DB/API-Calls ersetzen)
3. **Loop bauen** der Tool-Aufrufe iterativ verarbeitet
4. **Ergebnisse zurückgeben** via `tool_result`-Blöcke

Das Pattern lässt sich auf jede Domain übertragen: CRM-Systeme, Datenbankabfragen, externe APIs, Dateisystem-Operationen usw.
