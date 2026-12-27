# ru-geoip

IPv4 networks of Russia in one plain text file: [`ru-ipv4.txt`](ru-ipv4.txt). A daily copy of the list from
[ipverse/geo-ip-blocks](https://github.com/ipverse/geo-ip-blocks) (CC0 1.0).

```
https://raw.githubusercontent.com/mefodi/ru-geoip/main/ru-ipv4.txt
```

## Format

```
# ru-geoip v1
# source-date: 2026-12-27T02:38:12Z
2.26.8.0/24
2.26.10.0/24
```

The first two lines are always the format version and the date of the last ipverse update. Then one network per line, in
ascending order, without duplicates. A date more than a few days old means that ipverse or this mirror has stopped.

## Updates

GitHub Actions, workflow `update`: once a day `update.py` downloads the list, checks it (header, every line, number of
networks and addresses) and commits it. If a check fails, the file stays as it was and the run is marked as failed.

To run it by hand: Actions tab → `update` → Run workflow.

## License

CC0 1.0, same as the original data.
