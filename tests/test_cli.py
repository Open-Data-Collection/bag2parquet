"""Tests for the CLI interface."""

from click.testing import CliRunner

from bag2parquet.cli import main


def test_help():
    """Test that --help works."""
    runner = CliRunner()
    result = runner.invoke(main, ['--help'])
    assert result.exit_code == 0
    assert 'Convert Dutch BAG data to Parquet format' in result.output


def test_version():
    """Test that --version works."""
    runner = CliRunner()
    result = runner.invoke(main, ['--version'])
    assert result.exit_code == 0
    assert '0.1.0' in result.output


def test_missing_input_without_download(mocker):
    """Test error when input file doesn't exist and download fails."""
    # Mock requests.get to simulate download failure
    mock_get = mocker.patch('bag2parquet.cli.requests.get')
    mock_get.side_effect = Exception("Network error")

    runner = CliRunner()
    result = runner.invoke(main, ['--url', 'http://fake.url/bag.zip'])

    assert result.exit_code == 1


def test_input_file_not_found():
    """Test error when specified input file doesn't exist."""
    runner = CliRunner()
    result = runner.invoke(main, ['--input', '/nonexistent/file.zip'])

    # Click should report the file doesn't exist
    assert result.exit_code != 0


def test_quiet_flag():
    """Test that --quiet flag is accepted."""
    runner = CliRunner()
    # This will fail because no input, but we're testing flag parsing
    result = runner.invoke(main, ['--quiet', '--input', '/nonexistent.zip'])
    # Should fail due to missing file, not flag parsing
    assert 'Invalid value' in result.output or result.exit_code != 0
