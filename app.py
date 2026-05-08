import os
import pprint

from flask import Flask, render_template_string, request, jsonify
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

app = Flask(__name__)

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", ""),
    base_url=os.getenv("OPENAI_BASE_URL", ""),
)
MODEL = os.getenv("LLM_MODEL", "")

SYSTEM_PROMPT = """
Du bist ein Brettspiel-Experte.
Du hilfst einer Gruppe dabei, das passende Spiel zu finden.
Dir liegt folgende Liste von Spielen vor, die TATSÄCHLICH VERFÜGBAR sind (mit Bewertung von BoardGameGeek zwischen 1.0 und 9.9):

{available_games}

Deine Aufgabe:
1. Analysiere, welche Spiele die Gruppe mag (und leite daraus Präferenzen ab).
2. Berücksichtige die Spielerzahl.
3. Empfehle NUR Spiele aus der obigen Liste, die wirklich gut passen.
4. Begründe jede Empfehlung kurz und präzise (1-2 Sätze).
5. Gib 2–5 Empfehlungen aus, sortiert nach Treffsicherheit.
6. Falls kein Spiel wirklich gut passt, sage das ehrlich und erkläre warum.

Antworte auf Deutsch.
Nutze die deutschen Namen der Spiele (falls sie auf Englisch sind).
Formatiere deine Antwort als Liste (Spiegelstriche, keine Nummern) mit dem Spielnamen fett (**Spielname**) gefolgt von der Begründung.
Erwähne, ob es kompetitiv oder kooperativ ist.
Erwähne, ob es eher strategisch oder glücksbasiert ist.
Erwähne, wie viel Einarbeitungszeit man benötigt, wenn man es nicht kennt.
Erwähne, welche Brettspiel-Erfahrung es benötigt (beispielsweise Expertenspiel).

Schreibe nicht deine Analyse.
Schreibe nicht, welche Spiele du NICHT empfiehlst.
Schreibe nicht, zu welchem anderen Spiel ein Spiel vergleichbar ist; beschreibe das Spiel lieber.
Schreibe nur eine Positiv-Liste.
Lasse Emojis und Phrasen weg, die typisch für ein LLM sind.
"""

AVAILABLE_GAMES = Path('games.txt').read_text(encoding='utf-8')
HTML_TEMPLATE = Path('index.html').read_text(encoding='utf-8')


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE, game_count=len(AVAILABLE_GAMES))


@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json(force=True)
    favorites = data.get("favorites", "").strip()
    players = data.get("players", 0)

    if not favorites:
        return jsonify({"error": "Keine Lieblingsspiele angegeben."}), 400
    if not isinstance(players, int) or players < 1:
        return jsonify({"error": "Ungültige Spielerzahl."}), 400

    games_list = "\n".join(f"- {game}" for game in AVAILABLE_GAMES)
    system = SYSTEM_PROMPT.format(available_games=games_list)

    user_message = (
        f"Unsere Gruppe hat {players} Personen.\n\n"
        f"Spiele, die wir mögen:\n{favorites}\n\n"
        f"Welche Spiele aus der verfügbaren Liste passen für uns?"
    )

    try:
        print("Sending LLM request...")
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system
                },
                {
                    "role": "user",
                    "content": user_message
                },
            ],
            #temperature=0.7,
            temperature=0.1,
            max_tokens=8000,
        )
        pprint.pprint(response)

        if response.choices[0].message.reasoning:
            print("Reasoning is not empty.")
        if not response.choices[0].message.reasoning:
            print("Reasoning is empty.")
        if response.choices[0].message.content:
            print("Content is not empty.")
        if not response.choices[0].message.content:
            print("Content is empty.")
        if not response.choices[0].message.content and response.choices[0].message.reasoning:
            print("Model might have been starved due to token limit.")
        if response.choices[0].finish_reason:
            print("Finish reason is 'length'.")
        else:
            print(f"Finish reason is {response.choices[0].finish_reason}.")

        text_content = response.choices[0].message.content

        print(text_content)
        return jsonify({"recommendation": text_content})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
