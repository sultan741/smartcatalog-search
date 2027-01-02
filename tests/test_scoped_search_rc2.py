from dataclasses import replace
import json

import pytest
from fastapi.testclient import TestClient

from smartcatalog import SearchConfig, SearchEngine, UnsupportedQuery, load_catalog
from smartcatalog.api import create_app


def row(key, category="welder", **fields):
    return {"id": key, "name": f"Synthetic equipment {key}", "category": category, **fields}


def ids(result):
    return [hit["product"]["id"] for hit in result["hits"]]


@pytest.fixture
def welders():
    return SearchEngine([
        row("one", welding_current={"mma": [25, 205], "tig_dc": [10, 175]}),
        row("two", welding_current={"mig_mag": [60, 270], "tig_ac": [20, 200]}),
        row("split", welding_current={"mma": [15, 80], "tig_dc": [180, 240]}),
        row("legacy", features=["tig_dc"], attributes={"tig_dc_min": 8, "tig_dc_max": 220}),
        row("partial", features=["tig_dc"], attributes={"tig_dc_max": 300}),
        row("unknown", features=["tig_dc"]),
        row("wrong", "generator", attributes={"current": 280}),
    ])


@pytest.mark.parametrize(("threshold", "expected"), [
    (100, {"one", "two", "split", "legacy"}),
    (160, {"one", "two", "split", "legacy"}),
    (200, {"one", "two", "split", "legacy"}),
    (250, {"two"}),
])
def test_generic_welding_current_threshold_uses_supported_mode(welders, threshold, expected):
    result = welders.search(f"Сварочный аппарат не менее {threshold} А")
    assert set(ids(result)) == expected
    assert all(any("welding current (" in reason and " A " in reason for reason in hit["reasons"])
               for hit in result["hits"])


@pytest.mark.parametrize(("query", "expected"), [
    ("TIG DC на 200 ампер", {"split", "legacy"}),
    ("TIG AC 195 А", {"two"}),
    ("MIG/MAG не менее 250 А", {"two"}),
    ("MMA на 35 А", {"one", "split"}),
    ("сварочный аппарат 30–190 А", {"legacy", "one", "two"}),
    ("сварочный аппарат 35 А и не менее 230 А", set()),
    ("TIG DC от 185 до 210 А и не менее 230 А", {"split"}),
    ("TIG AC 195 А или TIG DC 200 А", {"two", "split", "legacy"}),
    ("MMA 35 А или MIG/MAG 265 А", {"one", "split", "two"}),
])
def test_witness_cannot_change_modes_within_one_clause(welders, query, expected):
    assert set(ids(welders.search(query))) == expected


def test_ambiguous_mode_cannot_choose_an_arbitrary_range(welders):
    for query in ("TIG AC/DC 160 А", "MMA и MIG/MAG 180 А"):
        with pytest.raises(UnsupportedQuery):
            welders.search(query)


def test_configured_workflow_can_add_a_confirmed_mode():
    config = SearchConfig.from_dict({"welding_modes": {"micro_arc": ["micro arc"]}})
    engine = SearchEngine([row("device", welding_current={"micro_arc": [10, 40]})], config=config)
    hit = engine.search("micro arc 25 amps")["hits"][0]
    assert "welding current (micro_arc): [10, 40] A covers [25.0, 25.0] A" in hit["reasons"]


@pytest.mark.parametrize("bounds", [[100, 50], [10], [True, 100], [None, 100], ["10", "20"], [-1, 200]])
def test_mode_values_are_bounded_data(bounds):
    with pytest.raises(ValueError, match="welding current bounds"):
        load_catalog(json.dumps([row("bad", welding_current={"mma": bounds})]).encode())


def test_duplicate_welding_mode_json_key_is_rejected():
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        load_catalog(b'[{"id":"a","name":"test","category":"welder","welding_current":{"mma":[1,2],"mma":[1,3]}}]')


@pytest.mark.parametrize("marker", ["около", "примерно", "приблизительно", "about", "approximately"])
def test_relative_tolerance_is_explicit_opt_in_and_inclusive(marker):
    config = SearchConfig.from_dict({"approximation": {"rated_power": ["relative", 0.1]}})
    products = [row(str(power), "generator", attributes={"rated_power": power}) for power in (4.49, 4.5, 5, 5.5, 5.51)]
    result = SearchEngine(products, config=config).search(f"generator {marker} 5000 W")
    assert set(ids(result)) == {"4.5", "5", "5.5"}
    assert result["query"]["approximations"] == [
        {"attribute": "rated_power", "unit": "kw", "target": 5, "lower": 4.5,
         "upper": 5.5, "method": "relative", "tolerance": 0.1}
    ]
    with pytest.raises(UnsupportedQuery, match="Approximation is disabled"):
        SearchEngine(products).search(f"generator {marker} 5 kW")


def test_absolute_tolerance_rejects_mixed_conditions_and_safety_scopes():
    config = SearchConfig.from_dict({"approximation": {"max_power": ["absolute", 0.5]}})
    engine = SearchEngine([row("g", "generator", attributes={"max_power": 6.4})], config=config)
    assert ids(engine.search("generator maximum power approximately 6 kW")) == ["g"]
    for query in ("generator maximum power approximately 6–7 kW", "generator maximum power >= about 6 kW",
                  "стабилизатор около 140 В", "TIG DC около 100 А"):
        with pytest.raises(UnsupportedQuery):
            engine.search(query)
    for attribute in ("input_min", "output_voltage", "tig_dc_min", "battery_count"):
        with pytest.raises(ValueError, match="Invalid approximation"):
            SearchConfig.from_dict({"approximation": {attribute: ["absolute", 0.5]}})


def test_trailing_approximation_preserves_both_fuel_branches_and_metadata():
    config = SearchConfig.from_dict({"approximation": {"rated_power": ["absolute", 0.2]}})
    engine = SearchEngine([
        row("g1", "generator", fuels=["petrol"], attributes={"rated_power": 4.85}),
        row("g2", "generator", fuels=["diesel"], attributes={"rated_power": 5.15}),
        row("g3", "generator", fuels=["diesel"], attributes={"rated_power": 6}),
    ], config=config)
    result = engine.search("генератор на бензине или дизеле около 5 кВт")
    assert set(ids(result)) == {"g1", "g2"}
    assert [item["approximations"][0]["upper"] for item in result["query"]["alternatives"]] == [5.2, 5.2]


def test_clarification_and_purpose_guidance_are_additive_api_data():
    config = SearchConfig.from_dict({
        "clarifications": {"current stabilizer": {"message": "Current or voltage?", "suggested_category": "stabilizer"}},
        "purposes": {"spray": ["для краскопульта"]},
        "purpose_requirements": {"spray": [["tank_volume", "ge", 55]]},
        "purpose_guidance": {"spray": ["air demand and pressure"]},
    })
    config = replace(config, default_currency="RUB")
    client = TestClient(create_app([
        row("voltage", "stabilizer", uid="A900", description="current stabilizer"),
        row("compressor", "compressor", purposes=["spray"]),
    ], config=config))
    ambiguous = client.get("/search", params={"q": "current stabilizer 200 A"}).json()
    assert ids(ambiguous) == [] and ambiguous["next_offset"] is None
    assert ambiguous["query"]["guidance"] == [
        {"status": "clarification_required", "message": "Current or voltage?", "suggested_category": "stabilizer"}
    ]
    purpose = client.get("/search", params={"q": "компрессор для краскопульта"}).json()
    assert ids(purpose) == []
    assert purpose["query"]["guidance"] == [
        {"status": "insufficient_evidence", "purpose": "spray", "required": ["air demand and pressure"],
         "suggested_categories": ["compressor"]}
    ]
    assert ids(client.get("/search", params={"q": "A900"}).json()) == ["voltage"]


def test_confirmed_purpose_guidance_is_stable_across_empty_page():
    config = SearchConfig.from_dict({
        "purposes": {"backup": ["for backup"]},
        "purpose_requirements": {"backup": [["rated_power", "ge", 8]]},
    })
    engine = SearchEngine([row("g", "generator", attributes={"rated_power": 8})], config=config)
    assert ids(engine.search("generator for backup")) == ["g"]
    page = engine.search("generator for backup", offset=1)
    assert ids(page) == []
    assert page["query"]["guidance"] == [{"purpose": "backup", "status": "confirmed"}]


def test_category_candidates_preserve_overlaps_and_disjunctions():
    engine = SearchEngine([
        row("a", "generator"),
        row("b", "stabilizer", categories=["generator"]),
        row("c", "stabilizer"),
        row("d", "compressor"),
    ])
    first = engine.search("генератор", limit=1)
    assert ids(first) == ["a"] and first["next_offset"] == 1
    assert ids(engine.search("генератор", limit=1, offset=first["next_offset"])) == ["b"]
    assert ids(engine.search("генератор или стабилизатор")) == ["a", "b", "c"]
