# Claude Modelle — Übersicht, Einsatzgebiete und Preise

## Aktuelle Modell-Familie (Claude 4.x)

### Claude Opus 4.7 (`claude-opus-4-7`)
Das leistungsstärkste Modell für komplexe, anspruchsvolle Aufgaben.

**Stärken:**
- Tiefes Reasoning und mehrstufige Problemlösung
- Komplexe Codeanalyse und -generierung
- Wissenschaftliche und mathematische Aufgaben
- Nuanciertes Schreiben und Argumentation

**Wann nutzen:** Wenn Qualität wichtiger ist als Geschwindigkeit oder Kosten. Ideal für Batch-Verarbeitung komplexer Dokumente, anspruchsvolle Agenten-Workflows.

**Preise (ca.):**
- Input: $15 / 1M Tokens
- Output: $75 / 1M Tokens

---

### Claude Sonnet 4.6 (`claude-sonnet-4-6`)
Das beste Verhältnis aus Leistung, Geschwindigkeit und Kosten. **Empfohlenes Standard-Modell.**

**Stärken:**
- Starke Coding-Fähigkeiten
- Schnelle Antwortzeiten für interaktive Anwendungen
- Gutes Reasoning bei deutlich niedrigeren Kosten als Opus
- Tool Use und Agentic Tasks

**Wann nutzen:** Für die meisten Produktions-Anwendungen — Chat-Interfaces, RAG-Systeme, Code-Assistenten, API-Integrationen.

**Preise (ca.):**
- Input: $3 / 1M Tokens
- Output: $15 / 1M Tokens

---

### Claude Haiku 4.5 (`claude-haiku-4-5-20251001`)
Das schnellste und günstigste Modell für einfache Aufgaben.

**Stärken:**
- Extrem niedrige Latenz (ideal für Echtzeit-Anwendungen)
- Sehr kostengünstig
- Gut für Klassifizierung, Extraktion, einfache Q&A
- Sub-Agent-Aufgaben in Multi-Agent-Systemen

**Wann nutzen:** Für High-Volume-Anwendungen, Vorfilterung, einfache Aufgaben, bei denen Kosten entscheidend sind.

**Preise (ca.):**
- Input: $0.80 / 1M Tokens
- Output: $4 / 1M Tokens

---

## Entscheidungsmatrix

| Kriterium | Haiku 4.5 | Sonnet 4.6 | Opus 4.7 |
|-----------|-----------|------------|----------|
| Komplexität | Einfach | Mittel–Hoch | Sehr hoch |
| Geschwindigkeit | Sehr schnell | Schnell | Mittel |
| Kosten | Sehr niedrig | Mittel | Hoch |
| Coding | Basis | Sehr gut | Exzellent |
| Reasoning | Basis | Gut | Exzellent |
| Empfehlung | Klassifizierung, Filter | Standard-Produktion | Forschung, Komplexaufgaben |

---

## Wichtige Kontextfenster

Alle aktuellen Claude-Modelle unterstützen ein **200.000 Token Kontextfenster**, was etwa 150.000 Wörtern oder ~500 Seiten Text entspricht.

---

## Prompt Caching — Token-Kosten senken

Für wiederholte Anfragen mit gleichen langen Kontexten (z. B. in RAG-Systemen) kann Prompt Caching die Kosten drastisch reduzieren:

- Gecachte Input-Tokens kosten nur **10% des normalen Preises**
- Cache-Erstellung kostet **125% des normalen Input-Preises** (einmalig)
- Cache-TTL: 5 Minuten (verlängerbar durch erneutes Schreiben)

```python
# Prompt Caching aktivieren
messages.create(
    model="claude-sonnet-4-6",
    system=[{
        "type": "text",
        "text": "Sehr langer Kontext...",
        "cache_control": {"type": "ephemeral"}  # Cache-Marker
    }],
    messages=[{"role": "user", "content": "Frage"}]
)
```

---

## Legacy-Modelle (werden eingestellt)

- `claude-3-opus-20240229` → Ersatz: `claude-opus-4-7`
- `claude-3-5-sonnet-20241022` → Ersatz: `claude-sonnet-4-6`
- `claude-3-haiku-20240307` → Ersatz: `claude-haiku-4-5-20251001`

**Hinweis:** Immer die neueste Modell-Generation verwenden — bessere Leistung bei gleichen oder niedrigeren Kosten.
