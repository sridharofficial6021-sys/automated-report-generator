import pandas as pd
import pytest

from reporter.clean import InputError, QualityLog, clean, filter_month, read_folder
from reporter.config import Config, load_config

CFG = Config()


def frame(**over):
    base = {"order_id": ["1"], "order_date": ["2026-12-05"], "region": ["Chennai"],
            "product": ["Mouse"], "quantity": ["1"], "amount": ["700"], "source_file": ["a.csv"]}
    base.update(over)
    return pd.DataFrame(base)


def test_mixed_date_formats_are_parsed():
    df = pd.concat([frame(order_id=["1"], order_date=["2026-12-05"]),
                    frame(order_id=["2"], order_date=["05/12/2026"]),
                    frame(order_id=["3"], order_date=["05-Dec-2026"])])
    out = clean(df, CFG, QualityLog())
    assert out["order_date"].dt.day.tolist() == [5, 5, 5]
    assert out["order_date"].dt.month.tolist() == [12, 12, 12]


def test_bad_rows_are_removed_and_counted():
    df = pd.concat([frame(order_id=["1"]), frame(order_id=["1"]),            # duplicate
                    frame(order_id=["2"], order_date=["31/02/2026"]),        # impossible date
                    frame(order_id=["3"], amount=[""]),                      # missing amount
                    frame(order_id=["4"], quantity=["-2"])])                 # negative
    q = QualityLog()
    out = clean(df, CFG, q)
    assert len(out) == 1
    counts = (q.duplicates_removed, q.bad_dates_removed, q.missing_amount_removed, q.negative_rows_removed)
    assert counts == (1, 1, 1, 1)


def test_text_and_amounts_are_normalised():
    out = clean(frame(region=["  cHENNAI "], amount=["₹1,500.50"]), CFG, QualityLog())
    assert out.loc[0, "region"] == "Chennai"
    assert out.loc[0, "amount"] == pytest.approx(1500.50)


def test_read_folder_skips_wrong_files(sample_dir):
    q = QualityLog()
    df = read_folder(sample_dir, CFG, q)
    assert len(q.files_read) == 4
    assert q.files_skipped == ["notes_wrong_columns.csv"]
    assert q.rows_in == len(df) == 4 * 64


def test_missing_folder_raises(tmp_path):
    with pytest.raises(InputError):
        read_folder(tmp_path / "nope", CFG, QualityLog())


def test_empty_folder_raises(tmp_path):
    with pytest.raises(InputError):
        read_folder(tmp_path, CFG, QualityLog())


def test_filter_month():
    df = clean(pd.concat([frame(order_id=["1"]), frame(order_id=["2"], order_date=["2027-01-03"])]),
               CFG, QualityLog())
    assert len(filter_month(df, CFG, "2026-12")) == 1
    assert len(filter_month(df, CFG, None)) == 2
    with pytest.raises(InputError):
        filter_month(df, CFG, "December")


def test_config_unknown_key(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("colour: blue\n")
    with pytest.raises(ValueError):
        load_config(p)


def test_config_defaults_when_missing(tmp_path):
    assert load_config(tmp_path / "missing.yaml").currency == "INR"
