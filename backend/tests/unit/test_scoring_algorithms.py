import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("field,value,error", [
    ("scoring_idw_power", float("inf"), "scoring_idw_power"),
    ("scoring_station_radius_m", True, "scoring_station_radius_m"),
    ("scoring_station_radius_m", 10**6, "SCORING_STATION_RADIUS_M"),
    ("scoring_recommendation_limit", 10**6, "SCORING_RECOMMENDATION_LIMIT"),
    ("scoring_medium_confidence", 0.9, "confidence thresholds"),
    ("scoring_access_weight", 0.1, "weights must sum to one"),
    ("scoring_eight_hour_coverage", 0, "scoring_eight_hour_coverage"),
])
def test_scoring_settings(field, value, error):
    with pytest.raises(ValidationError, match=error):
        Settings(**{field: value})
