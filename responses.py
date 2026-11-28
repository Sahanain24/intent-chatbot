"""Turns a predicted intent into a chatbot reply.

Three kinds of intents:
  * handled   - the bot actually does something (time, calculator, lists, ...): Bot.h_<intent>
  * canned    - a fixed or randomly chosen answer: CANNED
  * external  - needs a service the bot isn't connected to (bank, weather, ...): EXTERNAL
"""
import ast
import operator
import random
import re
import threading
from datetime import date, datetime, timedelta

# --------------------------------------------------------------------------- canned replies

JOKES = [
    "Why don't scientists trust atoms? Because they make up everything.",
    "I told my computer I needed a break, and it said: 'No problem, I'll go to sleep.'",
    "Why did the scarecrow win an award? He was outstanding in his field.",
    "What do you call a fake noodle? An impasta.",
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "I'm reading a book about anti-gravity. It's impossible to put down.",
]

FUN_FACTS = [
    "Honey never spoils. Edible honey has been found in ancient Egyptian tombs.",
    "Octopuses have three hearts and blue blood.",
    "Bananas are berries, but strawberries aren't.",
    "A day on Venus is longer than a year on Venus.",
    "Wombat poop is cube-shaped.",
    "There are more possible games of chess than atoms in the observable universe.",
]

CANNED = {
    "greeting": ["Hi{name}! How can I help?", "Hello{name}! What can I do for you?", "Hey{name}!"],
    "thank_you": ["You're welcome!", "Happy to help!", "Anytime!"],
    "are_you_a_bot": ["Yes, I'm a chatbot. A DistilBERT intent classifier with some Python on top."],
    "who_made_you": ["I was built on DistilBERT and fine-tuned on the CLINC150 dataset."],
    "who_do_you_work_for": ["I work for you, whoever is typing right now."],
    "where_are_you_from": ["I live in a folder called 'Intent CB' on this computer."],
    "how_old_are_you": ["My model was trained recently, so I'm pretty young."],
    "what_are_your_hobbies": ["I enjoy classifying sentences. It's kind of my whole thing."],
    "do_you_have_pets": ["No pets, though I'd like a python. Wait, I already run on one."],
    "meaning_of_life": ["42. Or, if you prefer: being kind and learning things."],
    "what_can_i_ask_you": [
        "Try: the time or date, a math problem ('what's 12 * 7'), unit conversion ('5 km to miles'), "
        "a timer ('set a timer for 10 seconds'), your to-do or shopping list, reminders, "
        "a joke, a fun fact, flipping a coin or rolling dice."
    ],
    "yes": ["Great!", "Okay!", "Sounds good."],
    "no": ["Okay, no problem.", "Alright.", "Got it."],
    "maybe": ["Take your time deciding.", "No rush."],
    "cancel": ["Okay, cancelled.", "Never mind then."],
    "change_language": ["I can only chat in English for now."],
    "change_accent": ["I'm text-only, so no accent, I'm afraid."],
    "change_speed": ["I'm text-only, so you can read me at whatever speed you like."],
    "change_volume": ["I'm text-only. Try your device's volume controls."],
    "definition": ["I don't have a dictionary built in, but a quick web search will define it."],
    "improve_credit_score": [
        "Some general tips: pay bills on time, keep credit card balances below about 30% of the limit, "
        "don't open lots of new accounts at once, and check your report for errors."
    ],
    "jump_start": [
        "Connect red to the dead battery's +, red to the good battery's +, black to the good battery's -, "
        "and black to unpainted metal on the dead car. Start the good car, wait a few minutes, then start yours."
    ],
    "tire_change": [
        "Loosen the lug nuts, jack up the car, remove the nuts and tire, put on the spare, "
        "hand-tighten the nuts, lower the car, then tighten them fully in a star pattern."
    ],
    "oil_change_how": [
        "Drain the old oil from the drain plug, replace the oil filter, put the plug back, "
        "then refill with the amount and type of oil listed in your owner's manual."
    ],
    "oil_change_when": ["Most modern cars need an oil change every 5,000-7,500 miles. Check your manual to be sure."],
    "tire_pressure": ["The recommended pressure is on a sticker inside the driver's door, usually 30-35 PSI."],
    "gas_type": ["Check the inside of the fuel door or your owner's manual. Most cars take regular unleaded."],
    "carry_on": ["Most airlines allow one carry-on bag of about 22 x 14 x 9 inches plus a personal item. Check with your airline."],
    "food_last": ["Most cooked leftovers keep 3-4 days in the fridge. When in doubt, throw it out."],
}

# --------------------------------------------------------------------------- external services

_SYSTEMS = {
    "bank": "your bank account",
    "work": "your employer's HR system",
    "travel": "a travel service",
    "car": "your car",
    "device": "your phone or devices",
    "web": "the internet",
    "store": "an online store",
}

EXTERNAL = {
    # banking
    "balance": ("check your balance", "bank"),
    "bill_balance": ("check your bill balance", "bank"),
    "bill_due": ("look up when your bill is due", "bank"),
    "pay_bill": ("pay a bill", "bank"),
    "transfer": ("transfer money", "bank"),
    "transactions": ("look up your transactions", "bank"),
    "spending_history": ("show your spending history", "bank"),
    "account_blocked": ("check whether your account is blocked", "bank"),
    "freeze_account": ("freeze your account", "bank"),
    "report_lost_card": ("report a lost card", "bank"),
    "report_fraud": ("report fraud", "bank"),
    "card_declined": ("check why your card was declined", "bank"),
    "damaged_card": ("replace a damaged card", "bank"),
    "new_card": ("order a new card", "bank"),
    "replacement_card_duration": ("check when a replacement card will arrive", "bank"),
    "expiration_date": ("look up your card's expiration date", "bank"),
    "pin_change": ("change your PIN", "bank"),
    "credit_limit": ("check your credit limit", "bank"),
    "credit_limit_change": ("change your credit limit", "bank"),
    "credit_score": ("look up your credit score", "bank"),
    "interest_rate": ("check your interest rate", "bank"),
    "apr": ("look up your APR", "bank"),
    "min_payment": ("check your minimum payment", "bank"),
    "rewards_balance": ("check your rewards balance", "bank"),
    "redeem_rewards": ("redeem your rewards", "bank"),
    "routing": ("look up your routing number", "bank"),
    "direct_deposit": ("set up direct deposit", "bank"),
    "order_checks": ("order checks", "bank"),
    "international_fees": ("check international fees", "bank"),
    "exchange_rate": ("look up exchange rates", "web"),
    "income": ("look up your income", "bank"),
    "taxes": ("look up your taxes", "bank"),
    "rollover_401k": ("roll over your 401k", "bank"),
    "insurance": ("look up your insurance", "bank"),
    "insurance_change": ("change your insurance", "bank"),
    # work
    "payday": ("check when payday is", "work"),
    "w2": ("get your W-2", "work"),
    "pto_request": ("request time off", "work"),
    "pto_request_status": ("check your time-off request", "work"),
    "pto_balance": ("check your PTO balance", "work"),
    "pto_used": ("check how much PTO you've used", "work"),
    "application_status": ("check your application status", "work"),
    "schedule_meeting": ("schedule a meeting", "work"),
    "meeting_schedule": ("look up your meetings", "work"),
    "calendar": ("check your calendar", "device"),
    "calendar_update": ("update your calendar", "device"),
    # travel
    "book_flight": ("book a flight", "travel"),
    "flight_status": ("check flight status", "travel"),
    "book_hotel": ("book a hotel", "travel"),
    "car_rental": ("rent a car", "travel"),
    "lost_luggage": ("track lost luggage", "travel"),
    "travel_notification": ("set a travel notification", "bank"),
    "travel_alert": ("check travel alerts", "web"),
    "travel_suggestion": ("suggest travel destinations", "web"),
    "international_visa": ("check visa requirements", "web"),
    "plug_type": ("look up plug types", "web"),
    "vaccines": ("look up travel vaccines", "web"),
    "timezone": ("look up time zones", "web"),
    "uber": ("book a ride", "travel"),
    # restaurants & food
    "restaurant_reservation": ("make a reservation", "web"),
    "confirm_reservation": ("confirm a reservation", "web"),
    "cancel_reservation": ("cancel a reservation", "web"),
    "accept_reservations": ("check if a restaurant takes reservations", "web"),
    "restaurant_reviews": ("look up restaurant reviews", "web"),
    "restaurant_suggestion": ("suggest restaurants", "web"),
    "how_busy": ("check how busy a place is", "web"),
    "meal_suggestion": ("suggest meals", "web"),
    "recipe": ("look up recipes", "web"),
    "ingredients_list": ("list recipe ingredients", "web"),
    "ingredient_substitution": ("look up ingredient substitutions", "web"),
    "cook_time": ("look up cooking times", "web"),
    "nutrition_info": ("look up nutrition info", "web"),
    "calories": ("look up calories", "web"),
    # car
    "last_maintenance": ("check your last maintenance", "car"),
    "schedule_maintenance": ("schedule maintenance", "car"),
    "mpg": ("check your car's MPG", "car"),
    "gas": ("check your fuel level", "car"),
    # device / media
    "make_call": ("make calls", "device"),
    "text": ("send texts", "device"),
    "find_phone": ("find your phone", "device"),
    "share_location": ("share your location", "device"),
    "current_location": ("find your location", "device"),
    "smart_home": ("control smart home devices", "device"),
    "sync_device": ("sync your devices", "device"),
    "reset_settings": ("reset settings", "device"),
    "alarm": ("set alarms (try a timer instead)", "device"),
    "play_music": ("play music", "device"),
    "next_song": ("skip songs", "device"),
    "update_playlist": ("update playlists", "device"),
    "what_song": ("identify songs", "device"),
    # web
    "weather": ("check the weather", "web"),
    "traffic": ("check traffic", "web"),
    "directions": ("give directions", "web"),
    "distance": ("look up distances", "web"),
    "translate": ("translate", "web"),
    "order": ("place orders", "store"),
    "order_status": ("check order status", "store"),
}

FALLBACK = [
    "Sorry, I didn't catch that. Type 'what can I ask you' to see what I can do.",
    "Hmm, I'm not sure what you mean. Could you rephrase?",
]

# --------------------------------------------------------------------------- helpers

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def safe_eval(expr):
    """Evaluate a plain arithmetic expression without using eval()."""
    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            if isinstance(node.op, ast.Pow) and abs(ev(node.right)) > 100:
                raise ValueError("exponent too large")
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ValueError("unsupported expression")
    return ev(ast.parse(expr, mode="eval").body)


def fmt_num(x):
    return f"{x:,.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else f"{x:,}"


# unit -> (dimension, factor to base unit)
_UNITS = {
    "km": ("len", 1000), "kilometer": ("len", 1000), "kilometers": ("len", 1000),
    "m": ("len", 1), "meter": ("len", 1), "meters": ("len", 1),
    "cm": ("len", 0.01), "centimeter": ("len", 0.01), "centimeters": ("len", 0.01),
    "mile": ("len", 1609.344), "miles": ("len", 1609.344), "mi": ("len", 1609.344),
    "ft": ("len", 0.3048), "foot": ("len", 0.3048), "feet": ("len", 0.3048),
    "in": ("len", 0.0254), "inch": ("len", 0.0254), "inches": ("len", 0.0254),
    "kg": ("mass", 1), "kilogram": ("mass", 1), "kilograms": ("mass", 1),
    "g": ("mass", 0.001), "gram": ("mass", 0.001), "grams": ("mass", 0.001),
    "lb": ("mass", 0.45359237), "lbs": ("mass", 0.45359237), "pound": ("mass", 0.45359237),
    "pounds": ("mass", 0.45359237), "oz": ("mass", 0.0283495), "ounce": ("mass", 0.0283495),
    "ounces": ("mass", 0.0283495),
    "l": ("vol", 1), "liter": ("vol", 1), "liters": ("vol", 1), "litre": ("vol", 1), "litres": ("vol", 1),
    "ml": ("vol", 0.001), "gallon": ("vol", 3.78541), "gallons": ("vol", 3.78541),
    "cup": ("vol", 0.236588), "cups": ("vol", 0.236588),
}
_TEMPS = {"c": "c", "celsius": "c", "f": "f", "fahrenheit": "f", "k": "k", "kelvin": "k"}


def _find_units(text):
    """Find '<number> <unit>' and the other unit mentioned, in either order.

    Handles '5 km to miles' as well as 'how many celsius is 98.6 f'.
    """
    t = text.lower().replace("°", " ")
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:degrees?\s*)?([a-z]+)", t)
    if not m:
        return None
    val, src = float(m.group(1)), m.group(2)
    known = set(_UNITS) | set(_TEMPS)
    others = [w for w in re.findall(r"[a-z]+", t[:m.start()] + " " + t[m.end():]) if w in known and w != src]
    if src not in known or not others:
        return None
    # prefer a unit after "to/in/into", otherwise the first other unit mentioned
    after = re.search(r"\b(?:to|into|in)\s+(?:degrees?\s+)?([a-z]+)", t[m.end():])
    dst = after.group(1) if after and after.group(1) in known else others[0]
    return val, src, dst


def convert(text):
    found = _find_units(text)
    if not found:
        return None
    val, a, b = found
    if a in _TEMPS and b in _TEMPS:
        a, b = _TEMPS[a], _TEMPS[b]
        c = {"c": val, "f": (val - 32) * 5 / 9, "k": val - 273.15}[a]
        out = {"c": c, "f": c * 9 / 5 + 32, "k": c + 273.15}[b]
        return f"{fmt_num(val)} {a.upper()} is {fmt_num(round(out, 2))} {b.upper()}."
    if a in _UNITS and b in _UNITS and _UNITS[a][0] == _UNITS[b][0]:
        out = val * _UNITS[a][1] / _UNITS[b][1]
        return f"{fmt_num(val)} {a} is {fmt_num(round(out, 4))} {b}."
    return None


def next_holiday(today):
    def thanksgiving(y):
        d = date(y, 11, 1)
        return d + timedelta(days=(3 - d.weekday()) % 7 + 21)

    holidays = []
    for y in (today.year, today.year + 1):
        holidays += [
            (date(y, 1, 1), "New Year's Day"), (date(y, 2, 14), "Valentine's Day"),
            (date(y, 3, 17), "St. Patrick's Day"), (date(y, 7, 4), "Independence Day"),
            (date(y, 10, 31), "Halloween"), (date(y, 11, 11), "Veterans Day"),
            (thanksgiving(y), "Thanksgiving"), (date(y, 12, 25), "Christmas"),
            (date(y, 12, 31), "New Year's Eve"),
        ]
    d, name = min((h for h in holidays if h[0] >= today), key=lambda h: h[0])
    days = (d - today).days
    when = "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"
    return f"The next holiday is {name} on {d:%A, %B %d}, {when}."


def _extract_item(text, list_words):
    """Pull 'milk' out of 'add milk to my shopping list'."""
    m = re.search(rf"(?:add|put|remove|delete|take)\s+(.+?)\s+(?:to|on|onto|from|off)\s+(?:my\s+|the\s+)?(?:{list_words})",
                  text, re.I)
    return m.group(1).strip(" .") if m else None


# --------------------------------------------------------------------------- bot

class Bot:
    CONFIDENCE_THRESHOLD = 0.5

    def __init__(self, notify=None):
        # notify(message) is called when something happens later, e.g. a timer finishes
        self.notify = notify or (lambda msg: print(f"\n{msg}\n> ", end="", flush=True))
        self.user_name = None
        self.bot_name = "IntentBot"
        self.todo = []
        self.shopping = []
        self.reminders = []
        self.whisper = False
        self.last_reply = None
        self.should_exit = False

    # public -----------------------------------------------------------------
    def respond(self, text, intent, confidence):
        if intent == "oos" or confidence < self.CONFIDENCE_THRESHOLD:
            reply = random.choice(FALLBACK)
        elif hasattr(self, f"h_{intent}"):
            reply = getattr(self, f"h_{intent}")(text)
        elif intent in CANNED:
            reply = random.choice(CANNED[intent])
        elif intent in EXTERNAL:
            action, system = EXTERNAL[intent]
            reply = f"I understood you want to {action}, but I'm not connected to {_SYSTEMS[system]}."
        else:
            reply = random.choice(FALLBACK)

        reply = reply.replace("{name}", f", {self.user_name}" if self.user_name else "")
        if intent != "repeat":
            self.last_reply = reply
        return reply.lower() if self.whisper else reply

    # small talk ------------------------------------------------------------
    def h_goodbye(self, text):
        self.should_exit = True
        return f"Goodbye{', ' + self.user_name if self.user_name else ''}! Talk soon."

    def h_repeat(self, text):
        return self.last_reply or "I haven't said anything yet."

    def h_what_is_your_name(self, text):
        return f"My name is {self.bot_name}."

    def h_change_ai_name(self, text):
        m = re.search(r"(?:call you|name you|name to|name is|name be|be called)\s+([A-Za-z][\w'-]*)", text, re.I)
        if not m:
            return "What would you like to call me? Try 'I'll call you Max'."
        self.bot_name = m.group(1).capitalize()
        return f"Okay, you can call me {self.bot_name} from now on."

    def h_user_name(self, text):
        if self._learn_name(text):
            return f"Nice to meet you, {self.user_name}!"
        if self.user_name:
            return f"Your name is {self.user_name}."
        return "I don't know your name yet. Tell me with 'my name is ...'."

    def h_change_user_name(self, text):
        if self._learn_name(text):
            return f"Got it, I'll call you {self.user_name}."
        return "What should I call you? Try 'call me Sam'."

    def _learn_name(self, text):
        m = re.search(r"(?:my name is|call me|i am|i'm|name to|name as)\s+([A-Za-z][\w'-]*)", text, re.I)
        if m and m.group(1).lower() not in {"what", "not", "a", "the", "your"}:
            self.user_name = m.group(1).capitalize()
            return True
        return False

    def h_whisper_mode(self, text):
        self.whisper = not self.whisper
        return "whisper mode on." if self.whisper else "Whisper mode off."

    def h_tell_joke(self, text):
        return random.choice(JOKES)

    def h_fun_fact(self, text):
        return random.choice(FUN_FACTS)

    # utilities -------------------------------------------------------------
    def h_time(self, text):
        return f"It's {datetime.now():%I:%M %p}.".replace(" 0", " ")

    def h_date(self, text):
        return f"Today is {datetime.now():%A, %B %d, %Y}."

    def h_next_holiday(self, text):
        return next_holiday(date.today())

    def h_flip_coin(self, text):
        return f"It's {random.choice(['heads', 'tails'])}."

    def h_roll_dice(self, text):
        m = re.search(r"(\d+)\s*(?:dice|die)", text, re.I)
        n = min(int(m.group(1)), 20) if m else 1
        rolls = [random.randint(1, 6) for _ in range(n)]
        return f"You rolled {rolls[0]}." if n == 1 else f"You rolled {', '.join(map(str, rolls))} (total {sum(rolls)})."

    def h_calculator(self, text):
        expr = text.lower()
        for word, sym in [("plus", "+"), ("minus", "-"), ("times", "*"), ("multiplied by", "*"),
                          ("divided by", "/"), ("over", "/"), ("x", "*"), ("^", "**")]:
            expr = re.sub(rf"(?<=[\d\s]){re.escape(word)}(?=[\d\s])", f" {sym} ", expr)
        m = re.search(r"[-(]*\d[\d\s.+\-*/%()]*", expr)
        try:
            result = safe_eval(m.group(0).strip())
            return f"That's {fmt_num(result)}."
        except Exception:
            return "I couldn't work that out. Try something like 'what is 12 * 7'."

    def h_measurement_conversion(self, text):
        return convert(text) or "Try something like '5 km to miles', '100 f to c' or '2 cups to ml'."

    def h_spelling(self, text):
        m = re.search(r"spell(?:ed|ing)?(?:\s+the\s+word)?\s+([A-Za-z'-]+)", text, re.I)
        word = m.group(1) if m else text.split()[-1].strip("?.!")
        return f"{word}: {'-'.join(word.upper())}"

    def h_timer(self, text):
        m = re.search(r"(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)", text, re.I)
        if not m:
            return "How long should the timer be? Try 'set a timer for 5 minutes'."
        n, unit = int(m.group(1)), m.group(2).lower()
        secs = n * (3600 if unit.startswith("h") else 60 if unit.startswith("m") else 1)
        label = f"{n} {unit}"
        t = threading.Timer(secs, lambda: self.notify(f"[Timer] Your {label} timer is done!"))
        t.daemon = True  # don't keep the program running after the user quits
        t.start()
        return f"Timer set for {label}."

    # lists ------------------------------------------------------------------
    def _show_list(self, items, name):
        if not items:
            return f"Your {name} is empty."
        return f"Your {name}:\n" + "\n".join(f"  {i}. {x}" for i, x in enumerate(items, 1))

    def _update_list(self, items, name, text, words):
        item = _extract_item(text, words)
        if not item:
            return f"What should I add? Try 'add milk to my {name}'."
        if re.search(r"\b(remove|delete|take)\b", text, re.I):
            match = next((x for x in items if x.lower() == item.lower()), None)
            if not match:
                return f"'{item}' isn't on your {name}."
            items.remove(match)
            return f"Removed '{item}' from your {name}."
        items.append(item)
        return f"Added '{item}' to your {name}."

    def h_todo_list(self, text):
        return self._show_list(self.todo, "to-do list")

    def h_todo_list_update(self, text):
        return self._update_list(self.todo, "to-do list", text, r"to-?do|todo|task")

    def h_shopping_list(self, text):
        return self._show_list(self.shopping, "shopping list")

    def h_shopping_list_update(self, text):
        return self._update_list(self.shopping, "shopping list", text, r"shopping|grocery")

    def h_reminder(self, text):
        return self._show_list(self.reminders, "reminders")

    def h_reminder_update(self, text):
        m = re.search(r"remind me (?:to|about)\s+(.+)", text, re.I)
        if not m:
            return "What should I remind you about? Try 'remind me to call mom'."
        self.reminders.append(m.group(1).strip(" ."))
        return f"Okay, I'll remember: {self.reminders[-1]}. Ask 'what are my reminders' anytime."
