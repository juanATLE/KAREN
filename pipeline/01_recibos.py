# -*- coding: utf-8 -*-
"""Extrae datos reales de los 6 recibos Kallpa (PDF) a data/recibos.csv
segun specs/01-datos.md. Requiere pymupdf (pip install pymupdf).

El parser vive en backend/motor/plantillas/kallpa.py (lo comparte el motor
multitienda, specs/07-multitienda.md).
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from motor.plantillas.kallpa import extract_one  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"
TC = 3.50  # D8: parametro, no constante enterrada (ver config.yaml)

FILES = [
    "Abr 2026 - Kallpa (Salaverry) (2).pdf",
    "MAY 2026 - Kallpa (Salaverry) (5).pdf",
    "JUN 2026 - Kallpa (Salaverry) (1).pdf",
    "JUL 2026 - Kallpa (Salaverry).pdf",
    "AGO 2026 - Kallpa (Salaverry).pdf",
    "SET 2026 - Kallpa (Salaverry) (1).pdf",
]


def main():
    registros = [extract_one(DATA / fname, TC) for fname in FILES]
    for r in registros:
        print(r["mes"], "OK -> total S/", r["total_soles"])
    registros.sort(key=lambda r: r["mes"])

    out_csv = DATA / "recibos.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(registros[0].keys()))
        w.writeheader()
        w.writerows(registros)
    print("CSV ->", out_csv)

    out_json = DATA / "recibos_detalle.json"
    out_json.write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
    print("JSON ->", out_json)


if __name__ == "__main__":
    main()
