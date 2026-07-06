import os

from flask import Flask, render_template_string, request, jsonify, Response, stream_with_context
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

def log_chunk(chunk):
    with open("chunks.log", "a") as myfile:
        myfile.write(str(chunk)+"\n")

@app.route("/")
def index():
    return render_template_string(
        HTML_TEMPLATE,
        game_count=len(AVAILABLE_GAMES)
    )


@app.route("/recommend", methods=["POST"])
def recommend():
    print("Processing POST request on /recommend ...")

    data = request.get_json(force=True)

    favorites = data.get("favorites", "").strip()
    if not favorites:
        return jsonify({"error": "Keine Lieblingsspiele angegeben."}), 400

    players = data.get("players", 0)
    if not isinstance(players, int) or players < 1:
        return jsonify({"error": "Ungültige Spielerzahl."}), 400

    def generate():
        try:
            print("Sending streaming LLM request...")

            games_list = "\n".join(f"- {game}" for game in AVAILABLE_GAMES)
            system = SYSTEM_PROMPT.format(available_games=games_list)
            user_message = (
                f"Unsere Gruppe hat {players} Personen.\n\n"
                f"Spiele, die wir mögen:\n{favorites}\n\n"
                f"Welche Spiele aus der verfügbaren Liste passen für uns?"
            )

            print(f"Creating LLM stream for model={MODEL}...")
            stream = client.chat.completions.create(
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
                temperature=0.1,
                max_tokens=8000,
                stream=True,
            )
            print(f"Created LLM stream.")

            print("Iterating over chunks in stream...")
            for chunk in stream:
                print(f"Processing chunk of stream...")
                log_chunk(chunk)

                if not chunk.usage is None:
                    print(f"  usage is set: {chunk.usage}")
                    print(f"  tokens used in prompt:   {chunk.usage.prompt_tokens}")
                    print(f"  tokens used in answer: + {chunk.usage.completion_tokens}")
                    print(f"  tokens used in total:  = {chunk.usage.total_tokens}")

                if not chunk.choices:
                    # print("  choices is not set; continue to next chunk...")
                    continue

                choice = chunk.choices[0]
                if not choice.finish_reason is None:
                    print(f"  choice.finish_reason is set: '{choice.finish_reason}'")
                    print(f"  choice.stop_reason={choice.stop_reason}")

                if "stop_reason" in choice and not choice.stop_reason is None:
                    print(f"  choice.stop_reason is set: '{choice.stop_reason}'")

                delta = chunk.choices[0].delta
                content = getattr(delta, "content", None)
                
                if content:
                    # print("content is not None; yielding...")
                    # print(content, end='', flush=True)
                    print("  is content.")
                    yield content

                reasoning = getattr(delta, "reasoning", None)
                if reasoning:
                    print("  is reasoning.")
                    # print(reasoning, end='', flush=True)
                    yield reasoning

            print("Iterated over chunks in stream.")

        except Exception as e:
            print(f"Exception occured: {e}")
            yield f"\n\n[Fehler: {e}]"

    return Response(
        stream_with_context(generate()),
        mimetype="text/plain; charset=utf-8",
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
