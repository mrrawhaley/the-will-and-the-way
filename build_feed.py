#!/usr/bin/env python3
"""Rebuild docs/feed.xml from the episode files in docs/episodes/."""
import sys
import xml.etree.ElementTree as ET
from email.utils import formatdate, parsedate_to_datetime
from pathlib import Path

SITE = "https://mrrawhaley.github.io/the-will-and-the-way"
NOTICE = ("Scripture quotations taken from the (NASB®) New American Standard Bible®, Copyright © 1960, 1971, 1977, 1995 by The Lockman Foundation. Used by permission. All rights reserved. "
          "www.Lockman.org")
ATOM = "http://www.w3.org/2005/Atom"
DOCS = Path(__file__).resolve().parent / "docs"
FEED = DOCS / "feed.xml"
FIELDS = ("title", "verse/reference", "verse/version", "verse/text",
          "acknowledge", "inspire", "aspire")


def read_episode(path):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as err:
        sys.exit(f"{path.name}: not valid XML ({err})")
    data = {f: " ".join((root.findtext(f) or "").split()) for f in FIELDS}
    missing = [f for f in FIELDS if not data[f]]
    if root.tag != "twatw" or missing:
        sys.exit(f"{path.name}: needs a <twatw> root and these fields: {missing}")
    return data


def published_dates():
    """Keep each episode's original publication date."""
    if not FEED.exists():
        return {}
    items = ET.parse(FEED).getroot().iter("item")
    return {i.findtext("guid"): i.findtext("pubDate") for i in items}


def add(parent, tag, text=None, **attrs):
    node = ET.SubElement(parent, tag, attrs)
    node.text = text
    return node


def main():
    old, now = published_dates(), formatdate(usegmt=True)
    episodes = []
    for path in (DOCS / "episodes").glob("*.xml"):
        url = f"{SITE}/episodes/{path.name}"
        episodes.append((old.get(url, now), url, read_episode(path)))
    episodes.sort(key=lambda e: (parsedate_to_datetime(e[0]), e[1]), reverse=True)

    ET.register_namespace("atom", ATOM)
    rss = ET.Element("rss", version="2.0")
    channel = add(rss, "channel")
    add(channel, "title", "The Will and The Way")
    add(channel, "link", f"{SITE}/")
    add(channel, "description",
        "Short, inspirational, actionable, Bible-based messages.")
    add(channel, "language", "en-us")
    add(channel, "copyright", NOTICE)
    add(channel, f"{{{ATOM}}}link", href=f"{SITE}/feed.xml",
        rel="self", type="application/rss+xml")
    for date, url, ep in episodes:
        item = add(channel, "item")
        add(item, "title", ep["title"])
        add(item, "link", url)
        add(item, "guid", url, isPermaLink="true")
        add(item, "pubDate", date)
        add(item, "description", f"{ep['verse/text']} ({ep['verse/reference']}, "
            f"{ep['verse/version']}) Aspire: {ep['aspire']}")

    ET.indent(rss)
    ET.ElementTree(rss).write(FEED, encoding="utf-8", xml_declaration=True)
    print(f"{FEED.name}: {len(episodes)} episode(s)")


if __name__ == "__main__":
    main()
