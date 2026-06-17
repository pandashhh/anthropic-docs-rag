# Prompt Caching mit der Claude API

## Übersicht

Prompt Caching speichert wiederverwendbare Kontextabschnitte und reduziert damit:
- **Kosten um bis zu 90%** für gecachte Token
- **Latenz um >2x** durch schnelleres Verarbeiten gecachter Inhalte

Zwei Implementierungsmethoden:
- **Automatisches Caching** (empfohlen): Ein einziges `cache_control`-Feld auf Request-Ebene
- **Explizite Cache-Breakpoints**: `cache_control` auf einzelnen Content-Blöcken für präzise Kontrolle

## Setup

```python
import time
import anthropic

client = anthropic.Anthropic()
MODEL_NAME = "claude-sonnet-4-6"
```

---

## Beispiel 1: Automatisches Caching (Single Turn)

Einen einzigen Parameter hinzufügen reicht aus:

```python
# Ohne Caching (Baseline)
baseline_response = client.messages.create(
    model=MODEL_NAME,
    max_tokens=300,
    messages=[{
        "role": "user",
        "content": "<buch>" + langer_buchtext + "</buch>\n\nWas ist der Titel dieses Buches?"
    }]
)

# Erster Aufruf MIT Caching (Cache wird geschrieben)
write_response = client.messages.create(
    model=MODEL_NAME,
    max_tokens=300,
    cache_control={"type": "ephemeral"},  # ← einzige Änderung
    messages=[{
        "role": "user",
        "content": "<buch>" + langer_buchtext + "</buch>\n\nWas ist der Titel dieses Buches?"
    }]
)

# Zweiter Aufruf (Cache-Treffer — deutlich schneller und günstiger)
hit_response = client.messages.create(
    model=MODEL_NAME,
    max_tokens=300,
    cache_control={"type": "ephemeral"},
    messages=[{
        "role": "user",
        "content": "<buch>" + langer_buchtext + "</buch>\n\nWer ist der Autor?"
    }]
)
```

### Token-Verbrauch prüfen

```python
usage = response.usage
print(f"Input-Token:          {usage.input_tokens}")
print(f"Output-Token:         {usage.output_tokens}")
print(f"Cache-Write-Token:    {usage.cache_creation_input_tokens}")  # Beim ersten Aufruf
print(f"Cache-Read-Token:     {usage.cache_read_input_tokens}")     # Bei Cache-Treffer
```

---

## Beispiel 2: Automatisches Caching in Multi-Turn-Konversationen

Der Cache-Breakpoint rückt automatisch vor wenn die Konversation wächst:

```python
system_message = "<dokumente>" + langer_kontext + "</dokumente>"
fragen = [
    "Was ist das Hauptthema?",
    "Wer sind die Hauptfiguren?",
    "Wie endet die Geschichte?",
    "Was ist die zentrale Botschaft?",
]

konversation = []

for frage in fragen:
    konversation.append({"role": "user", "content": frage})

    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=300,
        cache_control={"type": "ephemeral"},  # Einmal setzen reicht
        system=system_message,
        messages=konversation,
    )

    antwort = response.content[0].text
    konversation.append({"role": "assistant", "content": antwort})
    # Ab dem zweiten Turn: fast alle Input-Token kommen aus dem Cache
```

---

## Beispiel 3: Explizite Cache-Breakpoints

Für präzise Kontrolle — `cache_control` direkt auf Content-Blöcke setzen:

```python
class KonversationMitCaching:
    """Multi-Turn-Konversation mit manueller Cache-Steuerung."""

    def __init__(self):
        self.turns = []

    def nutzer_hinzufuegen(self, inhalt: str) -> None:
        self.turns.append({"role": "user", "content": inhalt})

    def assistent_hinzufuegen(self, inhalt: str) -> None:
        self.turns.append({"role": "assistant", "content": inhalt})

    def nachrichten_holen(self) -> list:
        """Gibt Messages zurück mit cache_control auf der letzten Nutzer-Nachricht."""
        result = []
        letzter_nutzer_idx = max(
            i for i, t in enumerate(self.turns) if t["role"] == "user"
        )
        for i, turn in enumerate(self.turns):
            if i == letzter_nutzer_idx:
                # Cache-Breakpoint auf letzte Nutzer-Nachricht setzen
                result.append({
                    "role": "user",
                    "content": [{
                        "type": "text",
                        "text": turn["content"],
                        "cache_control": {"type": "ephemeral"},
                    }],
                })
            else:
                result.append(turn)
        return result


conv = KonversationMitCaching()
langer_system_prompt = "<datei>" + langer_kontext + "</datei>"

for frage in fragen:
    conv.nutzer_hinzufuegen(frage)

    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=300,
        system=[{
            "type": "text",
            "text": langer_system_prompt,
            "cache_control": {"type": "ephemeral"},  # System-Prompt separat cachen
        }],
        messages=conv.nachrichten_holen(),
    )

    conv.assistent_hinzufuegen(response.content[0].text)
```

---

## Vergleich: Automatisch vs. Explizit

| Aspekt | Automatisch | Explizit |
|--------|-------------|----------|
| Aufwand | Einzeilige Änderung | Manuelle Marker-Verwaltung |
| Multi-Turn | Breakpoint rückt automatisch vor | Manuelle Platzierung nötig |
| Kontrolle | Begrenzt | Bis zu 4 unabhängige Breakpoints |
| Verschiedene TTLs | Einzelne TTL | Unterschiedliche TTLs pro Breakpoint |
| Empfehlung | **Standard-Fall** | Nur bei Bedarf für Feinsteuerung |

---

## Wichtige technische Details

| Parameter | Wert |
|-----------|------|
| Minimale Cache-Größe | 1.024 Token (Sonnet) / 4.096 Token (Opus, Haiku 4.5) |
| Standard Cache-TTL | 5 Minuten (verlängert sich bei Cache-Treffern) |
| Erweiterte TTL (1h) | Verfügbar für 2x Input-Basispreis |
| Cache-Write-Kosten | 1,25x normaler Input-Preis (einmalig) |
| Cache-Read-Kosten | 0,10x normaler Input-Preis (jeder Treffer) |
| Max. Breakpoints | 4 explizite (automatisches Caching nutzt einen davon) |

---

## Wann Prompt Caching nutzen?

**Ideal für:**
- RAG-Systeme mit langen, wiederholten Kontextdokumenten
- Chat-Anwendungen mit langem System-Prompt
- Dokument-Analyse mit vielen Fragen zum selben Dokument
- Code-Assistenten die die gleiche Codebasis immer mitschicken

**Weniger geeignet für:**
- Anfragen bei denen sich der Kontext jedes Mal komplett ändert
- Sehr kurze Kontexte unter 1.024 Token
- Einmalige Anfragen ohne Wiederholung
