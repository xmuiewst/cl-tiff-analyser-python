from __future__ import annotations

import json
import re
import urllib.request

REPOSITORY = 'xmuiewst/odemis-tiff-analyser-install'
RELEASES_API = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
RELEASES_PAGE = f'https://github.com/{REPOSITORY}/releases/latest'


def parse_version(text: str) -> tuple:
    numbers = re.findall(r'\d+', text or '')
    return tuple(int(n) for n in numbers[:3]) if numbers else ()


def latest_tag(timeout: float = 6.0) -> str | None:
    request = urllib.request.Request(
        RELEASES_API,
        headers={'User-Agent': 'ODEMIS-Analyser', 'Accept': 'application/vnd.github+json'},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    return payload.get('tag_name')


def check(current: str, timeout: float = 6.0) -> tuple[str, str] | None:
    """Return (tag, url) when a newer release exists, otherwise None."""
    try:
        tag = latest_tag(timeout)
    except Exception:
        return None
    if not tag:
        return None
    remote = parse_version(tag)
    local = parse_version(current)
    if not remote or not local:
        return None
    if remote > local:
        return tag, RELEASES_PAGE
    return None
