from io import BytesIO
import json
import unittest
from urllib.error import URLError
from assistant import ModelUnavailable, lookup
from policy import POLICY


def model_reply(body):
    def transport(request, timeout):
        payload = json.loads(request.data)
        assert payload["format"]["properties"]["clause"]["enum"][-1] == "unsupported"
        assert len(payload["messages"]) == 2
        return BytesIO(json.dumps({"message":{"content":json.dumps(body)}}).encode())
    return transport


class AssistantTests(unittest.TestCase):
    def test_returns_server_owned_clause(self):
        result = lookup("How many quotes do we need?", model_reply({"clause":"P2"}))
        self.assertEqual(result["citation"], POLICY["P2"])

    def test_unsupported(self):
        self.assertIsNone(lookup("What is our tax number?", model_reply({"clause":"unsupported"}))["citation"])

    def test_rejects_invented_clause_and_extra_claim(self):
        for value in [{"clause":"P99"}, {"clause":"P4","approval":"granted"}]:
            with self.subTest(value=value), self.assertRaises(ModelUnavailable):
                lookup("Is this approved?", model_reply(value))

    def test_unavailable(self):
        def offline(*args, **kwargs):
            raise URLError("offline")
        with self.assertRaises(ModelUnavailable):
            lookup("What does the policy cover?", offline)

    def test_empty_question(self):
        with self.assertRaises(ValueError):
            lookup(" ")
