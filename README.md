# 🎲 Spieleabend Advisor

Eine mobile-first Flask-WebApp, die mit einem LLM passende Brettspiele aus deiner Sammlung empfiehlt.

## Schnellstart

```bash
# 1. Abhängigkeiten installieren
pip install -r requirements.txt

# 2. Umgebungsvariablen setzen
cp .env.example .env
# → .env öffnen und OPENAI_API_KEY + ggf. OPENAI_BASE_URL/LLM_MODEL eintragen

# 3. App starten
python app.py
# → http://localhost:5000 im Browser öffnen
```

## Konfiguration

| Variable | Beschreibung | Default |
|---|---|---|
| `OPENAI_API_KEY` | API-Key | – |
| `OPENAI_BASE_URL` | Base-URL des Endpunkts | `https://api.openai.com/v1` |
| `LLM_MODEL` | Modellname | `gpt-4o-mini` |

### Kompatible Anbieter (Beispiele)
- **OpenAI** – Standard, keine Änderung nötig
- **Ollama (lokal)** – `OPENAI_BASE_URL=http://localhost:11434/v1`, `LLM_MODEL=llama3`
- **Groq** – `OPENAI_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=mixtral-8x7b-32768`
- **LM Studio** – `OPENAI_BASE_URL=http://localhost:1234/v1`

## Spieleliste anpassen

Die verfügbaren Spiele sind in `app.py` in der Liste `AVAILABLE_GAMES` definiert.  
Einfach Spiele hinzufügen oder entfernen – der Rest funktioniert automatisch.
