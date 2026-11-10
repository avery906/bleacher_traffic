import math


def calculate_distance(station_lat, station_lon, stadium_lat, stadium_lon):
    earth_radius = 3958.8  #miles

    #Convert degrees to radians for the trig functions
    station_lat = math.radians(station_lat)
    station_lon = math.radians(station_lon)
    stadium_lat = math.radians(stadium_lat)
    stadium_lon = math.radians(stadium_lon)

    latitude_change = stadium_lat - station_lat
    longitude_change = stadium_lon - station_lon

    latitude_part = math.sin(latitude_change / 2) ** 2
    longitude_part = math.sin(longitude_change / 2) ** 2
    latitude_weight = math.cos(station_lat) * math.cos(stadium_lat)

    combined = latitude_part + latitude_weight * longitude_part
    combined = min(1, max(0, combined))
    angle = 2 * math.atan2(math.sqrt(combined), math.sqrt(1 - combined))
    distance = earth_radius * angle

    return distance


def add_station_distances(stations, stadium_lat, stadium_lon):
    stations = stations.copy()
    distances = []

    for station_index, station in stations.iterrows():
        distance = calculate_distance(
            station["lat"], station["lon"], stadium_lat, stadium_lon
        )
        distances.append(distance)

    stations["distance_miles"] = distances
    return stations


def filter_nearby_stations(stations, radius_miles):
    if radius_miles < 0:
        print("The radius must be zero or greater.")
        nearby_stations = stations.iloc[0:0].copy()

    else:
        within_radius = stations["distance_miles"] <= radius_miles
        nearby_stations = stations[within_radius].copy()
        nearby_stations = nearby_stations.sort_values("distance_miles")
        nearby_stations = nearby_stations.reset_index(drop=True)

    return nearby_stations
