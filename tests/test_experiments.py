"""Focused checks for the offline experiment report data."""

from travelplanner.experiments import run_e1, run_e2, run_e3


def test_e1_runs_all_city_and_age_pairs_and_a_multicity_route():
    rows = run_e1()
    assert len(rows) == 38
    city_rows = [row for row in rows if "city_id" in row]
    assert {(row["city_id"], row["age_group"]) for row in city_rows} == {
        (city, age)
        for city in (
            "tokyo", "kyoto", "osaka", "nara", "hiroshima", "sapporo",
            "fukuoka", "yokohama", "kanazawa", "nagoya", "nagasaki", "takayama",
        )
        for age in ("youth", "adult", "senior")
    }
    assert all(row["astar_value"] >= row["greedy_value"] for row in rows)
    assert sum("route" in row for row in rows) == 2
    assert all(row["astar_seconds"] >= 0 and row["greedy_seconds"] >= 0 for row in rows)


def test_e2_records_rule_comparison_and_violations():
    rows = run_e2()
    assert len(rows) == 18
    assert {row["age_group"] for row in rows} == {"youth", "adult", "senior"}
    assert all(row["rules_on_violations"] == 0 for row in rows)
    assert all(row["rules_on_nodes"] >= 0 and row["rules_off_nodes"] >= 0 for row in rows)


def test_e3_compares_interest_boost_for_six_cases():
    rows = run_e3()
    assert len(rows) == 6
    assert all(row["boost_0_stops"] >= 0 and row["boost_8_stops"] >= 0 for row in rows)
    assert all(row["boost_0_base_value"] >= 0 and row["boost_8_base_value"] >= 0 for row in rows)
    assert all(
        row["boost_8_matches"] / row["boost_8_stops"]
        >= row["boost_0_matches"] / row["boost_0_stops"]
        for row in rows
    )
