"""Pesquisa na internet (DuckDuckGo HTML)."""

import re
import requests


def search(query, max_results=5):
    """Busca no DuckDuckGo. Retorna lista de dicts {title, url}."""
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
