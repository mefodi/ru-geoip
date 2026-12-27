#!/usr/bin/env python3
"""Daily mirror of the RU IPv4 list from ipverse/geo-ip-blocks.

Takes the last commit of the upstream repository, downloads the list at
exactly that commit, checks it strictly and writes ru-ipv4.txt:

  # ru-geoip v1
  # source-date: 2026-12-27T02:38:12Z      <- date of the upstream commit
  2.26.8.0/24
  ...

Any doubt: exit code 1, the file is left as it was. Python stdlib only.
"""

import ipaddress
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

UPSTREAM = "ipverse/geo-ip-blocks"
BRANCH = "master"
PATH = "country/ru/ru-ipv4.txt"
UPSTREAM_HEADER = ("# Country: Russia (RU)", "# Address family: IPv4")
HEADER = "# ru-geoip v1"
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ru-ipv4.txt")

MAX_BYTES = 4 * 1024 * 1024
COUNT = (8000, 20000)
COVERAGE = (20000000, 80000000)
PREFIX = (12, 32)
RETRY_PAUSES = (5, 20, 60)      # seconds; GitHub sometimes answers 503


class Rejected(Exception):
    pass


def get(url, headers=None):
    req = urllib.request.Request(url, headers=dict(headers or {}, **{"User-Agent": "ru-geoip"}))
    for pause in RETRY_PAUSES + (None,):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read(MAX_BYTES + 1)
            break
        except OSError as e:    # HTTPError and URLError are OSError
            permanent = isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429
            if pause is None or permanent:
                raise
            print("retry in %d s: %s" % (pause, e), file=sys.stderr)
            time.sleep(pause)
    if len(data) > MAX_BYTES:
        raise Rejected("response is too large")
    return data


def latest_commit():
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    c = json.loads(get("https://api.github.com/repos/%s/commits/%s" % (UPSTREAM, BRANCH), headers).decode())
    sha, date = c["sha"], c["commit"]["committer"]["date"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise Rejected("bad commit id")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", date):
        raise Rejected("bad commit date")
    return sha, date


def parse(body, limits=True):
    """Upstream bytes -> sorted list of IPv4Network. Raises Rejected."""
    try:
        text = body.decode("ascii")
    except UnicodeDecodeError:
        raise Rejected("not ASCII")
    if not text.endswith("\n"):
        raise Rejected("no final newline (truncated?)")
    lines = text[:-1].split("\n")
    head = []
    while lines and lines[0].startswith("#"):
        head.append(lines.pop(0))
    if tuple(head[:2]) != UPSTREAM_HEADER:
        raise Rejected("unexpected header")
    nets = set()
    for i, line in enumerate(lines, len(head) + 1):
        try:
            net = ipaddress.IPv4Network(line, strict=True)
        except ValueError:
            raise Rejected("line %d is not an IPv4 network" % i)
        if str(net) != line or not PREFIX[0] <= net.prefixlen <= PREFIX[1]:
            raise Rejected("line %d: network not canonical or prefix out of range" % i)
        if net in nets:
            raise Rejected("line %d: duplicate" % i)
        nets.add(net)
    if limits:
        cov = sum(n.num_addresses for n in ipaddress.collapse_addresses(nets))
        if not COUNT[0] <= len(nets) <= COUNT[1]:
            raise Rejected("%d networks, expected %d..%d" % ((len(nets),) + COUNT))
        if not COVERAGE[0] <= cov <= COVERAGE[1]:
            raise Rejected("%d addresses, expected %d..%d" % ((cov,) + COVERAGE))
    return sorted(nets)


def render(nets, date):
    return "\n".join([HEADER, "# source-date: " + date] + [str(n) for n in nets]) + "\n"


def main():
    try:
        sha, date = latest_commit()
        nets = parse(get("https://raw.githubusercontent.com/%s/%s/%s" % (UPSTREAM, sha, PATH)))
    except (Rejected, OSError, ValueError, KeyError) as e:
        print("FAILED, the list is not changed: %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1
    tmp = OUTPUT + ".tmp"
    with open(tmp, "w", encoding="ascii", newline="\n") as f:
        f.write(render(nets, date))
    os.replace(tmp, OUTPUT)
    print("OK: %d networks, upstream commit %s of %s" % (len(nets), sha[:12], date))
    return 0


if __name__ == "__main__":
    sys.exit(main())
