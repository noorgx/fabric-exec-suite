import importlib.util
import pathlib

spec = importlib.util.spec_from_file_location("parity", pathlib.Path("scripts/parity_check.py"))
parity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parity)

REF = {"year": 2024, "total": {"sales_amount": 31639684.45, "margin_pct": 0.5832, "orders": 30000, "avg_order_value": 1054.66,
                               "on_time_pct": 0.91}, "sales_py": 30000000.0, "budget": 32400000.0}


def test_identical_numbers_pass_and_a_wrong_measure_is_named():
    exact = parity.expected(REF)
    assert parity.compare(REF, exact) == []
    off = {**exact, "margin_pct": 0.5900}
    assert parity.compare(REF, off) == ["margin_pct: DAX 0.59 vs SQL 0.5832"]


def test_every_compared_measure_has_a_dax_query_filtered_to_the_reference_year():
    q = parity.dax_queries(REF)
    assert set(q) == set(parity.expected(REF))
    assert all("Calendar[Year] = 2024" in v for v in q.values())
