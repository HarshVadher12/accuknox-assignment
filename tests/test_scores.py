import pytest

import scores_chart as s


def test_parse_rejects_bad_records():
    scores, rejected = s.parse_scores([
        {"name": "A", "score": 50}, {"name": "B", "score": "x"}, {"name": "C", "score": 120}, {"score": 40},
    ])
    assert [x.name for x in scores] == ["A"]
    assert len(rejected) == 3


def test_summary_average():
    stats = s.summarize([s.Score("A", 60), s.Score("B", 80), s.Score("C", 100)])
    assert stats["average"] == 80 and stats["min"] == 60 and stats["max"] == 100


def test_summary_empty_raises():
    with pytest.raises(ValueError):
        s.summarize([])


def test_end_to_end_writes_chart(api_base, tmp_path, capsys):
    out = tmp_path / "chart.png"
    s.main(["--url", f"{api_base}/scores", "--out", str(out)])
    assert out.stat().st_size > 10_000
    assert "Average score: 78.0" in capsys.readouterr().out
