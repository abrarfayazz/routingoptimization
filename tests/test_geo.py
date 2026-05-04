from school_routing.geo import haversine_distance, haversine_vectorized


def test_haversine_distance_is_zero_for_same_point() -> None:
    assert haversine_distance(79.0, 15.0, 79.0, 15.0) == 0.0


def test_haversine_vectorized_returns_same_length() -> None:
    result = haversine_vectorized(79.0, 15.0, [79.1, 79.2], [15.1, 15.2])
    assert len(result) == 2
    assert result[0] > 0
    assert result[1] > result[0]

