import pytest

from bridge.preflight import review_plate


def sample(grams=100, remaining=250, color="#FFFFFF", material="PLA"):
    metadata = dict(model="Bambu Lab A1", plates=[
        dict(index=1, nozzle="0.4", outside=False,
             filaments=[dict(id=1, material=material, color=color, grams=grams)])
    ])
    context = dict(model="Bambu Lab A1", nozzle="0.4", state="IDLE", connected=True,
                   inventory_available=True,
                   slots=[dict(slot="0", available=True, spool_id=10, material="PLA",
                               color="#FFFFFF", spool_material="PLA", spool_color="#FFFFFF")],
                   spools=[dict(id=10, remaining_weight=remaining, material="PLA",
                                clean_color="#FFFFFF", archived=False)])
    return metadata, context


def test_preflight_good_snapshot_is_not_a_start_permission():
    m, c = sample()
    result = review_plate(m, 1, c, {"1": "0"})
    assert result["status"] == "plausible"
    assert result["start_authorized"] is False and result["simulation"] is True
    assert result["filaments"][0]["remaining_g"] == 250


def test_preflight_never_guesses_unknown_or_short_stock():
    m, c = sample(grams=300)
    assert review_plate(m, 1, c, {"1": "0"})["status"] == "blocked"
    c["spools"][0]["remaining_weight"] = None
    assert review_plate(m, 1, c, {"1": "0"})["status"] == "review"
    m["plates"][0]["filaments"][0]["grams"] = float("nan")
    assert review_plate(m, 1, c, {"1": "0"})["status"] == "review"


def test_preflight_requires_exact_material_and_color_even_same_family():
    m, c = sample(material="PLA+")
    assert review_plate(m, 1, c, {"1": "0"})["status"] == "blocked"
    m, c = sample(color="#000000")
    assert review_plate(m, 1, c, {"1": "0"})["status"] == "blocked"


def test_preflight_rejects_invalid_selection_and_model():
    m, c = sample()
    with pytest.raises(ValueError):
        review_plate(m, 0, c)
    with pytest.raises(ValueError):
        review_plate(m, 1, c, {"200": "0"})
    c["model"] = "A1 mini"
    assert review_plate(m, 1, c, {"1": "0"})["status"] == "blocked"


def test_preflight_unavailable_slot_or_offline_is_not_plausible():
    m, c = sample()
    c["slots"][0]["available"] = False
    assert review_plate(m, 1, c)["status"] == "review"
    c["slots"][0]["available"] = True
    c["connected"] = False
    assert review_plate(m, 1, c)["status"] == "review"


def test_preflight_aggregates_duplicate_spool_demand():
    m, c = sample(grams=90, remaining=150)
    m["plates"][0]["filaments"].append(dict(id=2, material="PLA", color="#FFFFFF", grams=90))
    assert review_plate(m, 1, c, {"1": "0", "2": "0"})["status"] == "blocked"


def test_preflight_reports_candidate_inventory_without_changing_mapping():
    m, c = sample(grams=90)
    c["slots"][0]["color"] = "#111111"
    c["spools"].append(dict(id=11, remaining_weight=120, material="PLA", clean_color="#FFFFFF", archived=False))
    result = review_plate(m, 1, c)
    assert result["status"] == "review"
    candidate = next(x for x in result["recommendations"] if x["action"] == "check_spool_swap")
    assert any(x["spool_id"] == 11 for x in candidate["candidates"])
    assert result["filaments"][0]["selected_slot"] is None
