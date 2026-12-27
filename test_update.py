import io
import unittest
import urllib.error
from unittest import mock

import update

HEAD = b"# Country: Russia (RU)\n# Address family: IPv4\n# Export mode: Aggregated\n#\n"


class ParseTest(unittest.TestCase):
    def test_good(self):
        nets = update.parse(HEAD + b"5.8.0.0/16\n2.26.8.0/24\n", limits=False)
        self.assertEqual(update.render(nets, "2026-12-27T02:38:12Z"),
                         "# ru-geoip v1\n# source-date: 2026-12-27T02:38:12Z\n2.26.8.0/24\n5.8.0.0/16\n")

    def test_rejected(self):
        ok = b"2.26.8.0/24\n"
        for body in (b"", ok, HEAD + ok[:-1], HEAD + b"<html>\n", HEAD + ok + b"/system reboot\n",
                     HEAD + ok + ok, HEAD + b"2.26.8.1/24\n", HEAD + b"2.0.0.0/8\n", HEAD + b"\n",
                     HEAD + ok + b"# comment\n", HEAD + ok.replace(b"\n", b"\r\n"), HEAD + b"2.26.8.0\n",
                     HEAD.replace(b"Russia (RU)", b"Andorra (AD)") + ok, HEAD + "2.26.8.0/2４\n".encode()):
            with self.subTest(body=body), self.assertRaises(update.Rejected):
                update.parse(body, limits=False)

    def test_limits(self):
        with self.assertRaises(update.Rejected):
            update.parse(HEAD + b"2.26.8.0/24\n")


class GetTest(unittest.TestCase):
    def get(self, answers):
        with mock.patch("urllib.request.urlopen", side_effect=answers) as m, mock.patch("time.sleep"), \
                mock.patch("sys.stderr", io.StringIO()):
            try:
                return update.get("https://x.example/"), m.call_count
            except OSError as e:
                return e.code, m.call_count

    def test_retries(self):
        err = lambda code: urllib.error.HTTPError("u", code, "m", {}, None)
        self.assertEqual(self.get([err(503), err(503), io.BytesIO(b"ok")]), (b"ok", 3))
        self.assertEqual(self.get([err(503)] * 4), (503, 4))
        self.assertEqual(self.get([err(404)]), (404, 1))


if __name__ == "__main__":
    unittest.main()
