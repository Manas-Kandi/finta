import shutil
from pathlib import Path

from typer.testing import CliRunner

from fintel.cli.app import app

ROOT = Path(__file__).resolve().parents[2]


def test_cli_offline_milestone(tmp_path, monkeypatch):
    runner = CliRunner()
    fixture = ROOT / "tests/fixtures/sec/companyfacts_sample.json"
    project = tmp_path
    shutil.copytree(ROOT / "config", project / "config")
    shutil.copytree(ROOT / "warehouse/migrations", project / "warehouse/migrations")
    monkeypatch.chdir(project)

    initialized = runner.invoke(app, ["db", "init"])
    assert initialized.exit_code == 0, initialized.output

    company = runner.invoke(
        app,
        [
            "company",
            "init",
            "EXM",
            "--cik",
            "0001045810",
            "--name",
            "Example Semiconductor Corporation",
            "--exchange",
            "NASDAQ",
        ],
    )
    assert company.exit_code == 0, company.output

    normalized = runner.invoke(
        app,
        [
            "normalize",
            "companyfacts",
            "EXM",
            str(fixture),
            "--source-uri",
            "fixture://companyfacts",
        ],
    )
    assert normalized.exit_code == 0, normalized.output
    assert "Inserted 6 facts" in normalized.output

    audited = runner.invoke(app, ["audit", "run", "--ticker", "EXM"])
    assert audited.exit_code == 0, audited.output
    assert '"issues": []' in audited.output
