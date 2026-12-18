# Air quality

Requests use the existing Supabase bearer token. The endpoints read stored observations from PostgreSQL.

| GET path under `/api/v1/air-quality` | Query parameters | Response |
| --- | --- | --- |
| `/stations` | `limit`, `offset` | Stored stations |
| `/stations/{id}` | | One station by UUID |
| `/stations/{id}/sensors` | `pollutant`, `limit`, `offset` | Sensors at the station |
| `/stations/{id}/latest` | `pollutant` | One latest valid observation per pollutant |
| `/stations/{id}/measurements` | `from_at`, `to_at`, `pollutant`, `aggregation_type`, `limit`, `offset` | Historical observations and their quality flags |
| `/status` | `limit`, `offset` | Observation counts, earliest stored period, age of the latest valid observation and freshness by station |

Supply historical bounds as ISO 8601 timestamps with offsets. The filter uses the observation's period start, includes `from_at`, and excludes `to_at`. Each range can cover up to 31 days. History defaults to 1,000 rows per page and accepts at most 10,000. Other paginated endpoints default to 100 rows and accept at most 1,000.

## Geospatial discovery

Use the same bearer token for all three routes. Nearby searches accept WGS84 `latitude` and `longitude` in decimal degrees. Radius and distance fields use metres. Results sort by distance, then by UUID for ties. Nearby routes return arrays and use `limit` and `offset`. An empty page returns `200` with `[]`.

| GET path under `/api/v1` | Query parameters | Response |
| --- | --- | --- |
| `/venues/nearby` | `latitude`, `longitude`, `radius_m`, `limit`, `offset`, `category`, `access_type`, `verification_status`, `include_air_quality`, `station_radius_m`, `station_limit`, `pollutant` | Nearby venues with coordinates, distance, access classification and verification status. Set `include_air_quality=true` to attach venue context. |
| `/air-quality/stations/nearby` | `latitude`, `longitude`, `radius_m`, `limit`, `offset`, `pollutant`, `include_observations` | Fixed monitoring stations with distance, activity flag and sensor metadata. A pollutant filter requires a matching sensor. Set `include_observations=true` for observation and availability fields. |
| `/venues/{venue_id}/air-quality` | `station_radius_m`, `station_limit`, `pollutant` | Outdoor air-quality context for one venue UUID. |

Venue searches default to 5,000 m and accept up to 25,000 m. Station searches and venue associations default to 10,000 m and accept up to 30,000 m. Each radius must be at least one metre. Pages default to 20 rows, with a maximum of 100 and an offset cap of 10,000. Venue context includes up to three associated stations by default, with a maximum of ten. These bounds are configurable through the `GEOSPATIAL_*` settings documented in [the example environment file](../backend/.env.example).

The venue response preserves `access_type=unknown` and the independent `public_access_verified` value. The venue context options apply when `include_air_quality=true`. Otherwise, the response carries `air_quality=null`.

Venue context uses the configured `SUPPORTED_POLLUTANTS` list by default. Set `pollutant` to request one of `pm25`, `pm10`, `no2`, `so2`, `co`, `o3`, `nh3` or `pb`. A nearby station search without a pollutant filter returns all recorded sensors at each station. Its observation-enabled coverage is evaluated against those sensor pollutants.

The context includes the closest fixed station's ID and distance, followed by a distance-ordered selection of stations within the radius. The selection can include a farther station that provides complementary or fresher pollutant data. The closest station can be outside the returned selection when the station cap is small. Each observation supplies its concentration, unit, sensor, interval, quality, aggregation, age and freshness. Reads use the latest valid completed observation per station and pollutant, and calculate freshness at response time using `AIR_QUALITY_FRESHNESS_SECONDS`. Available observations describe outdoor conditions at the station.

| Availability | Meaning |
| --- | --- |
| `recent` | Every requested pollutant has at least one fresh observation in the selected stations. |
| `stale` | Every requested pollutant has a valid observation, and at least one has only stale observations. |
| `insufficient_coverage` | The selected stations provide observations for only some requested pollutants. |
| `missing_pollutant_data` | At least one eligible station exists and none provides a valid observation for a requested pollutant. |
| `no_eligible_station` | The venue's station radius contains no eligible fixed station. |
| `location_unavailable` | The venue exists and has no usable location. |

Station discovery returns `null` for observations, availability and missing pollutants when observations were skipped. Venue context reports the requested and missing pollutants explicitly. Invalid query parameters and malformed UUIDs return `422`. An unknown venue UUID returns `404`. Requests without valid bearer credentials return `401`.

### PowerShell examples

With the app running locally and an authenticated user's Supabase access token in `$env:VAYUDEV_ACCESS_TOKEN`, run these examples.

```powershell
$base = 'http://localhost:8000/api/v1'
$headers = @{ Authorization = "Bearer $env:VAYUDEV_ACCESS_TOKEN" }
$venues = Invoke-RestMethod -Headers $headers -Uri "$base/venues/nearby?latitude=28.6139&longitude=77.2090&radius_m=5000&include_air_quality=true"
Invoke-RestMethod -Headers $headers -Uri "$base/air-quality/stations/nearby?latitude=28.6139&longitude=77.2090&pollutant=pm25&include_observations=true"
if ($venues.Count -gt 0) {
    Invoke-RestMethod -Headers $headers -Uri "$base/venues/$($venues[0].id)/air-quality"
}
```

## Air quality scoring and venue recommendations

Use the existing Supabase bearer token. Venue requests take the user's origin as WGS84 decimal degrees. Distances and radii use metres. Each request evaluates one UTC reference time. Omit `as_of` to use request time or supply an ISO 8601 timestamp with a timezone offset to reconstruct outdoor conditions from stored measurement periods. The venue metadata reflects the current records.

| GET path under `/api/v1` | Query parameters | Response |
| --- | --- | --- |
| `/air-quality/stations/{station_id}/aqi` | `as_of` | Station source, analytical horizon, pollutant averages and coverage, and the AQI result. |
| `/venues/{venue_id}/score` | `latitude`, `longitude`, `station_radius_m`, `as_of` | Access eligibility, outdoor estimates with station evidence, confidence, individual score components and explanations. |
| `/recommendations` | `latitude`, `longitude`, `radius_m`, `station_radius_m`, `category`, `limit`, `as_of` | Ranked verified venues, ranked provisional candidates and eligible unscored candidates, with counts before limiting. |

The default venue search radius, station radius and distance scale are each 5,000 m. The recommendation limit defaults to ten per returned group. Configure these defaults in [the example environment file](../backend/.env.example). Ranking evaluates every eligible venue inside the radius before applying any output limit. Within either ranked group, results sort by suitability descending, straight-line distance ascending, and UUID ascending.

The station AQI status is `numeric`, `category_only`, `unresolved` or `insufficient_data`. The latter three carry a null numeric index. Pollutant estimates distinguish `available`, `stale`, `insufficient_coverage` and `missing`. A score requires fresh 24-hour PM₂.₅ evidence with sufficient coverage. The venue AQI object represents an estimate based on nearby outdoor monitors. See the [methodology and confidence factors](stage-06-scoring.md#implementation-decisions).

| Recommendation status | Meaning |
| --- | --- |
| `available` | At least one verified venue qualifies for a score. |
| `provisional_only` | Scored venues have unconfirmed public access, pending verification or access conditions. |
| `insufficient_evidence` | Eligible venues exist and lack enough fresh PM₂.₅ evidence for ranking. |
| `no_eligible_venues` | No venues inside the search match the eligibility rules. |

Evidence and eligibility outcomes return `200`. Unknown station or venue UUIDs return `404`. Malformed query values or UUIDs return `422`. Missing or invalid bearer credentials return `401`. Swagger UI is served at `/docs` and the schema is at `/openapi.json`. See the [live API checklist](stage-06-scoring.md#stage-612-live-api-checklist) for sample requests and verified responses.

```powershell
$base = 'http://localhost:8000/api/v1'
$headers = @{ Authorization = "Bearer $env:VAYUDEV_ACCESS_TOKEN" }
$origin = 'latitude=28.6139&longitude=77.2090'
$stations = Invoke-RestMethod -Headers $headers -Uri "$base/air-quality/stations/nearby?${origin}&limit=1"
$venues = Invoke-RestMethod -Headers $headers -Uri "$base/venues/nearby?${origin}&limit=1"
if ($stations.Count -gt 0) {
    Invoke-RestMethod -Headers $headers -Uri "$base/air-quality/stations/$($stations[0].id)/aqi"
}
if ($venues.Count -gt 0) {
    Invoke-RestMethod -Headers $headers -Uri "$base/venues/$($venues[0].id)/score?$origin"
}
Invoke-RestMethod -Headers $headers -Uri "$base/recommendations?${origin}&limit=5"
```
