# Intent Chatbot

A terminal chatbot that understands 150 intents. It uses DistilBERT fine-tuned on [CLINC150](https://huggingface.co/datasets/clinc_oos) ("plus" config: 150 intents plus out-of-scope).

**Classifier accuracy:** 95.5% validation, 89.1% test (the test set has far more out-of-scope examples).

## Setup

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Chat

**In the browser:**
```
python web.py               # opens http://localhost:8000
```
Tick "Show intents" to see the detected intent under each reply. Press Ctrl+C in the terminal to stop.

**In the terminal:**
```
python chatbot.py           # start chatting
python chatbot.py --debug   # also show the detected intent and confidence
```

Things it can actually do:

| Ask | Example |
|---|---|
| Time / date / next holiday | "what time is it", "when is the next holiday" |
| Math | "what is 15 times 4 plus 2" |
| Unit conversion | "10 km to miles", "how many celsius is 98.6 f" |
| Timers | "set a timer for 5 minutes" |
| To-do and shopping lists | "add milk to my shopping list", "what's on my to do list" |
| Reminders | "remind me to call mom", "what are my reminders" |
| Names | "my name is Sam", "I'll call you Jarvis" |
| Fun | jokes, fun facts, flip a coin, roll 2 dice, spell a word |
| Small talk | greetings, thanks, "are you a bot", "say that again", whisper mode |

Intents that need an outside service (banking, weather, flights, music, smart home, ...) are still recognized. The bot tells you what it understood and that it isn't connected to that service. Messages that are out of scope or below 50% confidence get a "didn't understand" reply.

Lists, reminders and names are kept only for the current session.

## Files

| File | Purpose |
|---|---|
| `web.py` + `index.html` | Browser chat (built-in Python web server, no extra packages) |
| `chatbot.py` | Terminal chat |
| `responses.py` | Turns each intent into a reply. Add or change behavior here. |
| `predict.py` | Loads the model. `python predict.py "sentence"` shows the top 3 intents. |
| `train_intent.py` | Retrains the model (about 45 minutes on CPU) and saves it to `./intent_model` |

## Adding behavior

In `responses.py`:
- **Fixed reply:** add the intent to `CANNED` with a list of possible replies.
- **Real logic:** add a method `h_<intent>(self, text)` to `Bot` that returns the reply string.

Intent names are listed in `intent_model/config.json` under `id2label`.
