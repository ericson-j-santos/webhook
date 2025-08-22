#!/usr/bin/env python3
"""
Valida todos os JSONs em flows-src/ contra schemas/card.schema.json
Saída de erro detalha o arquivo e o ponto que quebrou o contrato.
"""
from pathlib import Path
import json
import sys

try:
    from jsonschema import Draft202012Validator, exceptions
except ImportError as e:
    print("jsonschema não instalado. Execute: pip install jsonschema", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "card.schema.json"
CARDS_DIR = ROOT / "flows-src"

def load_json(p: Path):
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)

def main() -> int:
    if not SCHEMA_PATH.exists():
        print(f"Schema não encontrado: {SCHEMA_PATH}", file=sys.stderr)
        return 2
    if not CARDS_DIR.exists():
        print(f"Diretório não encontrado: {CARDS_DIR}", file=sys.stderr)
        return 2

    schema = load_json(SCHEMA_PATH)
    validator = Draft202012Validator(schema)

    failures = 0
    for card_file in sorted(CARDS_DIR.glob("*.json")):
        try:
            data = load_json(card_file)
            errors = sorted(validator.iter_errors(data), key=lambda e: e.path)
            if errors:
                print(f"[FAIL] {card_file}")
                for e in errors:
                    path = ".".join([str(p) for p in e.path]) or "(root)"
                    print(f"  - {path}: {e.message}")
                failures += 1
            else:
                print(f"[OK]   {card_file}")
        except json.JSONDecodeError as ex:
            print(f"[FAIL] {card_file} — JSON inválido: {ex}", file=sys.stderr)
            failures += 1

    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
