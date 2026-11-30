"""The TypeScript types of the portal (frontend/src/api/types.ts) must match the API models (src/app/api.py).

openapi-typescript (generator) does not support TypeScript 7 yet, so the types are written by hand; this test
keeps both sides in sync: a field added, removed or renamed on one side only makes it fail.
"""
import re
from pathlib import Path

from src.app import api

TYPES_TS = Path(__file__).resolve().parents[1] / "frontend" / "src" / "api" / "types.ts"
MODELS = [api.AlsoOn, api.OfferCard, api.OfferDetail, api.OfferPage, api.Option, api.FilterOptions,
          api.Meta, api.DayCount, api.Stats]


def ts_interfaces(text: str) -> dict[str, set[str]]:
    """{interface name: field names}, fields of `extends` parents included."""
    found, parents = {}, {}
    for m in re.finditer(r"export interface (\w+)(?: extends (\w+))? \{(.*?)\n\}", text, re.S):
        name, parent, body = m.groups()
        found[name] = set(re.findall(r"^\s+(\w+)\??:", body, re.M))
        parents[name] = parent
    for name, parent in parents.items():
        if parent:
            found[name] |= found[parent]
    return found


def test_typescript_types_match_api_models():
    interfaces = ts_interfaces(TYPES_TS.read_text(encoding="utf-8"))
    for model in MODELS:
        assert model.__name__ in interfaces, f"{model.__name__} missing in types.ts"
        assert interfaces[model.__name__] == set(model.model_fields), f"{model.__name__}: fields differ"
