"""Terminal chatbot powered by the intent classifier.

Usage:
    python chatbot.py           # chat
    python chatbot.py --debug   # also show the detected intent and confidence
"""
import sys

print("Loading model...")
from predict import predict  # noqa: E402  (loads the model)
from responses import Bot  # noqa: E402


def main():
    debug = "--debug" in sys.argv
    bot = Bot()
    print(f"{bot.bot_name}: Hi! Ask me anything, or type 'what can I ask you'. Say 'bye' to quit.\n")

    while not bot.should_exit:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue

        intent, confidence = predict(text, top_k=1)[0]
        if debug:
            print(f"  [{intent} {confidence:.2f}]")
        print(f"{bot.bot_name}: {bot.respond(text, intent, confidence)}\n")


if __name__ == "__main__":
    main()
