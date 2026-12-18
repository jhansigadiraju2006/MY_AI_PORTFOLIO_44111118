import json
from unittest.mock import patch, MagicMock

import checker
import llm

CLAIM = {"claim_id": "X", "claim_type": "Motor"}
RULE = {"status": "Incomplete", "missing_fields": [], "missing_documents": ["rc_book"]}


def fake_response(content):
    m = MagicMock()
    m.raise_for_status.return_value = None
    m.json.return_value = {"choices": [{"message": {"content": content}}]}
    m.text = content
    return m


def test_parse_plain_and_fenced_json():
    assert llm.parse_ai_json('{"a": 1}') == {"a": 1}
    assert llm.parse_ai_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.parse_ai_json('Sure! {"a": {"b": 2}} done') == {"a": {"b": 2}}
    assert llm.parse_ai_json("no json here") is None


def test_normalise_alt_keys():
    out = llm.normalise({"result": "incomplete", "missing": "rc_book, photos"}, RULE)
    assert out["status"] == "Incomplete" and out["missing_items"] == ["rc_book", "photos"]


def test_analyze_ok():
    body = json.dumps({"status": "Incomplete", "missing_items": ["rc_book"],
                       "summary": "RC book missing.", "follow_up_message": "Please send RC."})
    with patch("llm.requests.post", return_value=fake_response(body)):
        out = llm.analyze_claim(CLAIM, RULE, api_key="k")
    assert out["ai_ok"] and out["missing_items"] == ["rc_book"]


def test_analyze_unexpected_format_falls_back():
    with patch("llm.requests.post", return_value=fake_response("totally free text")):
        out = llm.analyze_claim(CLAIM, RULE, api_key="k")
    assert not out["ai_ok"] and out["status"] == "Incomplete"


def test_analyze_no_key():
    out = llm.analyze_claim(CLAIM, RULE, api_key="")
    assert not out["ai_ok"] and "GROQ_API_KEY" in out["error"]
