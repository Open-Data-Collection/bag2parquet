"""Core extraction logic for BAG to Parquet conversion."""

import os
import tempfile
import zipfile
from pathlib import Path

import duckdb


def extract_bag_to_parquet(bag_zip_path: str, output_path: str, verbose: bool = True) -> int:
    """
    Extract BAG data from ZIP and convert to Parquet.

    Args:
        bag_zip_path: Path to the lvbag-extract-nl.zip file
        output_path: Path for output Parquet file
        verbose: Print progress messages

    Returns:
        Number of records exported
    """
    def log(msg: str) -> None:
        if verbose:
            print(msg)

    with tempfile.TemporaryDirectory() as tmpdir:
        log(f"Extracting BAG zip to temp directory...")

        # Extract the main zip to get the nested zips
        with zipfile.ZipFile(bag_zip_path, 'r') as zf:
            zf.extractall(tmpdir)

        # Find the nested ZIP files we need
        num_zip = None
        vbo_zip = None
        opr_zip = None
        wpl_zip = None

        for f in Path(tmpdir).rglob("*.zip"):
            name = f.name.upper()
            if "NUM" in name and "9999" in name:
                num_zip = str(f)
            elif "VBO" in name and "9999" in name:
                vbo_zip = str(f)
            elif "OPR" in name and "9999" in name:
                opr_zip = str(f)
            elif "WPL" in name and "9999" in name:
                wpl_zip = str(f)

        if not all([num_zip, vbo_zip, opr_zip, wpl_zip]):
            missing = []
            if not num_zip: missing.append("NUM")
            if not vbo_zip: missing.append("VBO")
            if not opr_zip: missing.append("OPR")
            if not wpl_zip: missing.append("WPL")
            raise RuntimeError(f"Missing required BAG files: {', '.join(missing)}")

        log(f"Found NUM: {os.path.basename(num_zip)}")
        log(f"Found VBO: {os.path.basename(vbo_zip)}")
        log(f"Found OPR: {os.path.basename(opr_zip)}")
        log(f"Found WPL: {os.path.basename(wpl_zip)}")

        # Process with DuckDB
        con = duckdb.connect()
        con.execute("INSTALL spatial")
        con.execute("LOAD spatial")

        log("Loading Nummeraanduiding (addresses)...")
        con.execute(f"""
            CREATE TABLE num AS
            SELECT * FROM st_read('/vsizip/{num_zip}', open_options=['AUTOCORRECT_INVALID_DATA=YES'])
        """)
        num_count = con.execute("SELECT COUNT(*) FROM num").fetchone()[0]
        log(f"  Loaded {num_count:,} records")

        log("Loading Verblijfsobjecten (units)...")
        con.execute(f"""
            CREATE TABLE vbo AS
            SELECT * FROM st_read('/vsizip/{vbo_zip}', open_options=['AUTOCORRECT_INVALID_DATA=YES'])
        """)
        vbo_count = con.execute("SELECT COUNT(*) FROM vbo").fetchone()[0]
        log(f"  Loaded {vbo_count:,} records")

        log("Loading Openbare Ruimte (streets)...")
        con.execute(f"""
            CREATE TABLE opr AS
            SELECT * FROM st_read('/vsizip/{opr_zip}', open_options=['AUTOCORRECT_INVALID_DATA=YES'])
        """)
        opr_count = con.execute("SELECT COUNT(*) FROM opr").fetchone()[0]
        log(f"  Loaded {opr_count:,} records")

        log("Loading Woonplaats (cities)...")
        con.execute(f"""
            CREATE TABLE wpl AS
            SELECT * FROM st_read('/vsizip/{wpl_zip}', open_options=['AUTOCORRECT_INVALID_DATA=YES'])
        """)
        wpl_count = con.execute("SELECT COUNT(*) FROM wpl").fetchone()[0]
        log(f"  Loaded {wpl_count:,} records")

        log("Joining tables...")
        con.execute(f"""
            CREATE TABLE result AS
            SELECT
                opr.naam AS straatnaam,
                num.huisnummer,
                num.huisletter,
                num.huisnummerToevoeging,
                num.postcode,
                wpl.naam AS woonplaats,
                vbo.gebruiksdoel,
                vbo.oppervlakte,
                vbo.identificatie AS vbo_identificatie,
                num.identificatie AS num_identificatie
            FROM vbo
            JOIN num ON vbo.hoofdadresNummeraanduidingRef = num.identificatie
            JOIN opr ON num.openbareruimteRef = opr.identificatie
            JOIN wpl ON opr.woonplaatsRef = wpl.identificatie
            WHERE vbo.status = 'Verblijfsobject in gebruik'
              AND num.status = 'Naamgeving uitgegeven'
              AND opr.status = 'Naamgeving uitgegeven'
              AND wpl.status = 'Woonplaats aangewezen'
              AND vbo.eindGeldigheid IS NULL
              AND num.eindGeldigheid IS NULL
              AND opr.eindGeldigheid IS NULL
              AND wpl.eindGeldigheid IS NULL
        """)

        result_count = con.execute("SELECT COUNT(*) FROM result").fetchone()[0]
        log(f"  Joined {result_count:,} records")

        log(f"Writing to {output_path}...")
        con.execute(f"""
            COPY result TO '{output_path}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        log("Done!")
        return result_count
