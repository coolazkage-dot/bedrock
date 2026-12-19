from bedrock.estimate import estimate
from bedrock.schemas import EstimateIn


def test_estimate_math_and_validation(client):
    result = estimate(EstimateIn(floor_area_m2=100, quality="standard", town="Harare", pool=True))
    assert result["base"] == 62000
    assert result["extras"] == 13000
    assert result["total"] == round(75000 * 1.1)

    assert estimate(EstimateIn(floor_area_m2=100, town="Bulawayo"))["base"] == round(100 * 620 * .97)
    assert client.post("/estimate", json={"floor_area_m2": -5}).status_code == 422
    assert client.post("/estimate", json={"floor_area_m2": 50, "town": "Atlantis"}).status_code == 422
