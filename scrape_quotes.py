import json
import time
from dataclasses import dataclass, asdict
from typing import List, Dict, Set, Optional
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

BASE_URL = "https://quotes.toscrape.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; HW9-Scraper/1.0)"}
OUT_DIR = Path("data")
OUT_DIR.mkdir(parents=True, exist_ok=True)


class FetchError(Exception):
    pass


@retry(reraise=True,
       stop=stop_after_attempt(3),
       wait=wait_exponential(multiplier=1, min=1, max=8),
       retry=retry_if_exception_type(FetchError))
def fetch(url: str) -> requests.Response:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    if resp.status_code != 200:
        raise FetchError(f"HTTP {resp.status_code} for {url}")
    return resp


@dataclass
class Quote:
    text: str
    author: str
    tags: List[str]


@dataclass
class Author:
    name: str
    born_date: Optional[str]
    born_location: Optional[str]
    description: Optional[str]


def parse_author_page(url: str) -> Author:
    r = fetch(url)
    soup = BeautifulSoup(r.text, "html.parser")
    name = soup.select_one("h3.author-title")
    born_date = soup.select_one(".author-born-date")
    born_location = soup.select_one(".author-born-location")
    description = soup.select_one(".author-description")
    return Author(
        name=name.get_text(strip=True) if name else None,
        born_date=born_date.get_text(strip=True) if born_date else None,
        born_location=born_location.get_text(strip=True) if born_location else None,
        description=description.get_text(strip=True) if description else None,
    )


def scrape() -> Dict[str, List[Dict]]:
    quotes: List[Quote] = []
    authors_seen: Set[str] = set()
    authors: Dict[str, Author] = {}

    page_url = f"{BASE_URL}/"
    while True:
        r = fetch(page_url)
        soup = BeautifulSoup(r.text, "html.parser")

        for q in soup.select(".quote"):
            text = q.select_one("span.text").get_text(strip=True)
            author = q.select_one("small.author").get_text(strip=True)
            tags = [t.get_text(strip=True) for t in q.select(".tags a.tag")]
            quotes.append(Quote(text=text, author=author, tags=tags))

            if author not in authors_seen:
                author_rel = q.select_one("span a[href*='/author/']")
                if author_rel and author_rel.get("href"):
                    author_url = BASE_URL + author_rel.get("href")
                    try:
                        authors[author] = parse_author_page(author_url)
                    except Exception:
                        authors[author] = Author(name=author, born_date=None, born_location=None, description=None)
                else:
                    authors[author] = Author(name=author, born_date=None, born_location=None, description=None)
                authors_seen.add(author)

        next_link = soup.select_one("li.next > a")
        if next_link and next_link.get("href"):
            page_url = BASE_URL + next_link.get("href")
            time.sleep(0.5)
        else:
            break

    quotes_json = [asdict(q) for q in quotes]
    authors_json = [asdict(a) for a in authors.values()]
    return {"quotes": quotes_json, "authors": authors_json}


if __name__ == "__main__":
    data = scrape()
    (OUT_DIR / "quotes.json").write_text(json.dumps(data["quotes"], ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "authors.json").write_text(json.dumps(data["authors"], ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved: data/quotes.json, data/authors.json")
