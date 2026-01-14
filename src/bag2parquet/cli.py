"""Command-line interface for bag2parquet."""

import os
import sys
from pathlib import Path

import click
import requests
from tqdm import tqdm

from . import __version__
from .extractor import extract_bag_to_parquet

DEFAULT_BAG_URL = "https://service.pdok.nl/lv/bag/atom/downloads/lvbag-extract-nl.zip"


def download_file(url: str, dest: str) -> None:
    """Download a file with progress bar."""
    response = requests.get(url, stream=True)
    response.raise_for_status()

    total_size = int(response.headers.get('content-length', 0))

    with open(dest, 'wb') as f:
        with tqdm(total=total_size, unit='B', unit_scale=True, desc="Downloading") as pbar:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                pbar.update(len(chunk))


@click.command()
@click.option(
    '--input', '-i', 'input_path',
    type=click.Path(exists=True),
    help='Path to existing lvbag-extract-nl.zip file. If not provided, downloads from PDOK.'
)
@click.option(
    '--output', '-o', 'output_path',
    type=click.Path(),
    default='bag_adressen.parquet',
    help='Output Parquet file path (default: bag_adressen.parquet)'
)
@click.option(
    '--url', '-u',
    default=DEFAULT_BAG_URL,
    help='URL to download BAG data from (default: PDOK)'
)
@click.option(
    '--keep-download', is_flag=True,
    help='Keep the downloaded ZIP file (only applies when downloading)'
)
@click.option(
    '--quiet', '-q', is_flag=True,
    help='Suppress progress output'
)
@click.version_option(version=__version__)
def main(input_path, output_path, url, keep_download, quiet):
    """
    Convert Dutch BAG data to Parquet format.

    Downloads the BAG extract from PDOK (or uses a local file) and converts
    it to a queryable Parquet file containing all Dutch addresses with
    their usage type (gebruiksdoel) and surface area (oppervlakte).

    Examples:

        # Download and convert (default)
        bag2parquet

        # Use existing downloaded file
        bag2parquet --input lvbag-extract-nl.zip

        # Custom output location
        bag2parquet --output /data/addresses.parquet
    """
    verbose = not quiet

    # Determine input file
    if input_path:
        bag_zip = input_path
        if verbose:
            print(f"Using existing file: {bag_zip}")
    else:
        bag_zip = "lvbag-extract-nl.zip"
        if verbose:
            print(f"Downloading BAG data from PDOK...")
            print(f"URL: {url}")
        try:
            download_file(url, bag_zip)
        except requests.RequestException as e:
            click.echo(f"Error downloading: {e}", err=True)
            sys.exit(1)

    # Extract and convert
    try:
        record_count = extract_bag_to_parquet(bag_zip, output_path, verbose=verbose)
        if verbose:
            print(f"\nExported {record_count:,} addresses to {output_path}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    finally:
        # Clean up downloaded file if requested
        if not input_path and not keep_download and os.path.exists(bag_zip):
            os.remove(bag_zip)
            if verbose:
                print(f"Cleaned up {bag_zip}")


if __name__ == "__main__":
    main()
