# bag2parquet

Convert Dutch BAG (Basisregistratie Adressen en Gebouwen) data to Parquet format.

## What it does

Downloads the official Dutch address registry and converts it to a fast, queryable Parquet file containing:

- **straatnaam** - Street name
- **huisnummer** - House number
- **huisletter** - House letter suffix
- **huisnummerToevoeging** - House number addition
- **postcode** - Postal code
- **woonplaats** - City/town name
- **gebruiksdoel** - Usage type (e.g., woonfunctie, winkelfunctie)
- **oppervlakte** - Surface area in m²

## Installation

```bash
pip install bag2parquet
```

## Usage

```bash
# Download BAG data from PDOK and convert to Parquet
bag2parquet

# Use an existing downloaded BAG file
bag2parquet --input lvbag-extract-nl.zip

# Specify output location
bag2parquet --output /data/dutch_addresses.parquet

# Keep the downloaded ZIP file
bag2parquet --keep-download

# Show help
bag2parquet --help
```

## Querying the output

The output Parquet file can be queried directly with DuckDB:

```bash
# Install DuckDB CLI
pip install duckdb-cli

# Query addresses
duckdb -c "SELECT * FROM 'bag_adressen.parquet' WHERE woonplaats = 'Amsterdam' LIMIT 10"

# Count by city
duckdb -c "SELECT woonplaats, COUNT(*) as count FROM 'bag_adressen.parquet' GROUP BY 1 ORDER BY 2 DESC LIMIT 10"

# Filter by usage type
duckdb -c "SELECT * FROM 'bag_adressen.parquet' WHERE list_contains(gebruiksdoel, 'winkelfunctie') LIMIT 10"
```

Or with Python:

```python
import duckdb

con = duckdb.connect()
df = con.execute("SELECT * FROM 'bag_adressen.parquet' WHERE postcode = '1012AB'").fetchdf()
```

## Data source

Data is downloaded from [PDOK](https://www.pdok.nl/), the official Dutch government open data platform.

## Requirements

- Python 3.9+
- ~4GB disk space for download
- ~8GB RAM for processing

## Free to use

This tool was created out of personal interest to make Dutch address data more accessible. You are free to use, modify, and distribute this code under the GPL-3.0 license.

If you need a bulletproof, up-to-date, and ready-to-use BAG extract without running the conversion yourself, check out [geotoko.nl/datasets](https://geotoko.nl/datasets).

## License

GPL-3.0 - See [LICENSE](LICENSE) for details.

---

Part of [Open Data Collection](https://www.opendatacollection.com)

🦆
