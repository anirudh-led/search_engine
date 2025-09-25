# simple_crawler.py
# Usage: python simple_crawler.py https://example.com 2
import sys
import time
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from collections import deque
import urllib.robotparser

USER_AGENT = "MyCrawlerBot/1.0 (+https://yourdomain.example)"

def can_fetch(url):
    rp = urllib.robotparser.RobotFileParser()
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        # if robots.txt unreachable, play safe and allow
        return True

def get_links(url):
    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, timeout=8)
        resp.raise_for_status()
    except Exception as e:
        print(f"[err] {url}: {e}")
        return [], None

    soup = BeautifulSoup(resp.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    links = set()
    for a in soup.find_all("a", href=True):
        href = a['href']
        normalized = urljoin(url, href)
        parsed = urlparse(normalized)
        # only keep http(s) pages
        if parsed.scheme in ("http", "https"):
            # remove fragments
            cleaned = normalized.split('#')[0]
            links.add(cleaned)
    return list(links), title

def crawl(start_url, max_depth=1, delay=1.0):
    seen = set()
    q = deque()
    q.append((start_url, 0))
    results = []
    domain = urlparse(start_url).netloc

    while q:
        url, depth = q.popleft()
        if url in seen:
            continue
        if depth > max_depth:
            continue
        if urlparse(url).netloc != domain:
            # stay on same domain (optional)
            continue
        if not can_fetch(url):
            print(f"[robots] skipping {url}")
            continue

        print(f"[visit] depth={depth} {url}")
        links, title = get_links(url)
        results.append({"url": url, "title": title})
        seen.add(url)

        # enqueue children
        for l in links:
            if l not in seen:
                q.append((l, depth + 1))

        time.sleep(delay)  # be polite

    return results

if __name__ == "__main__":
    start = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    depth = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    out = crawl(start, max_depth=depth, delay=0.8)
    for r in out:
        print(r)
