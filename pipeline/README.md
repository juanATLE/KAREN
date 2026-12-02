# Pipeline de datos (offline)

Corre una vez para transformar lo que hay en `data/` (nunca se sube a git) en
los JSON que el backend sirve. Sigue el flujo descrito en `specs/01-datos.md`
y `specs/06-unifilar-grafo.md`.

## Orden

```bash
pip install pymupdf duckdb matplotlib pyyaml jsonschema
cd pipeline

python 01_recibos.py       # 6 PDF de Kallpa -> data/recibos.csv
python 02_base.py          # CSV de consumo (4.5M filas) -> data/base.parquet (~1-2 min)
python 03_aggregates.py    # base.parquet -> data/agg_mensual.parquet, data/agg_horario.parquet
python 04_hallazgos.py     # recibos.csv + agregados -> data/hallazgos.json (H1-H5)
python 05_recibos_api.py   # recibos.csv -> data/recibos_api.json
python 06_resumen.py       # recibos.csv + hallazgos.json -> data/resumen.json
python 07_unifilar.py      # recibos + agregados + hallazgos -> data/unifilar.json (specs/06)
python 08_perfiles.py      # agregados + recibos -> data/perfiles.json (perfil 24h real por nodo)
```

El orden importa: `02_base.py` antes que `03_aggregates.py`; `04_hallazgos.py`
necesita `01_recibos.py` y `03_aggregates.py`; `06_resumen.py` y `07_unifilar.py`
necesitan `04_hallazgos.py` ya corrido (usan sus severidades para el estado de
cada nodo del grafo).

## Pendiente de revision manual (no automatizable)

- `07_unifilar.py`: confirmar los nombres reales de TF-BAHP/BAHS/TF-UMAS/TF-VM
  (se infirieron de la leyenda del plano); decidir si se agregan el grupo
  electrogeno / TG-E / los tableros de piso que no estan submedidos en el CSV.
  TTA-TR1 y los bancos de condensadores se simplificaron fuera del grafo (ver
  la nota al inicio del script y specs/06-unifilar-grafo.md).
- `04_hallazgos.py` (H3): el parametro `horario` en `config.yaml` esta sin
  confirmar con Zeia; hoy se infiere del propio perfil de consumo.
- Endpoint `/api/recibos/{mes}` (ReciboDetalle, con el desglose de `cargos` y
  su `asignacion` por tablero): todavia sirve el mock. Falta prorratear el IGV
  de cada cargo del recibo real para que la suma cuadre exacto con `total_soles`.
- `/api/tableros/{id}/perfil`: ya sirve el perfil real (`08_perfiles.py`) para
  los 19 nodos con medidor; `NO-MEDIDO` devuelve el ejemplo con `mock=true`.
  El parametro `mes` todavia se ignora (el perfil es el promedio abr-set).

## Validar contra el contrato

```bash
cd ../backend
pytest -q
```
