# Claude Code — Projektregeln: anthropic-docs-rag

## Sprache & Kommentare
- Schreibe alle Kommentare im Code auf Deutsch
- Kommentiere jede nicht-triviale Zeile — erkläre das Warum, nicht nur das Was
- Bei Funktionen: erkläre Zweck, Parameter und Rückgabewert

## Code-Qualität
- Nutze immer Type Hints für Parameter und Rückgabewerte (->)
- Nutze async/await konsequent für I/O-Operationen
- Pydantic Settings für Konfiguration
- Fehlerbehandlung mit spezifischen Exceptions

## Testing
- Für jeden Feature-Code direkt einen pytest Test schreiben
- API-Calls und Chroma immer mocken — keine echten Calls in Tests

## Projektstruktur
- Kein Code direkt in main() der nicht zur Steuerung gehört
- .env niemals in Git — nur .env.example
