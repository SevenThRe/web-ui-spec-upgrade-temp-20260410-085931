#!/usr/bin/env python3
"""Compile raw UI-spec config into a normalized doc contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from docgraph_contract import compile_doc_contract


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile raw UI-spec config into a doc contract")
    parser.add_argument("config", help="Raw config JSON path")
    parser.add_argument("-o", "--output", default="doc_contract.json", help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.config)
    if not input_path.exists():
        print(f"エラー: 設定ファイルが見つかりません: {input_path}", file=sys.stderr)
        return 1

    payload = json.loads(input_path.read_text(encoding="utf-8"))
    contract = compile_doc_contract(payload)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(contract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[ok] compiled doc contract: {output_path}")
    print(f"  screens: {len(contract.get('screens', []))}")
    print(f"  screen_layouts: {len(contract.get('screen_layouts', []))}")
    print(f"  graph nodes: {(contract.get('docgraph') or {}).get('summary', {}).get('node_count', 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
