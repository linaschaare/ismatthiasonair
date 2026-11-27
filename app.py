import threading
import time

import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template_string

app = Flask(__name__)

TARGET_URL = "https://www.bremenzwei.de/"
HOST = "Matthias Scherer"
POLL_INTERVAL = 30

state = {"answer": "NO 😭", "show_title": None, "error": None, "polled_at": 0.0}
state_lock = threading.Lock()

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Is Matthias On Air?</title>
  <style>
    body {
      font-family: sans-serif;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      margin: 0;
      background: #1a1a2e;
      color: #eee;
    }
    h1 { font-size: 2rem; margin-bottom: 2rem; }
    .answer { font-size: 5rem; font-weight: bold; }
    .show-title { margin-top: 1.5rem; font-size: 1.1rem; color: #aaa; }
    .tune-in {
      margin-top: 1.5rem;
      font-size: 1.3rem;
      color: #7eb8f7;
      text-decoration: none;
    }
    .tune-in:hover { text-decoration: underline; }
    .error { color: #e07070; font-size: 1.2rem; }
    .updated { position: fixed; bottom: 1rem; font-size: 0.75rem; color: #555; }
  </style>
</head>
<body>
  <h1>Is Matthias On Air?</h1>
  <div class="answer">{{ answer }}</div>
  {% if show_title %}<p class="show-title">{{ show_title }}</p>{% endif %}
  {% if on_air %}<a class="tune-in" href="{{ target_url }}" target="_blank">Tune in!</a>{% endif %}
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
  <p class="updated" id="counter"></p>
  <script>
    var s = {{ seconds_ago }};
    function update() { document.getElementById("counter").textContent = "polled " + s + "s ago"; s++; }
    update();
    setInterval(update, 1000);
    setTimeout(function() { location.reload(); }, {{ next_poll_in }} * 1000);
  </script>
</body>
</html>"""


def scrape():
    try:
        response = requests.get(TARGET_URL, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        span = soup.find("span", class_="audiolivestreamplayer-broadcast-title-text")
        if span is None:
            return "NO 😭", None, None
        text = span.get_text(strip=True)
        if text.endswith(HOST):
            return "YES 🎙️", text, None
        return "NO 😭", text, None
    except Exception as e:
        return "NO 😭", None, str(e)


def poll_loop():
    while True:
        answer, show_title, error = scrape()
        with state_lock:
            state["answer"] = answer
            state["show_title"] = show_title
            state["error"] = error
            state["polled_at"] = time.time()
        time.sleep(POLL_INTERVAL)


def start_poll_thread():
    t = threading.Thread(target=poll_loop, daemon=True)
    t.start()


@app.route("/")
def index():
    with state_lock:
        answer = state["answer"]
        show_title = state["show_title"]
        error = state["error"]
        polled_at = state["polled_at"]
    seconds_ago = int(time.time() - polled_at) if polled_at else 0
    next_poll_in = max(1, POLL_INTERVAL - seconds_ago) + 1
    return render_template_string(
        TEMPLATE,
        answer=answer,
        show_title=show_title,
        on_air=answer.startswith("YES"),
        error=error,
        target_url=TARGET_URL,
        seconds_ago=seconds_ago,
        next_poll_in=next_poll_in,
    )


if __name__ == "__main__":
    start_poll_thread()
    app.run(debug=True)
