"""Tests for src/ml/eda.py on synthetic offers."""
import json

from src.ml.eda import run
from tests.fake_offers import write_csvs


def test_eda_writes_figures_and_summary(tmp_path):
    data = write_csvs(tmp_path / "data", n=300)
    s = run(str(data / "*.csv"), reports_dir=tmp_path / "reports", checked_path=tmp_path / "none.csv")
    assert s["offers"] > 300 and s["cross_site_duplicates"] > 0
    assert set(s["offers_per_site"]) == {"keejob", "farojob", "tanitjobs"}
    for name in ["eda_domains", "eda_over_time", "eda_text_length", "eda_governorates"]:
        assert (tmp_path / "reports" / "figures" / f"{name}.png").stat().st_size > 0
    assert json.loads((tmp_path / "reports" / "eda_summary.json").read_text())["offers"] == s["offers"]
    assert (tmp_path / "reports" / "eda_missing.csv").exists()
