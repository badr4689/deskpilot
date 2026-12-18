"""Vision brain: screenshot + task -> JSON actions.

Works with any OpenAI-compatible endpoint (OpenAI, OpenRouter, local
servers...). The user brings their own API key; it stays on their PC.
"""
import base64
import json

import requests

SYSTEM = """You control a Windows PC from screenshots. Reply with ONLY a JSON
object, no markdown:
{"thought": "short", "actions": [ ... ], "done": false}
Actions: click{x,y} double_click{x,y} right_click{x,y} move{x,y}
type{text} key{keys like "ctrl+t" or "ENTER"} scroll{x,y,delta}
wait{ms} open{target} focus{app} screenshot{}
Rules:
- Coordinates are pixels in the screenshot you were given.
- focus the target app before typing; open apps with "open" then "focus".
- Small batches (max 5 actions), then you get a fresh screenshot.
- Never type passwords or verification codes. If a login is needed,
  set done=true and explain in thought.
- Set done=true when the task is complete or impossible."""


class Brain:
    def __init__(self, base_url, api_key, model):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.history = []

    def decide(self, task, screenshot_path, width, height):
        with open(screenshot_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()
        messages = [{"role": "system", "content": SYSTEM}]
        messages += self.history[-6:]
        messages.append({
            "role": "user",
            "content": [
                {"type": "text",
                 "text": f"Task: {task}\nScreenshot is {width}x{height}."},
                {"type": "image_url",
                 "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
            ],
        })
        r = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "messages": messages, "temperature": 0.2},
            timeout=120,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
        text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        plan = json.loads(text)
        self.history.append({"role": "assistant", "content": text})
        return plan
