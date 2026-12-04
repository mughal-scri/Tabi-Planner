"""Seeded, offline evaluations of the planner on the owner-supplied dataset."""

from dataclasses import replace
from pathlib import Path
from time import perf_counter

from .astar import plan_day
from .config import Config
from .expert import apply_rules, matches_interest
from .greedy import plan_day_greedy
from .knowledge import load_dataset_bundle
from .models import Profile
from .planner import DEFAULT_DATA, plan_trip


AGES = ("youth", "adult", "senior")
E1_CITIES = (
    "tokyo", "kyoto", "osaka", "nara", "hiroshima", "sapporo",
    "fukuoka", "yokohama", "kanazawa", "nagoya", "nagasaki", "takayama",
)
E2_CITIES = ("tokyo", "kyoto")
E3_CASES = (
    ("kyoto", ("shrine", "temple")),
    ("tokyo", ("market", "shopping_district")),
    ("tokyo", ("museum", "park", "garden")),
    ("kyoto", ("garden", "temple_garden")),
    ("osaka", ("food", "market")),
    ("hiroshima", ("museum", "park")),
)
MULTICITY_ROUTES = (
    (("tokyo", 3), ("kyoto", 2), ("osaka", 2)),
    (("sapporo", 1), ("yokohama", 1), ("tokyo", 1)),
)


def _bundle(data_path: str | Path):
    return load_dataset_bundle(data_path)


def _day_metrics(candidates, city, result, cfg):
    args = (
        candidates, city.start, result["day_start_min"], result["day_end_min"],
        cfg.speed_kmh, result["travel_factor"],
    )
    started = perf_counter()
    astar_stops, astar_value, astar_nodes = plan_day(*args)
    astar_seconds = perf_counter() - started
    started = perf_counter()
    greedy_stops, greedy_value, greedy_nodes = plan_day_greedy(*args)
    greedy_seconds = perf_counter() - started
    return {
        "astar_value": astar_value,
        "greedy_value": greedy_value,
        "astar_seconds": astar_seconds,
        "greedy_seconds": greedy_seconds,
        "astar_nodes": astar_nodes,
        "greedy_nodes": greedy_nodes,
        "astar_stops": astar_stops,
        "greedy_stops": greedy_stops,
    }


def run_e1(data_path: str | Path = DEFAULT_DATA, cfg: Config | None = None,
           include_multicity: bool = True) -> list[dict]:
    """Compare A* and Greedy for day one of every city and age group."""
    cfg = cfg or Config()
    cities, labels = _bundle(data_path)
    rows = []
    for city_id in E1_CITIES:
        city = cities[city_id]
        for age in AGES:
            result = apply_rules(city.places, age, (), cfg)
            metrics = _day_metrics(result["candidates"], city, result, cfg)
            rows.append({"city_id": city_id, "age_group": age, **{
                key: value for key, value in metrics.items()
                if key not in {"astar_stops", "greedy_stops"}
            }})

    if include_multicity:
        for route in MULTICITY_ROUTES:
            profile = Profile("adult", route)
            for algorithm in ("astar", "greedy"):
                started = perf_counter()
                plan = plan_trip(data_path, profile, cfg, algorithm,
                                 dataset_bundle=(cities, labels))
                elapsed = perf_counter() - started
                row = next((item for item in rows if item.get("route") == route), None)
                if row is None:
                    row = {"route": route}
                    rows.append(row)
                row[f"{algorithm}_value"] = plan.total_value
                row[f"{algorithm}_seconds"] = elapsed
                row[f"{algorithm}_nodes"] = sum(day.expanded for day in plan.days)
    return rows


def _rules_off(candidates, cfg):
    """Keep R1's default window and R5 values, but skip filters and R3."""
    return [replace(place, value=place.attraction + place.souvenir + (
        cfg.souvenir_boost if place.souvenir >= cfg.souvenir_boost_threshold else 0.0
    )) for place in candidates]


def run_e2(data_path: str | Path = DEFAULT_DATA, cfg: Config | None = None) -> list[dict]:
    """Compare expert filtering with an unfiltered, default-window search."""
    cfg = cfg or Config()
    cities, _ = _bundle(data_path)
    rows = []
    for city_id in E2_CITIES:
        city = cities[city_id]
        for age in AGES:
            on = apply_rules(city.places, age, (), cfg)
            off_result = {
                "candidates": _rules_off(city.places, cfg),
                "day_start_min": cfg.day_start_min,
                "day_end_min": cfg.day_start_min + cfg.day_hours[age] * 60,
                "travel_factor": 1.0,
            }
            for days in (1, 2, 3):
                on_remaining, off_remaining = list(on["candidates"]), list(off_result["candidates"])
                on_nodes = off_nodes = 0
                on_seconds = off_seconds = 0.0
                violations = 0
                for _ in range(days):
                    for enabled, remaining, result in (
                        (True, on_remaining, on), (False, off_remaining, off_result)
                    ):
                        start = perf_counter()
                        stops, _, nodes = plan_day(
                            remaining, city.start, result["day_start_min"],
                            result["day_end_min"], cfg.speed_kmh, result["travel_factor"],
                        )
                        elapsed = perf_counter() - start
                        if enabled:
                            on_nodes += nodes
                            on_seconds += elapsed
                        else:
                            off_nodes += nodes
                            off_seconds += elapsed
                        used_ids = {stop.place.id for stop in stops}
                        if enabled:
                            violations += sum(
                                (age == "senior" and stop.place.effort in cfg.senior_excluded_effort)
                                or stop.start_min < stop.place.open_min
                                or stop.end_min > stop.place.close_min
                                for stop in stops
                            )
                        remaining[:] = [place for place in remaining if place.id not in used_ids]
                rows.append({
                    "city_id": city_id, "age_group": age, "days": days,
                    "rules_on_nodes": on_nodes, "rules_off_nodes": off_nodes,
                    "rules_on_seconds": on_seconds, "rules_off_seconds": off_seconds,
                    "rules_on_violations": violations,
                })
    return rows


def run_e3(data_path: str | Path = DEFAULT_DATA, cfg: Config | None = None) -> list[dict]:
    """Measure how the configured interest bonus changes matching stops."""
    cfg = cfg or Config()
    cities, _ = _bundle(data_path)
    rows = []
    for city_id, interests in E3_CASES:
        city = cities[city_id]
        base_results = {}
        for boost in (0.0, 8.0):
            case_cfg = replace(cfg, interest_boost=boost)
            result = apply_rules(city.places, "adult", interests, case_cfg)
            stops, _, _ = plan_day(
                result["candidates"], city.start, result["day_start_min"],
                result["day_end_min"], case_cfg.speed_kmh, result["travel_factor"],
            )
            matches = sum(matches_interest(stop.place, interests) for stop in stops)
            base_value = sum(
                stop.place.value - (boost if matches_interest(stop.place, interests) else 0.0)
                for stop in stops
            )
            base_results[int(boost)] = (matches, len(stops), base_value)
        rows.append({
            "city_id": city_id, "interests": interests,
            "boost_0_matches": base_results[0][0],
            "boost_0_stops": base_results[0][1],
            "boost_0_base_value": base_results[0][2],
            "boost_8_matches": base_results[8][0],
            "boost_8_stops": base_results[8][1],
            "boost_8_base_value": base_results[8][2],
        })
    return rows


def _print_table(title: str, rows: list[dict], columns: tuple[tuple[str, str], ...]) -> None:
    print(f"\n{title}")
    widths = [max(len(label), *(len(str(row.get(key, ""))) for row in rows))
              for key, label in columns]
    print(" | ".join(label.ljust(width) for (_, label), width in zip(columns, widths)))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(" | ".join(str(row.get(key, "")).ljust(width)
                         for (key, _), width in zip(columns, widths)))


def print_experiments(data_path: str | Path = DEFAULT_DATA, figures: bool = True) -> None:
    """Print E1, E2, and E3 summary tables and optionally write two figures."""
    e1, e2, e3 = run_e1(data_path), run_e2(data_path), run_e3(data_path)
    _print_table("E1: A* vs Greedy (day one for each city and age)", e1[:36], (
        ("city_id", "City"), ("age_group", "Age"), ("astar_value", "A* value"),
        ("greedy_value", "Greedy value"), ("astar_seconds", "A* sec"),
        ("greedy_seconds", "Greedy sec"), ("astar_nodes", "A* nodes"),
    ))
    _print_table("E1: sample multi-city routes", e1[36:], (
        ("route", "Route"), ("astar_value", "A* value"), ("greedy_value", "Greedy value"),
        ("astar_seconds", "A* sec"), ("greedy_seconds", "Greedy sec"),
        ("astar_nodes", "A* nodes"), ("greedy_nodes", "Greedy nodes"),
    ))
    _print_table("E2: expert rules on and off", e2, (
        ("city_id", "City"), ("age_group", "Age"), ("days", "Days"),
        ("rules_on_nodes", "On nodes"), ("rules_off_nodes", "Off nodes"),
        ("rules_on_seconds", "On sec"), ("rules_off_seconds", "Off sec"),
        ("rules_on_violations", "On violations"),
    ))
    _print_table("E3: selected interest categories, boost 0 vs 8", e3, (
        ("city_id", "City"), ("interests", "Categories"),
        ("boost_0_matches", "0 matches"), ("boost_0_stops", "0 stops"),
        ("boost_0_base_value", "0 base value"), ("boost_8_matches", "8 matches"),
        ("boost_8_stops", "8 stops"), ("boost_8_base_value", "8 base value"),
    ))
    if figures:
        try:
            _write_figures(e1[:36], e2)
        except RuntimeError as exc:
            print(f"\nFigures not written: {exc}")


def _write_figures(e1: list[dict], e2: list[dict]) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("Optional figures require Matplotlib; install requirements-notebook.txt") from exc

    output_dir = Path("results")
    output_dir.mkdir(exist_ok=True)
    city_values = []
    for city_id in E1_CITIES:
        matching = [row for row in e1 if row["city_id"] == city_id]
        city_values.append((city_id, sum(row["astar_value"] for row in matching) / len(matching),
                            sum(row["greedy_value"] for row in matching) / len(matching)))
    names = [row[0].replace("_", " ").title() for row in city_values]
    x = list(range(len(names)))
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar([item - 0.2 for item in x], [row[1] for row in city_values], 0.4,
           label="A*", color="#3569a8")
    ax.bar([item + 0.2 for item in x], [row[2] for row in city_values], 0.4,
           label="Greedy", color="#e18a35")
    ax.set_xticks(x, names, rotation=35, ha="right")
    ax.set_ylabel("Mean day-one value across age groups")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "fig_e1.png", dpi=140)
    plt.close(fig)

    labels = [f"{row['city_id'].title()} {row['age_group']} {row['days']}d" for row in e2]
    x = list(range(len(labels)))
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar([item - 0.2 for item in x], [row["rules_on_nodes"] for row in e2], 0.4,
           label="Rules on", color="#3569a8")
    ax.bar([item + 0.2 for item in x], [row["rules_off_nodes"] for row in e2], 0.4,
           label="Rules off", color="#e18a35")
    ax.set_xticks(x, labels, rotation=55, ha="right")
    ax.set_ylabel("A* expanded nodes")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "fig_e2.png", dpi=140)
    plt.close(fig)


def main() -> None:
    print_experiments()


if __name__ == "__main__":
    main()
