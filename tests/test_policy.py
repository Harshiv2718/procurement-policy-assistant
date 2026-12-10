import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

from policy import EXAMPLES, POLICY, review
from server import Handler


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.base = EXAMPLES["Equipment replacement"].copy()

    def test_quote_threshold(self):
        for amount, count in [("4999.99", 0), ("5000", 1)]:
            self.assertEqual(review(dict(self.base, amount=amount))["open_items"], count)

    def test_finance_threshold(self):
        for amount, count in [("24999.99", 0), ("25000", 1)]:
            self.assertEqual(review(dict(self.base, amount=amount, quotes=2))["open_items"], count)

    def test_unknown_amount_leaves_thresholds_unresolved(self):
        rows = review({})["findings"]
        self.assertEqual([row["status"] for row in rows], ["needs information", "unresolved", "unresolved", "unresolved"])

    def test_invalid_values(self):
        for fields in [dict(amount=True), dict(amount="NaN"), dict(amount=-1), dict(amount="0.001"), dict(quotes=True), dict(personal_data="sometimes")]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                review(fields)

    def test_citations(self):
        for req in EXAMPLES.values():
            for finding in review(req)["findings"]:
                self.assertEqual(finding["citation"], POLICY[finding["clause"]])

    def test_api_workflow(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = "http://127.0.0.1:%s" % server.server_port
            try:
                for path in ("/", "/app.js", "/style.css", "/vendor/react.min.js", "/vendor/react-dom.min.js"):
                    self.assertEqual(urlopen(base+path).status, 200)
                request = json.load(urlopen(base+"/api/policy"))["examples"]["New software subscription"]
                for count in (2, 0):
                    data = json.dumps(request).encode()
                    result = json.load(urlopen(Request(base+"/api/reviews", data=data, headers={"Content-Type":"application/json"})))
                    self.assertEqual(result["open_items"], count)
                    self.assertEqual(result["status"], "Information needed" if count else "Ready for human review")
                    request.update(quotes=2, privacy="PR-101")
            finally:
                server.shutdown()
                thread.join()
