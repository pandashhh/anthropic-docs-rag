# Anthropic API Fundamentals — Kurs-Übersicht

Eine Reihe von Notebook-Tutorials, die die Grundlagen der Arbeit mit Claude-Modellen und dem Anthropic SDK abdecken.

## Lerneinheiten

1. **[API-Key und erste Anfragen](./01_getting_started.ipynb)**
   - API-Key beantragen und konfigurieren
   - Erste `messages.create()`-Anfrage senden
   - Response-Objekt verstehen

2. **[Messages-Format](./02_messages_format.ipynb)**
   - Aufbau der `messages`-Liste
   - Rollen: `user` und `assistant`
   - Multi-Turn Konversationen aufbauen

3. **[Claude-Modell-Familie im Vergleich](./03_models.ipynb)**
   - Haiku vs. Sonnet vs. Opus
   - Leistung und Kosten vergleichen
   - Das richtige Modell für den Anwendungsfall wählen

4. **[Modell-Parameter verstehen](./04_parameters.ipynb)**
   - `temperature`, `top_p`, `top_k`
   - `max_tokens` und `stop_sequences`
   - Wann welcher Parameter nützlich ist

5. **[Streaming-Antworten](./05_Streaming.ipynb)**
   - Warum Streaming für UX wichtig ist
   - `stream=True` und Event-Handling
   - Integration in Web-Anwendungen

6. **[Vision-Prompting](./06_vision.ipynb)**
   - Bilder in Messages einbetten
   - Base64 vs. URL-Format
   - Multimodale Anwendungsfälle

## Voraussetzungen

- Python 3.9+
- Anthropic API-Key (`ANTHROPIC_API_KEY`)
- `pip install anthropic`

## Schnellstart

```python
import anthropic

client = anthropic.Anthropic()  # Liest ANTHROPIC_API_KEY aus Umgebungsvariable

message = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[
        {"role": "user", "content": "Hallo Claude!"}
    ]
)

print(message.content[0].text)
```

## Weiterführende Ressourcen

- [Anthropic Entwickler-Dokumentation](https://docs.anthropic.com)
- [Anthropic Cookbook](https://github.com/anthropics/anthropic-cookbook)
- [Python SDK auf GitHub](https://github.com/anthropics/anthropic-sdk-python)
