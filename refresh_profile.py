"""Refresh only the README star count from public repositories."""
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "naborajs-profile"}), timeout=15) as response:
        return response.read()

def github(path):
    return json.loads(fetch("https://api.github.com/" + path))

def stars():
    total = 0
    for page in range(1, 101):
        repos = github(f"users/naborajs/repos?type=owner&per_page=100&page={page}")
        total += sum(r["stargazers_count"] for r in repos if not r["fork"])
        if len(repos) < 100:
            return f"⭐ **{total:,} stars** across my public repositories, excluding forks."

if __name__ == "__main__":
    path = Path("README.md")
    content = path.read_text(encoding="utf8")
    start, end = "<!-- stars -->", "<!-- /stars -->"
    if content.count(start) != 1 or content.count(end) != 1:
        raise ValueError("Expected one pair of star markers")
    body = stars()
    if not body:
        raise ValueError("No star count")
    block = f"{start}\n{body}\n{end}"
    if "--preview" in sys.argv:
        print(block)
    else:
        updated = content[:content.index(start)] + block + content[content.index(end)+len(end):]
        path.write_text(updated, encoding="utf8")
