import os
from flask import Flask, render_template_string, request, jsonify
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Konfiguration – passe BASE_URL und MODEL für deinen LLM-Anbieter an
# ---------------------------------------------------------------------------
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "your-api-key-here"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
)
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

# ---------------------------------------------------------------------------
# Verfügbare Spiele in deiner Sammlung – hier nach Belieben anpassen
# ---------------------------------------------------------------------------
AVAILABLE_GAMES = [
    "Catan",
    "Ticket to Ride",
    "Carcassonne",
    "7 Wonders",
    "Pandemic",
    "Codenames",
    "Azul",
    "Wingspan",
    "Root",
    "Terraforming Mars",
    "Dominion",
    "Splendor",
    "Love Letter",
    "Coup",
    "The Resistance",
    "Dixit",
    "Mysterium",
    "Betrayal at House on the Hill",
    "Gloomhaven",
    "Agricola",
    "Puerto Rico",
    "Power Grid",
    "Brass: Birmingham",
    "Viticulture",
    "Everdell",
    "Lost Ruins of Arnak",
    "Spirit Island",
    "Concordia",
    "Kingdomino",
    "Sushi Go!",
    "Skull",
    "Hanabi",
    "Forbidden Island",
    "Pandemic Legacy: Season 1",
    "Sherlock Holmes Consulting Detective",
    "Bohnanza",
    "Saboteur",
    "Werewolf",
    "One Night Ultimate Werewolf",
    "Just One",
]


SYSTEM_PROMPT = """Du bist ein begeisterter Brettspiel-Experte und hilfst einer Gruppe dabei,
das passende Spiel für den Abend zu finden.

Dir liegt folgende Liste von Spielen vor, die TATSÄCHLICH VERFÜGBAR sind:

{available_games}

Deine Aufgabe:
1. Analysiere, welche Spiele die Gruppe mag (und leite daraus Präferenzen ab).
2. Berücksichtige die Spielerzahl.
3. Empfehle NUR Spiele aus der obigen Liste, die wirklich gut passen.
4. Begründe jede Empfehlung kurz und präzise (1-2 Sätze).
5. Gib 2–5 Empfehlungen aus, sortiert nach Treffsicherheit.
6. Falls kein Spiel wirklich gut passt, sage das ehrlich und erkläre warum.

Antworte auf Deutsch. Formatiere deine Antwort als nummerierte Liste mit dem Spielnamen
fett (**Spielname**) gefolgt von der Begründung. Schreibe am Ende einen kurzen
motivierenden Satz für den Spieleabend."""


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Spieleabend Advisor</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Crimson+Pro:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg:        #110d08;
      --surface:   #1e1509;
      --card:      #2a1c0d;
      --border:    #4a3520;
      --gold:      #c8911a;
      --gold-light:#e8b84b;
      --cream:     #f2e4cc;
      --muted:     #9a7d58;
      --text:      #ede0c8;
      --danger:    #c0392b;
    }

    html, body {
      height: 100%;
      background: var(--bg);
      color: var(--text);
      font-family: 'Crimson Pro', Georgia, serif;
      font-size: 18px;
      line-height: 1.6;
    }

    /* Grain overlay */
    body::before {
      content: '';
      position: fixed;
      inset: 0;
      background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.04'/%3E%3C/svg%3E");
      pointer-events: none;
      z-index: 999;
    }

    .page {
      max-width: 540px;
      margin: 0 auto;
      padding: 2rem 1.25rem 4rem;
      min-height: 100vh;
    }

    /* ---- Header ---- */
    header {
      text-align: center;
      padding: 2.5rem 0 2rem;
      position: relative;
    }
    .dice-row {
      font-size: 2rem;
      letter-spacing: 0.5rem;
      margin-bottom: 1rem;
      opacity: 0.85;
      animation: float 4s ease-in-out infinite;
    }
    @keyframes float {
      0%, 100% { transform: translateY(0); }
      50%       { transform: translateY(-6px); }
    }
    h1 {
      font-family: 'Playfair Display', serif;
      font-size: clamp(2rem, 8vw, 2.8rem);
      font-weight: 900;
      color: var(--gold-light);
      letter-spacing: -0.01em;
      line-height: 1.1;
    }
    .subtitle {
      margin-top: 0.5rem;
      color: var(--muted);
      font-size: 1rem;
      font-style: italic;
    }

    /* ---- Divider ---- */
    .divider {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      margin: 1.75rem 0;
      color: var(--border);
    }
    .divider::before, .divider::after {
      content: '';
      flex: 1;
      height: 1px;
      background: linear-gradient(to right, transparent, var(--border));
    }
    .divider::after { background: linear-gradient(to left, transparent, var(--border)); }
    .divider-icon { font-size: 1rem; opacity: 0.6; }

    /* ---- Card ---- */
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 1.5rem;
      margin-bottom: 1.25rem;
      box-shadow: 0 4px 24px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.04);
    }

    label {
      display: block;
      font-family: 'Playfair Display', serif;
      font-size: 1rem;
      color: var(--gold);
      margin-bottom: 0.5rem;
      font-weight: 700;
    }
    .label-hint {
      font-family: 'Crimson Pro', serif;
      font-size: 0.85rem;
      color: var(--muted);
      font-style: italic;
      margin-bottom: 0.65rem;
      font-weight: 400;
    }

    textarea, input[type="number"] {
      width: 100%;
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-radius: 10px;
      color: var(--cream);
      font-family: 'Crimson Pro', serif;
      font-size: 1rem;
      padding: 0.75rem 1rem;
      transition: border-color 0.2s, box-shadow 0.2s;
      -webkit-appearance: none;
    }
    textarea { resize: vertical; min-height: 110px; line-height: 1.6; }
    textarea:focus, input[type="number"]:focus {
      outline: none;
      border-color: var(--gold);
      box-shadow: 0 0 0 3px rgba(200,145,26,0.15);
    }
    textarea::placeholder { color: var(--muted); font-style: italic; }

    /* Player count row */
    .player-row {
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }
    .player-row input[type="number"] {
      width: 5rem;
      text-align: center;
      font-size: 1.4rem;
      font-weight: 600;
      padding: 0.6rem 0.5rem;
    }
    .player-stepper {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .stepper-btn {
      background: var(--border);
      border: none;
      border-radius: 6px;
      color: var(--cream);
      width: 2rem;
      height: 1.6rem;
      font-size: 1rem;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: background 0.15s;
    }
    .stepper-btn:hover { background: var(--gold); color: var(--bg); }
    .player-label-right {
      color: var(--muted);
      font-style: italic;
      font-size: 0.95rem;
    }

    /* ---- Button ---- */
    .btn-primary {
      width: 100%;
      padding: 1rem;
      background: linear-gradient(135deg, var(--gold) 0%, #a06a10 100%);
      border: none;
      border-radius: 12px;
      color: #fff;
      font-family: 'Playfair Display', serif;
      font-size: 1.15rem;
      font-weight: 700;
      letter-spacing: 0.02em;
      cursor: pointer;
      transition: transform 0.15s, box-shadow 0.15s, opacity 0.15s;
      box-shadow: 0 4px 20px rgba(200,145,26,0.3);
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
    }
    .btn-primary:hover:not(:disabled) {
      transform: translateY(-2px);
      box-shadow: 0 6px 28px rgba(200,145,26,0.45);
    }
    .btn-primary:active:not(:disabled) { transform: translateY(0); }
    .btn-primary:disabled { opacity: 0.55; cursor: not-allowed; }

    /* ---- Loading ---- */
    .spinner {
      width: 18px; height: 18px;
      border: 2.5px solid rgba(255,255,255,0.3);
      border-top-color: #fff;
      border-radius: 50%;
      animation: spin 0.7s linear infinite;
      display: none;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .loading .spinner { display: block; }
    .loading .btn-text { display: none; }

    /* ---- Result ---- */
    #result-section { display: none; }
    #result-section.visible { display: block; animation: fadeUp 0.4s ease; }
    @keyframes fadeUp {
      from { opacity: 0; transform: translateY(16px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    .result-header {
      display: flex;
      align-items: center;
      gap: 0.6rem;
      margin-bottom: 1rem;
    }
    .result-header h2 {
      font-family: 'Playfair Display', serif;
      font-size: 1.25rem;
      color: var(--gold-light);
    }
    .result-body {
      color: var(--cream);
      font-size: 1rem;
      line-height: 1.75;
    }
    .result-body strong { color: var(--gold-light); }
    .result-body ol { padding-left: 1.25rem; }
    .result-body ol li { margin-bottom: 0.75rem; }

    /* ---- Error ---- */
    .error-card {
      background: rgba(192,57,43,0.12);
      border: 1px solid rgba(192,57,43,0.4);
      border-radius: 12px;
      padding: 1rem 1.25rem;
      color: #e07060;
      font-size: 0.95rem;
      display: none;
    }
    .error-card.visible { display: block; }

    /* ---- Footer ---- */
    footer {
      text-align: center;
      margin-top: 3rem;
      color: var(--border);
      font-size: 0.8rem;
      font-style: italic;
    }
  </style>
</head>
<body>
<div class="page">

  <header>
    <div class="dice-row">🎲 ♟️ 🃏</div>
    <h1>Spieleabend<br>Advisor</h1>
    <p class="subtitle">Finde das perfekte Spiel für heute Nacht</p>
  </header>

  <div class="divider"><span class="divider-icon">✦</span></div>

  <!-- Lieblingsspiele -->
  <div class="card">
    <label for="favorites">Eure Lieblingsspiele</label>
    <p class="label-hint">Welche Spiele mag die Gruppe? (kommagetrennt oder zeilenweise)</p>
    <textarea id="favorites"
      placeholder="z.B. Catan, Ticket to Ride, Carcassonne …"
      rows="5"></textarea>
  </div>

  <!-- Spieleranzahl -->
  <div class="card">
    <label>Anzahl der Spieler</label>
    <p class="label-hint">Wie viele Personen spielen heute mit?</p>
    <div class="player-row">
      <div class="player-stepper">
        <button class="stepper-btn" id="btn-up" aria-label="Erhöhen">▲</button>
        <button class="stepper-btn" id="btn-down" aria-label="Verringern">▼</button>
      </div>
      <input type="number" id="players" value="4" min="1" max="20" />
      <span class="player-label-right">Spieler·innen</span>
    </div>
  </div>

  <!-- Button -->
  <button class="btn-primary" id="ask-btn" onclick="getRecommendations()">
    <span class="spinner" id="spinner"></span>
    <span class="btn-text">🎯 Empfehlungen holen</span>
  </button>

  <!-- Error -->
  <div class="error-card" id="error-box"></div>

  <div class="divider" id="result-divider" style="display:none"><span class="divider-icon">✦</span></div>

  <!-- Result -->
  <div id="result-section">
    <div class="card">
      <div class="result-header">
        <span>🏆</span>
        <h2>Empfehlungen für euch</h2>
      </div>
      <div class="result-body" id="result-body"></div>
    </div>
  </div>

  <footer>{{ game_count }} Spiele in der Sammlung · Powered by LLM</footer>
</div>

<script>
  // Stepper buttons
  const playersInput = document.getElementById('players');
  document.getElementById('btn-up').addEventListener('click', () => {
    const v = parseInt(playersInput.value) || 1;
    if (v < 20) playersInput.value = v + 1;
  });
  document.getElementById('btn-down').addEventListener('click', () => {
    const v = parseInt(playersInput.value) || 1;
    if (v > 1) playersInput.value = v - 1;
  });

  function renderMarkdown(text) {
    // Bold
    text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    // Numbered list items
    text = text.replace(/^(\d+)\.\s+/gm, '<li>');
    if (text.includes('<li>')) {
      text = '<ol>' + text + '</ol>';
      text = text.replace(/<\/li>(?![\s\S]*<li>)/g, '</li>');
      // Close all li tags
      text = text.replace(/(<li>[\s\S]*?)(?=<li>|<\/ol>)/g, '$1</li>');
    }
    // Line breaks
    text = text.replace(/\n\n/g, '<br><br>');
    text = text.replace(/\n/g, '<br>');
    return text;
  }

  async function getRecommendations() {
    const favorites = document.getElementById('favorites').value.trim();
    const players   = parseInt(document.getElementById('players').value) || 0;
    const btn       = document.getElementById('ask-btn');
    const errorBox  = document.getElementById('error-box');
    const resultSec = document.getElementById('result-section');
    const divider   = document.getElementById('result-divider');

    // Reset
    errorBox.className = 'error-card';
    resultSec.className = '';
    resultSec.style.display = 'none';
    divider.style.display = 'none';

    if (!favorites) {
      errorBox.textContent = 'Bitte gib mindestens ein Lieblingsspiel ein.';
      errorBox.className = 'error-card visible';
      return;
    }
    if (!players || players < 1) {
      errorBox.textContent = 'Bitte gib eine gültige Spielerzahl ein (mindestens 1).';
      errorBox.className = 'error-card visible';
      return;
    }

    btn.disabled = true;
    btn.classList.add('loading');

    try {
      const resp = await fetch('/recommend', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ favorites, players }),
      });
      const data = await resp.json();

      if (!resp.ok) throw new Error(data.error || 'Unbekannter Fehler');

      document.getElementById('result-body').innerHTML = renderMarkdown(data.recommendation);
      divider.style.display = 'flex';
      resultSec.style.display = 'block';
      resultSec.className = 'visible';
      resultSec.scrollIntoView({ behavior: 'smooth', block: 'start' });

    } catch (err) {
      errorBox.textContent = '⚠️ Fehler: ' + err.message;
      errorBox.className = 'error-card visible';
    } finally {
      btn.disabled = false;
      btn.classList.remove('loading');
    }
  }
</script>
</body>
</html>
"""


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

    games_list = "\n".join(f"- {g}" for g in AVAILABLE_GAMES)
    system = SYSTEM_PROMPT.format(available_games=games_list)

    user_message = (
        f"Unsere Gruppe spielt heute zu **{players} Person(en)**.\n\n"
        f"Spiele, die wir mögen:\n{favorites}\n\n"
        f"Welche Spiele aus der verfügbaren Liste passen für uns?"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_message},
            ],
            temperature=0.7,
            max_tokens=800,
        )
        recommendation = response.choices[0].message.content
        return jsonify({"recommendation": recommendation})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
