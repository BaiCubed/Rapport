"""ISTAS as a second timeline per user: mobile searches in English, each with the app it was typed into.

Download ``istas.json`` from https://github.com/aliannejadi/istas. Users with at least 20 searches are kept; the first
half of a user's searches is history, the next fifth is the validation split and the rest is the test split.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from ..memory import Episode
from ..text import app_key
from .androidintent import CHUNKS, FOLDS, Step, Task, User, compact

LEAST = 20
SAME = {  # other names of an app in the collection
    "googlechrome": "chrome", "chromebrowser": "chrome", "googlesearch": "google", "googleapp": "google", "googlemaps": "maps",
    "amazon": "amazonshopping", "playstore": "googleplaystore", "googleplay": "googleplaystore", "googlephotos": "photos",
    "samsunginternetbrowser": "samsunginternet", "samsungbrowser": "samsunginternet", "facebookmessenger": "messenger",
    "googlecalendar": "calendar", "googledrive": "drive", "mozillafirefox": "firefox", "microsoftoutlook": "outlook",
    "yahoomailapp": "yahoomail", "x": "twitter", "googlemail": "gmail",
}  # fmt: skip


def key(name: str | None) -> str:
    """One key per app: letters and digits only, with the spelling variants of `SAME` merged."""
    plain = re.sub(r"[\W_]+", "", (name or "").lower())
    plain = SAME.get(plain, plain)
    short = plain.removesuffix("app") if len(plain) > 5 else plain
    return SAME.get(short, short)


def same_app(a: str | None, b: str | None) -> bool:
    return bool(key(a)) and key(a) == key(b)


def load(path: str | Path, split: str = "test", screen: str = "") -> list[User]:
    """screen: the picture of a home screen that the agent sees, e.g. ``samples/desktop.jpg`` of PersonalAlign."""
    columns = json.loads(Path(path).read_text(encoding="utf-8"))
    searches: dict[str, list[tuple[int, str, str]]] = defaultdict(list)
    for i, request in columns["Query"].items():
        if request.strip() and key(columns["App"][i]):
            row = columns["timestamp"][i], " ".join(request.split()), _title(columns["App"][i])
            searches[str(columns["UserID"][i])].append(row)

    everyone = sorted(user for user, rows in searches.items() if len(rows) >= LEAST)
    users = []
    for user in sorted(everyone, key=int):
        episodes = []
        for i, (stamp, request, app) in enumerate(sorted(searches[user], key=lambda row: row[:2])):
            time = datetime.fromtimestamp(stamp / 1000, timezone.utc).replace(microsecond=0, tzinfo=None)
            action = compact({"type": "open_app", "app": app})
            episodes.append(Episode(app, request, (action,), time, "", request, f"{user}_{time:%Y%m%d_%H%M%S}_{i:04d}"))
        n = len(episodes)
        a, b = round(0.5 * n), round(0.7 * n)
        asked = episodes[b:] if split == "test" else episodes[a:b]
        tasks = [
            Task(e.request, e, (Step({"type": "open_app", "app": e.app}, screen),), min(CHUNKS - 1, CHUNKS * i // len(asked)))
            for i, e in enumerate(asked)
        ]
        names = {key(e.app): e.app for e in episodes}
        aliases = {app_key(e.app): e.app for e in episodes} | {k: names[v] for k, v in SAME.items() if v in names}
        users.append(User(user, episodes[:a], tasks, aliases, same_app, strict=True, fold=everyone.index(user) % FOLDS))
    return users


def _title(label: str) -> str:
    """``google_play_store`` -> ``Google Play Store``"""
    return " ".join(word[:1].upper() + word[1:] for word in label.replace("_", " ").split())
