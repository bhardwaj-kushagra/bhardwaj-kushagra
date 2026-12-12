#!/usr/bin/env python3
"""Swap the joke between the COFFEE-BREAK markers in README.md for a fresh one.

Source: JokeAPI (https://jokeapi.dev), Programming category, safe-mode, every
flag blacklisted. If the API is down, or sends anything not marked safe, the
README is left exactly as it was. Standard library only.
"""
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
URL = (
    "https://v2.jokeapi.dev/joke/Programming"
    "?blacklistFlags=nsfw,religious,political,racist,sexist,explicit&safe-mode"
)
START = "<!-- COFFEE-BREAK:START -->"
END = "<!-- COFFEE-BREAK:END -->"


def fetch() -> dict:
    req = urllib.request.Request(URL, headers={"User-Agent": "kushagratory-coffee-break"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def is_clean(joke: dict) -> bool:
    if joke.get("error") or joke.get("safe") is False:
        return False
    if any(joke.get("flags", {}).values()):
        return False
    if joke.get("type") == "single":
        return bool(joke.get("joke", "").strip())
    if joke.get("type") == "twopart":
        return bool(joke.get("setup", "").strip() and joke.get("delivery", "").strip())
    return False


def md_escape(text: str) -> str:
    text = html.escape(text.strip(), quote=False)  # & < > so nothing can close the marker comment
    return re.sub(r"([\\`*_\[\]#|~])", r"\\\1", text)


def quote(text: str) -> str:
    lines = md_escape(text).splitlines()
    return "\n".join(f"> {line}" if line.strip() else ">" for line in lines)


def render(joke: dict) -> str:
    if joke["type"] == "single":
        return quote(joke["joke"])
    return (
        f"{quote(joke['setup'])}\n\n"
        "<details><summary><sub>punchline</sub></summary>\n\n"
        f"{quote(joke['delivery'])}\n\n"
        "</details>"
    )


def main() -> int:
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print("COFFEE-BREAK markers are missing from README.md", file=sys.stderr)
        return 1
    try:
        joke = fetch()
    except Exception as exc:  # network trouble is not worth a red workflow
        print(f"joke API unreachable ({exc}); README left as is")
        return 0
    if not is_clean(joke):
        print("joke not marked safe or malformed; README left as is")
        return 0
    block = f"{START}\n{render(joke)}\n{END}"
    pattern = re.escape(START) + r".*?" + re.escape(END)
    new_text = re.sub(pattern, lambda _m: block, text, count=1, flags=re.S)
    if new_text == text:
        print("same joke as last time")
        return 0
    README.write_text(new_text, encoding="utf-8")
    print("fresh joke brewed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
