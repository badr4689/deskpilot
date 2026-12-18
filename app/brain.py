"""Vision brain: screenshot + task -> JSON actions.

Works with any OpenAI-compatible endpoint (OpenAI, OpenRouter, local
servers...). The user brings their own API key; it stays on their PC.
"""
import base64
import json
import re

import requests

SYSTEM = """You control a Windows PC from screenshots. Reply with ONLY a JSON
object, no markdown:
{"thought": "short", "actions": [ ... ], "done": false}
Actions: click{x,y} double_click{x,y} right_click{x,y} move{x,y}
type{text} key{keys like "ctrl+t" or "ENTER"} scroll{x,y,delta}
wait{ms} open{target} focus{app} screenshot{}
Example reply:
{"thought":"open notepad","actions":[{"action":"open","target":"notepad.exe"},{"action":"wait","ms":1500},{"action":"focus","app":"notepad"},{"action":"type","text":"Salam"}],"done":false}
Rules:
- Coordinates are pixels in the screenshot you were given, never 0-1 fractions.
- Every action is an object with an "action" field, exactly like the example.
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
        if not r.ok:
            raise RuntimeError(f"API {r.status_code}: {r.text[:400]}")
        text = r.json()["choices"][0]["message"]["content"]
        if isinstance(text, list):
            text = "".join(part.get("text", "") if isinstance(part, dict) else str(part)
                           for part in text)
        raw = str(text).strip()
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            return {"thought": raw[:500], "actions": [], "done": True}
        try:
            plan = json.loads(raw[start:end + 1])
        except json.JSONDecodeError:
            return {"thought": raw[:500], "actions": [], "done": True}
        if not isinstance(plan, dict):
            plan = {"thought": str(plan)[:500], "actions": [], "done": True}
        actions = plan.get("actions", [])
        if isinstance(actions, str):
            try:
                actions = json.loads(actions)
            except json.JSONDecodeError:
                actions = []
        if isinstance(actions, dict):
            actions = [actions]
        plan["actions"] = [a for a in actions if isinstance(a, dict) and a.get("action")]
        if not plan["actions"]:
            for name, x, y in re.findall(
                    r"(click|double_click|right_click|move|scroll)\s*\{\s*x\s*=\s*([0-9.]+)\s*,\s*y\s*=\s*([0-9.]+)",
                    raw):
                plan["actions"].append({"action": name, "x": float(x), "y": float(y)})
            for name, val in re.findall(
                    r'(type|open|focus|key)\s*\{\s*(?:text|target|app|keys)\s*=\s*"([^"]*)"', raw):
                field = {"type": "text", "open": "target", "focus": "app", "key": "keys"}[name]
                plan["actions"].append({"action": name, field: val})
        for a in plan["actions"]:
            for axis, size in (("x", width), ("y", height)):
                if isinstance(a.get(axis), (int, float)) and 0 < a[axis] <= 1:
                    a[axis] = round(a[axis] * size)
        plan.setdefault("thought", "")
        plan.setdefault("done", not plan["actions"])
        self.history.append({"role": "assistant", "content": raw})
        return plan
