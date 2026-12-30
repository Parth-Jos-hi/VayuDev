from math import asin, cos, degrees, radians, sin, sqrt


EARTH_RADIUS_M = 6371000.0


def haversine_m(latitude_a: float, longitude_a: float,
                latitude_b: float, longitude_b: float) -> float:
    lat_a, lat_b = radians(latitude_a), radians(latitude_b)
    delta_lat = lat_b - lat_a
    delta_lon = radians(longitude_b - longitude_a)
    value = sin(delta_lat / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin(delta_lon / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(min(1.0, value)))


def decode_polyline(encoded: str, precision: int = 6) -> list[list[float]]:
    coordinates = []
    index = 0
    latitude = 0
    longitude = 0
    divisor = 10 ** precision
    while index < len(encoded):
        shift = 0
        result = 0
        while True:
            byte = ord(encoded[index]) - 63
            index += 1
            result |= (byte & 0x1F) << shift
            shift += 5
            if byte < 0x20:
                break
        delta_lat = ~(result >> 1) if result & 1 else result >> 1
        latitude += delta_lat
        shift = 0
        result = 0
        while True:
            byte = ord(encoded[index]) - 63
            index += 1
            result |= (byte & 0x1F) << shift
            shift += 5
            if byte < 0x20:
                break
        delta_lon = ~(result >> 1) if result & 1 else result >> 1
        longitude += delta_lon
        coordinates.append([longitude / divisor, latitude / divisor])
    return coordinates


def line_distance_m(coordinates: list[list[float]]) -> float:
    return sum(
        haversine_m(coordinates[index - 1][1], coordinates[index - 1][0],
                    coordinates[index][1], coordinates[index][0])
        for index in range(1, len(coordinates))
    )


def expanded_route_bounds(
    coordinates: list[list[float]],
    radius_m: float,
) -> tuple[float, float, float, float]:
    if not coordinates or radius_m < 0:
        raise ValueError("Route coordinates and a nonnegative radius are required")

    angular_radius = degrees(radius_m / EARTH_RADIUS_M)
    south = max(-90.0, min(point[1] for point in coordinates) - angular_radius)
    north = min(90.0, max(point[1] for point in coordinates) + angular_radius)
    max_latitude = max(abs(south), abs(north))
    longitude_scale = cos(radians(max_latitude))
    if longitude_scale <= 1e-6:
        return south, north, -180.0, 180.0

    longitude_padding = min(
        180.0,
        degrees(radius_m / (EARTH_RADIUS_M * longitude_scale)),
    )
    west = min(point[0] for point in coordinates) - longitude_padding
    east = max(point[0] for point in coordinates) + longitude_padding
    if west < -180.0 or east > 180.0:
        west, east = -180.0, 180.0
    return south, north, west, east


def sample_line(
    coordinates: list[list[float]],
    interval_m: int,
    max_samples: int,
) -> list[list[float]]:
    if len(coordinates) < 2:
        return coordinates.copy()

    segments = [
        (coordinates[index - 1], coordinates[index],
         haversine_m(coordinates[index - 1][1], coordinates[index - 1][0],
                     coordinates[index][1], coordinates[index][0]))
        for index in range(1, len(coordinates))
    ]
    total = sum(segment[2] for segment in segments)
    if total == 0:
        return [coordinates[0]]

    effective_interval = max(interval_m, total / max(1, max_samples - 1))
    samples = [coordinates[0]]
    travelled = 0.0
    target = effective_interval
    for start, end, segment_distance in segments:
        while travelled + segment_distance + 1e-9 >= target:
            fraction = (target - travelled) / segment_distance
            fraction = min(1.0, max(0.0, fraction))
            longitude = start[0] + (end[0] - start[0]) * fraction
            latitude = start[1] + (end[1] - start[1]) * fraction
            point = [longitude, latitude]
            if point != samples[-1]:
                samples.append(point)
            target += effective_interval
            if len(samples) >= max_samples:
                break
        travelled += segment_distance
        if len(samples) >= max_samples:
            break

    if samples[-1] != coordinates[-1]:
        samples.append(coordinates[-1])
    if len(samples) > max_samples:
        samples = samples[:max_samples - 1] + [coordinates[-1]]
    return [list(point) for point in dict.fromkeys(tuple(point) for point in samples)]
