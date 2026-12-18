from datetime import datetime

from uhp_app.models import Event
from uhp_app.services import academic_year_bounds, haversine_m, within_geofence


def test_haversine_zero_and_known_distance():
    assert haversine_m(10, 10, 10, 10) == 0
    # ~111.2 km per degree of latitude
    assert abs(haversine_m(0, 0, 1, 0) - 111_195) < 200


def test_geofence():
    ev = Event(latitude=37.0, longitude=-122.0, radius_m=100)
    assert within_geofence(ev, 37.0, -122.0)
    assert not within_geofence(ev, 37.01, -122.0)
    assert within_geofence(Event(), 0, 0)  # no geofence configured


def test_academic_year_bounds():
    assert academic_year_bounds(datetime(2025, 9, 1)) == (
        datetime(2025, 8, 1),
        datetime(2026, 8, 1),
    )
    assert academic_year_bounds(datetime(2026, 3, 1)) == (
        datetime(2025, 8, 1),
        datetime(2026, 8, 1),
    )
