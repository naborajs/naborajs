"""Refresh only marked README sections from public sources."""
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "naborajs-profile"}), timeout=15) as response:
        return response.read()

def github(path):
    return json.loads(fetch("https://api.github.com/" + path))

def label(value):
    return re.sub(r"[^\w .,:+!?/–—-]", "", " ".join(html.unescape(value).split()))[:110]

def articles():
    feed = ET.fromstring(fetch("https://blog.naborajs.me/blogs/rss.xml"))
    links = {}
    for item in feed.findall(".//item"):
        url = item.findtext("link", "")
        if re.fullmatch(r"https://blog\.naborajs\.me/articles/[\w-]+/?", url):
            links[url] = label(item.findtext("title", ""))
    return "\n".join(f"- [{title}]({url})" for url, title in list(links.items())[:3] if title)

def stars():
    total = 0
    for page in range(1, 101):
        repos = github(f"users/naborajs/repos?type=owner&per_page=100&page={page}")
        total += sum(r["stargazers_count"] for r in repos if not r["fork"])
        if len(repos) < 100:
            return f"⭐ **{total:,} stars** across my public repositories, excluding forks."

def releases():
    names = ["birthday-bloom", "CloudDrive", "openblog", "FudCast", "Termux-Tor-IP-Rotator",
             "wb-agent", "personal-3d-portfolio-template-V1"]
    def latest(name):
        rows = github(f"repos/naborajs/{name}/releases?per_page=10")
        for row in rows:
            if row["draft"] or row["prerelease"]:
                continue
            url = row["html_url"]
            if re.fullmatch(f"https://github.com/naborajs/{name}/releases/tag/[a-zA-Z0-9._%+/-]+", url):
                return row["published_at"], f"- [{name} · {label(row['tag_name'])}]({url})"
    with ThreadPoolExecutor(4) as pool:
        rows = sorted(filter(None, pool.map(latest, names)), reverse=True)
    return "\n".join(f"{link} · {date[:10]}" for date, link in rows[:3])

if __name__ == "__main__":
    path = Path("README.md")
    content = path.read_text(encoding="utf8")
    for section in (stars, articles, releases):
        key = section.__name__
        start, end = f"<!-- {key} -->", f"<!-- /{key} -->"
        try:
            body = section()
            if not body:
                raise ValueError("No results")
        except Exception as error:
            print(f"::warning::Keeping previous {key} ({error})")
            continue
        block = f"{start}\n{body}\n{end}"
        if "--preview" in sys.argv:
            print(block)
            continue
        if content.count(start) != 1 or content.count(end) != 1:
            raise ValueError(key)
        content = content[:content.index(start)] + block + content[content.index(end)+len(end):]
    if "--preview" not in sys.argv:
        path.write_text(content, encoding="utf8")
