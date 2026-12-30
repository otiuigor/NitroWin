"""Pesquisa na internet (DuckDuckGo com fallback para Bing)."""

import base64
import html
import re

import requests


def search(query, max_results=5):
    """Busca na internet. Retorna lista de dicts {title, url}."""
    results = _ddg_search(query)
    if not results:
        results = _bing_search(query)
    return results[:max_results]


def _ddg_search(query, max_results=5):
    try:
        r = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return []
        results = []
        for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r.text):
            url = m.group(1)
            title = re.sub("<[^>]+>", "", m.group(2))
            results.append({"title": title, "url": url})
        if not results:
            for m in re.finditer(r'href="(https?://[^"]+)"', r.text):
                url = m.group(1)
                if "duckduckg" not in url:
                    results.append({"title": url, "url": url})
                    break
        return results[:max_results]
    except Exception:
        return []


def _bing_search(query, max_results=5):
    try:
        r = requests.get(
            "https://www.bing.com/search",
            params={"q": query},
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return []
        results = []
        for block in re.split(r'class="b_algo"', r.text)[1:]:
            url = _bing_url(block)
            if not url:
                continue
            m = re.search(r'<h2>.*?</h2>', block, re.S)
            if m:
                inner = re.sub(r"<[^>]+>", " ", m.group(0))
                title = " ".join(inner.split())
                if not title:
                    title = url
            else:
                title = url
            results.append({"title": html.unescape(title), "url": url})
            if len(results) >= max_results:
                break
        return results
    except Exception:
        return []


def _bing_url(block):
    m = re.search(r'u=a1([A-Za-z0-9_\-]+)', block)
    if not m:
        return None
    b64 = m.group(1)
    b64 += "=" * (-len(b64) % 4)
    try:
        return base64.urlsafe_b64decode(b64).decode("utf-8", errors="ignore")
    except Exception:
        return None
