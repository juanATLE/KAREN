# Pipeline de datos (offline)

Corre una vez para transformar lo que hay en `data/` (nunca se sube a git) en
los JSON que el backend sirve. Sigue el flujo descrito en `specs/01-datos.md`.

## Orden

```bash
pip install pymupdf duckdb matplotlib pyyaml jsonschema
cd pipeline

python 00_unifilar.py      # DWG (Layout3) + CSV -> data/unifilar.json, data/static/unifilar.png
python 01_recibos.py       # 6 PDF de Kallpa -> data/recibos.csv
python 02_base.py          # CSV de consumo (4.5M filas) -> data/base.parquet (~1-2 min)
python 03_aggregates.py    # base.parquet -> data/agg_mensual.parquet, data/agg_horario.parquet
python 04_hallazgos.py     # recibos.csv + agregados -> data/hallazgos.json (H1-H5)
python 05_recibos_api.py   # recibos.csv -> data/recibos_api.json
python 06_resumen.py       # recibos.csv + hallazgos.json -> data/resumen.json
```

`00_unifilar.py` y `01_recibos.py` no dependen de nada mas. `02_base.py` debe
correr antes que `03_aggregates.py` y `04_hallazgos.py`. `06_resumen.py` necesita
`04_hallazgos.py` ya corrido.

## Pendiente de revision manual (no automatizable)

- `00_unifilar.py`: confirmar los nombres reales de TF-BAHP/BAHS/TF-UMAS/TF-VM
  (se infirieron de la leyenda del plano); decidir si se agregan el grupo
  electrogeno / TG-E / los tableros de piso que no estan submedidos en el CSV.
- `04_hallazgos.py` (H3): el parametro `horario` en `config.yaml` esta sin
  confirmar con Zeia; hoy se infiere del propio perfil de consumo.
- Endpoint `/api/recibos/{mes}` (ReciboDetalle, con el desglose de `cargos` y
  su `asignacion` por tablero): todavia sirve el mock. Falta prorratear el IGV
  de cada cargo del recibo real para que la suma cuadre exacto con `total_soles`.
- `/api/tableros/{id}/perfil`: todavia sirve el mock generico; ya existe
  `data/agg_horario.parquet` con el perfil real por tablero para construirlo.

## Validar contra el contrato

```bash
cd ../backend
pytest -q
```
