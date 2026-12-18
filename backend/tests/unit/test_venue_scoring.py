from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.schemas.geospatial import NearbyVenue
from app.schemas.scoring import (
    AQIResult, AQIStatus, ConfidenceLevel, EligibilityStatus, EnvironmentalConfidence,
    EstimateMethod, EvidenceStatus, MeasurementWindow, SpatialPollutantEstimate, VenueEnvironment,
)
from app.services.scoring.suitability import score_venue, venue_eligibility


@pytest.mark.parametrize("access,verification,public,location,status,reason", [
    ("restricted", "verified", "yes", True, EligibilityStatus.EXCLUDED, "restricted_access"),
    ("explicitly_permitted", "rejected", "yes", True, EligibilityStatus.EXCLUDED, "rejected_verification"),
    ("explicitly_permitted", "verified", "no", True, EligibilityStatus.EXCLUDED, "public_access_denied"),
    ("explicitly_permitted", "verified", "yes", False, EligibilityStatus.EXCLUDED, "location_unavailable"),
    ("unknown", "verified", "unknown", True, EligibilityStatus.PROVISIONAL, "access_classification_unknown"),
    ("conditional", "verified", "yes", True, EligibilityStatus.PROVISIONAL, "conditional_access"),
    ("explicitly_permitted", "pending", "yes", True, EligibilityStatus.PROVISIONAL, "verification_pending"),
    ("unknown", "verified", "yes", True, EligibilityStatus.VERIFIED, None),
])
def test_eligibility_precedes_scoring(access, verification, public, location, status, reason):
    decision = venue_eligibility(access, verification, public, has_location=location)
    assert decision.status == status
    assert reason in decision.reasons if reason else not decision.reasons
