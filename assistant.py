"""Optional local policy lookup. The LLM selects a clause. The server supplies every quotation."""
import json
import os
from urllib.error import URLError
from urllib.request import Request, urlopen

from policy import POLICY


class ModelUnavailable(Exception):
    pass


CHOICES = [*POLICY, "unsupported"]


def lookup(question, transport=None):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 600:
        raise ValueError("Ask a policy question between 1 and 600 characters.")
    schema = {"type":"object", "properties":{"clause":{"type":"string","enum":CHOICES}},
              "required":["clause"], "additionalProperties":False}
    payload = {"model":os.getenv("OLLAMA_MODEL", "qwen2.5:3b"), "stream":False,
               "options":{"temperature":0}, "format":schema, "messages":[
                 {"role":"system", "content": "Identify the single policy clause that directly answers the question. "
                  "If evidence is missing, several clauses are needed, or the user asks for approval, choose unsupported. "
                  "Return only a JSON object with the clause ID. The fictional policy is: "+json.dumps(POLICY)},
                 {"role":"user", "content":question.strip()}]}
    req = Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                  headers={"Content-Type":"application/json"})
    try:
        with (transport or urlopen)(req, timeout=30) as response:
            outer = json.loads(response.read(65536))
        item = json.loads(outer["message"]["content"])
        if not isinstance(item, dict) or set(item) != {"clause"} or item["clause"] not in CHOICES:
            raise ValueError()
    except (URLError, OSError, KeyError, ValueError, TypeError, RecursionError) as exc:
        raise ModelUnavailable("Policy Q&A is unavailable. Check the local Ollama model or use the reviewer checklist.") from exc
    clause = item["clause"]
    if clause == "unsupported":
        return {"clause":None, "citation":None, "message":"The assistant could not identify a single supporting clause. Ask a human reviewer."}
    return {"clause":clause, "citation":POLICY[clause], "message":"Suggested clause. Check that it answers your question."}
