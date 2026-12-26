"""Press Enter, and Claude looks at your screen and answers.

Setup:  pip install pillow
Run:    python ask_screen.py

Each capture is sent to Anthropic's API and billed to your API key.
Close anything private before you press Enter.
"""
import base64
import getpass
import io
import json
import os
import time
import urllib.error
import urllib.request

from PIL import ImageGrab

MODEL = "claude-sonnet-5-6"


def capture():
    image = ImageGrab.grab().convert("RGB")  # main screen only
    image.thumbnail((1568, 1568))  # smaller picture, lower cost
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return base64.b64encode(buffer.getvalue()).decode()


def ask(key, picture, question):
    body = {
        "model": MODEL,
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": [
            {"type": "image", "source": {
                "type": "base64", "media_type": "image/jpeg", "data": picture}},
            {"type": "text", "text": question},
        ]}],
    }
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode(),
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        reply = json.load(response)
    return "".join(b["text"] for b in reply["content"] if b["type"] == "text")


def main():
    key = os.environ.get("ANTHROPIC_API_KEY") or getpass.getpass(
        "Paste your API key (it stays hidden): ")
    while True:
        question = input("\nType a question and press Enter (q to quit): ").strip()
        if question.lower() == "q":
            break
        print("Capturing in 3 seconds. Switch to the screen you want.")
        time.sleep(3)
        try:
            picture = capture()
            print("Thinking...")
            print("\n" + ask(key.strip(), picture, question or "What is on my screen, and what should I do next?"))
        except urllib.error.HTTPError as error:
            print(f"API error {error.code}: {error.read().decode()}")
        except Exception as error:
            print(f"Something went wrong: {error}")


if __name__ == "__main__":
    main()
