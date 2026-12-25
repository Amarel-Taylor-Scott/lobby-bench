import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_case_sets_load():
    for folder in ["lobbies", "hard", "mole", "statements"]:
        files = sorted((ROOT / folder).glob("*.json"))
        assert len(files) >= 10, f"expected JSON cases in {folder}"
        sample = json.loads(files[0].read_text(encoding="utf-8"))
        assert isinstance(sample, dict) and sample

def test_tables_and_results_exist():
    assert (ROOT / "TABLE_MOLE.md").is_file()
    assert (ROOT / "TABLE_STATEMENTS.md").is_file()
    for rdir in ["results", "results_hard", "results_mole", "results_statements"]:
        assert any((ROOT / rdir).iterdir()), f"expected result files in {rdir}"
