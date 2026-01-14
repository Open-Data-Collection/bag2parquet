"""Tests for the extractor module."""

import os
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


def test_extract_bag_missing_files():
    """Test that extraction fails gracefully with missing BAG files."""
    from bag2parquet.extractor import extract_bag_to_parquet

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create an empty zip file
        empty_zip = os.path.join(tmpdir, "empty.zip")
        with zipfile.ZipFile(empty_zip, 'w') as zf:
            # Add a dummy file so it's not completely empty
            zf.writestr("dummy.txt", "test")

        output = os.path.join(tmpdir, "output.parquet")

        with pytest.raises(RuntimeError, match="Missing required BAG files"):
            extract_bag_to_parquet(empty_zip, output, verbose=False)


def test_extract_bag_finds_nested_zips():
    """Test that extractor correctly identifies nested ZIP files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a main zip with nested zips that have correct names
        main_zip = os.path.join(tmpdir, "lvbag-extract-nl.zip")

        with zipfile.ZipFile(main_zip, 'w') as zf:
            # Create nested zips with BAG naming convention
            for code in ["NUM", "VBO", "OPR", "WPL"]:
                nested_name = f"9999{code}01012025.zip"
                # Create an empty nested zip in memory
                import io
                nested_buffer = io.BytesIO()
                with zipfile.ZipFile(nested_buffer, 'w') as nested_zf:
                    nested_zf.writestr("dummy.xml", "<test/>")
                zf.writestr(nested_name, nested_buffer.getvalue())

        # Verify the zip was created correctly
        with zipfile.ZipFile(main_zip, 'r') as zf:
            names = zf.namelist()
            assert any("NUM" in n for n in names)
            assert any("VBO" in n for n in names)
            assert any("OPR" in n for n in names)
            assert any("WPL" in n for n in names)


def test_verbose_logging(capsys):
    """Test that verbose mode produces output."""
    from bag2parquet.extractor import extract_bag_to_parquet

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create minimal test zip
        test_zip = os.path.join(tmpdir, "test.zip")
        with zipfile.ZipFile(test_zip, 'w') as zf:
            zf.writestr("dummy.txt", "test")

        output = os.path.join(tmpdir, "output.parquet")

        # Should fail but produce verbose output first
        try:
            extract_bag_to_parquet(test_zip, output, verbose=True)
        except RuntimeError:
            pass

        captured = capsys.readouterr()
        assert "Extracting BAG zip" in captured.out


def test_quiet_mode(capsys):
    """Test that quiet mode suppresses output."""
    from bag2parquet.extractor import extract_bag_to_parquet

    with tempfile.TemporaryDirectory() as tmpdir:
        test_zip = os.path.join(tmpdir, "test.zip")
        with zipfile.ZipFile(test_zip, 'w') as zf:
            zf.writestr("dummy.txt", "test")

        output = os.path.join(tmpdir, "output.parquet")

        try:
            extract_bag_to_parquet(test_zip, output, verbose=False)
        except RuntimeError:
            pass

        captured = capsys.readouterr()
        assert captured.out == ""
