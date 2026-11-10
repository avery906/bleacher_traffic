import os
import re
import xml.etree.ElementTree as ET
import zipfile
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from proximity import add_station_distances, filter_nearby_stations

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="CTA Game-Day Ridership Explorer", page_icon="🚇", layout="wide"
)

st.title("Chicago Transit Authority (CTA) Game-Day Ridership Analyzer")
st.markdown(
    "Explore how Chicago sports games drive passenger volume across rail stations using interactive filters and spatial mapping."
)


@st.cache_data
def load_station_coordinates(kmz_path):
    """Extracts station IDs, names, and coordinates from a KMZ/KML file robustly."""
    stations = []
    if not os.path.exists(kmz_path):
        return pd.DataFrame(columns=['station_id', 'stationname', 'lat', 'lon'])

    try:
        with zipfile.ZipFile(kmz_path, 'r') as kmz:
            kml_filename = [f for f in kmz.namelist() if f.endswith('.kml')][0]
            with kmz.open(kml_filename, 'r') as kml_file:
                tree = ET.parse(kml_file)
                root = tree.getroot()
                ns = {'kml': 'http://www.opengis.net/kml/2.2'}

                for placemark in root.findall('.//kml:Placemark', ns):
                    name_elem = placemark.find('kml:name', ns)
                    desc_elem = placemark.find('kml:description', ns)
                    coord_elem = placemark.find('.//kml:coordinates', ns)

                    station_id = None

                    # 1. Check SimpleData tags
                    for simple_data in placemark.findall('.//kml:SimpleData', ns):
                        attr_name = simple_data.get('name', '').lower()
                        if 'station' in attr_name and 'id' in attr_name:
                            station_id = (
                                simple_data.text.strip() if simple_data.text else None
                            )
                            break

                    # 2. Check Data tags
                    if not station_id:
                        for data_tag in placemark.findall('.//kml:Data', ns):
                            attr_name = data_tag.get('name', '').lower()
                            if 'station' in attr_name and 'id' in attr_name:
                                val_elem = data_tag.find('kml:value', ns)
                                if val_elem is not None and val_elem.text:
                                    station_id = val_elem.text.strip()
                                    break

                    # 3. Fallback: Regex search in name/description fields
                    combined_text = ''
                    if name_elem is not None and name_elem.text:
                        combined_text += name_elem.text + ' '
                    if desc_elem is not None and desc_elem.text:
                        combined_text += desc_elem.text + ' '

                    if not station_id:
                        match = re.search(
                            r'Station\s*ID\s*[:<>/a-zA-Z\s]*?(\d{1,6})',
                            combined_text,
                            re.IGNORECASE,
                        )
                        if match:
                            station_id = match.group(1)

                    name = (
                        name_elem.text.strip()
                        if name_elem is not None and name_elem.text
                        else 'Unknown'
                    )

                    if coord_elem is not None and coord_elem.text:
                        coords = coord_elem.text.strip().split(',')
                        if len(coords) >= 2:
                            lon = float(coords[0])
                            lat = float(coords[1])
                            if station_id:
                                stations.append({
                                    'station_id_raw': str(station_id).strip(),
                                    'stationname': name,
                                    'lat': lat,
                                    'lon': lon,
                                })
    except Exception as e:
        st.warning(f'Could not parse KMZ file: {e}')

    return pd.DataFrame(stations)


@st.cache_data
def load_rail_lines(kmz_path):
    """Extracts rail line geometries and names from the KMZ/KML file."""
    lines_data = []
    if not os.path.exists(kmz_path):
        return lines_data

    try:
        with zipfile.ZipFile(kmz_path, 'r') as kmz:
            kml_filename = [f for f in kmz.namelist() if f.endswith('.kml')][0]
            with kmz.open(kml_filename, 'r') as kml_file:
                tree = ET.parse(kml_file)
                root = tree.getroot()
                ns = {'kml': 'http://www.opengis.net/kml/2.2'}

                def parse_coords(coord_text):
                    lons, lats = [], []
                    for pair in coord_text.strip().split():
                        parts = pair.split(',')
                        if len(parts) >= 2:
                            try:
                                lons.append(float(parts[0]))
                                lats.append(float(parts[1]))
                            except ValueError:
                                continue
                    return lons, lats

                for placemark in root.findall('.//kml:Placemark', ns):
                    name_elem = placemark.find('kml:name', ns)
                    line_name = (
                        name_elem.text.strip()
                        if name_elem is not None and name_elem.text
                        else 'Rail Line'
                    )

                    for linestring in placemark.findall('.//kml:LineString', ns):
                        coord_elem = linestring.find('kml:coordinates', ns)
                        if coord_elem is not None and coord_elem.text:
                            lons, lats = parse_coords(coord_elem.text)
                            if lons and lats:
                                lines_data.append({
                                    'name': line_name,
                                    'lons': lons,
                                    'lats': lats,
                                })
    except Exception as e:
        st.warning(f'Could not parse rail lines KMZ file: {e}')

    return lines_data


def get_cta_line_color(name):
    """Returns official/standard CTA line colors based on line name."""
    name_lower = str(name).lower()
    if 'red' in name_lower:
        return '#C60C30'
    elif 'blue' in name_lower:
        return '#00A1DE'
    elif 'brown' in name_lower:
        return '#62361B'
    elif 'green' in name_lower:
        return '#009B3A'
    elif 'orange' in name_lower:
        return '#F9461C'
    elif 'purple' in name_lower:
        return '#522398'
    elif 'pink' in name_lower:
        return '#E27EA6'
    elif 'yellow' in name_lower:
        return '#F9E300'
    else:
        return '#888888'  # Neutral gray fallback


def make_join_id(value):
    """Normalize a station id to the code used in the KMZ file."""
    digits = re.sub(r'\D', '', str(value))
    if digits == '':
        return None
    if digits.startswith('4') and len(digits) >= 5:
        digits = digits[1:]
    return str(int(digits))


def best_name_match(target_name, candidates):
    """Fuzzy name match helper."""
    from difflib import SequenceMatcher

    def sim(a, b):
        return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()

    scores = candidates['stationname'].apply(lambda n: sim(target_name, n))
    return scores.idxmax()


# --- 2. CORE ANALYSIS FUNCTION (WITH YEAR RANGE & STRICT BASELINE) ---
def analyze_cta_game_ridership(
    df_or_path,
    teams,
    exclusive=False,
    day_of_week=None,
    month=None,
    start_year=2010,
    end_year=2026,
    strict_baseline=False,
):
    if isinstance(df_or_path, str):
        df = pd.read_csv(df_or_path)
    else:
        df = df_or_path.copy()

    df['rides'] = pd.to_numeric(
        df['rides'].astype(str).str.replace(',', '', regex=False).str.strip(),
        errors='coerce',
    )

    df['date'] = pd.to_datetime(df['date'])
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month

    # Apply filters
    df = df[(df['year'] >= start_year) & (df['year'] <= end_year)]

    if day_of_week and day_of_week != 'All':
        df = df[df['day_of_week'].str.lower() == day_of_week.lower()]
    if month and month != 'All':
        df = df[df['month'] == int(month)]

    team_cols = [f'{t.lower()}_game' for t in teams]
    all_game_cols = [c for c in df.columns if c.endswith('_game')]

    target_playing = df[team_cols].any(axis=1)

    if exclusive and len(team_cols) > 0:
        other_cols = [c for c in all_game_cols if c not in team_cols]
        others_playing = (
            df[other_cols].any(axis=1) if other_cols else pd.Series(False, index=df.index)
        )
        game_mask = target_playing & (~others_playing)
    else:
        game_mask = target_playing

    # Determine baseline non-game days based on toggle
    if strict_baseline and all_game_cols:
        non_game_mask = ~df[all_game_cols].any(axis=1)
    else:
        non_game_mask = ~target_playing

    df_game = df[game_mask]
    df_nongame = df[non_game_mask]

    game_avg = (
        df_game.groupby(['station_id', 'stationname'])['rides']
        .mean()
        .reset_index(name='avg_rides_game')
    )
    nongame_avg = (
        df_nongame.groupby(['station_id', 'stationname'])['rides']
        .mean()
        .reset_index(name='avg_rides_nongame')
    )

    merged = pd.merge(
        game_avg, nongame_avg, on=['station_id', 'stationname'], how='inner'
    )
    merged['abs_difference'] = merged['avg_rides_game'] - merged['avg_rides_nongame']
    merged['pct_difference'] = (
        merged['abs_difference'] / merged['avg_rides_nongame']
    ) * 100

    return merged.sort_values(by='abs_difference', ascending=False).reset_index(
        drop=True
    )


# --- 3. SIDEBAR CONTROLS ---
st.sidebar.header('Analysis Parameters')
repo_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

csv_path = st.sidebar.text_input(
    'Rail Dataset Path',
    value=os.path.join(repo_folder, 'CTA_Ridership_All_Teams_2010_Onward.csv'),
)
kmz_path = st.sidebar.text_input(
    'Stations KMZ Path', value=os.path.join(repo_folder, 'CTA_RailStations.kmz')
)
rail_lines_path = st.sidebar.text_input(
    'Rail Lines KMZ Path', value=os.path.join(repo_folder, 'CTA_RailLines.kmz')
)

teams_available = ['cubs', 'whitesox', 'bears', 'blackhawks', 'bulls']
selected_teams = st.sidebar.multiselect(
    'Select Team(s)', teams_available, default=['cubs']
)

exclusive_mode = st.sidebar.checkbox(
    'Exclusive Game Days Only',
    value=True,
    help=(
        'Filters for days where ONLY the selected team(s) played without other'
        ' overlapping games.'
    ),
)

strict_baseline_mode = st.sidebar.checkbox(
    'Strict Baseline (No Games At All)',
    value=True,  # Enabled by default
    help=(
        'When checked, baseline comparison days are restricted exclusively to '
        'days where NO Chicago sports teams played.'
    ),
)

year_range = st.sidebar.slider(
    'Select Year Range',
    min_value=2010,
    max_value=2026,
    value=(2010, 2026),
)

days_list = [
    'All', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday',
]
selected_day = st.sidebar.selectbox('Day of Week', days_list)

months_dict = {
    'All': 'All', 'January': 1, 'February': 2, 'March': 3, 'April': 4, 'May': 5,
    'June': 6, 'July': 7, 'August': 8, 'September': 9, 'October': 10,
    'November': 11, 'December': 12,
}
selected_month_name = st.sidebar.selectbox('Month', list(months_dict.keys()), index=0)
selected_month = months_dict[selected_month_name]

metric_mode = st.sidebar.selectbox(
    'Map Color Metric',
    ['Absolute Rider Increase (Count)', 'Relative Increase (%)'],
)


st.sidebar.header("Nearby Stations")
stadiums_data = [
    {"name": "Wrigley Field", "team": "Cubs", "lat": 41.9484, "lon": -87.6553},
    {"name": "Guaranteed Rate Field", "team": "White Sox", "lat": 41.8303, "lon": -87.6338},
    {"name": "Soldier Field", "team": "Bears", "lat": 41.8623, "lon": -87.6167},
    {"name": "United Center", "team": "Blackhawks & Bulls", "lat": 41.8807, "lon": -87.6742},
]

stadium_names = []
for stadium in stadiums_data:
    stadium_names.append(stadium["name"])

selected_stadium = st.sidebar.selectbox("Distance from stadium", stadium_names)
for stadium in stadiums_data:
    if stadium["name"] == selected_stadium:
        selected_venue = stadium

nearby_only = st.sidebar.checkbox("Show nearby stations only", value=False)
radius_miles = st.sidebar.slider(
    "Radius (miles)", min_value=0.0, max_value=5.0, value=1.0, step=0.25
)
st.sidebar.caption(
    "Straight-line distance, not walking distance. "
    "Choose game teams separately above."
)

# --- 4. EXECUTION & MAPPING ---
try:
    result_df = analyze_cta_game_ridership(
        df_or_path=csv_path,
        teams=selected_teams,
        exclusive=exclusive_mode,
        day_of_week=None if selected_day == 'All' else selected_day,
        month=selected_month,
        start_year=year_range[0],
        end_year=year_range[1],
        strict_baseline=strict_baseline_mode,
    )

    coords_df = load_station_coordinates(kmz_path)
    map_df = pd.DataFrame()

    if coords_df.empty:
        st.error(
            'The KMZ file produced **zero** parsed stations. Check your path.'
        )
    elif result_df.empty:
        st.warning('No rows matched your current filters (team/day/month/year).')
    else:
        result_df['join_id'] = result_df['station_id'].apply(make_join_id)
        coords_df = coords_df.dropna(subset=['station_id_raw'])
        coords_df['join_id'] = coords_df['station_id_raw'].apply(make_join_id)

        dup_ids = set(
            coords_df['join_id'][coords_df['join_id'].duplicated(keep=False)]
        )

        if dup_ids:
            lat_vals, lon_vals, kmz_names = [], [], []
            for _, row in result_df.iterrows():
                jid = row['join_id']
                candidates = coords_df[coords_df['join_id'] == jid]
                if candidates.empty:
                    lat_vals.append(None)
                    lon_vals.append(None)
                    kmz_names.append(None)
                elif len(candidates) == 1 or jid not in dup_ids:
                    c = candidates.iloc[0]
                    lat_vals.append(c['lat'])
                    lon_vals.append(c['lon'])
                    kmz_names.append(c['stationname'])
                else:
                    best_idx = best_name_match(row['stationname'], candidates)
                    c = candidates.loc[best_idx]
                    lat_vals.append(c['lat'])
                    lon_vals.append(c['lon'])
                    kmz_names.append(c['stationname'])

            map_df = result_df.copy()
            map_df['lat'] = lat_vals
            map_df['lon'] = lon_vals
            map_df['stationname_kmz'] = kmz_names
        else:
            map_df = pd.merge(
                result_df,
                coords_df[['join_id', 'lat', 'lon', 'stationname']],
                on='join_id',
                how='left',
                suffixes=('', '_kmz'),
            )

        map_df = map_df.dropna(subset=['lat', 'lon'])

    #Calculate distance only for stations with matched coordinates
    if not map_df.empty:
        map_df = add_station_distances(
            map_df, selected_venue["lat"], selected_venue["lon"]
        )

    nearby_stations = pd.DataFrame()
    if not map_df.empty:
        nearby_stations = filter_nearby_stations(map_df, radius_miles)

    if nearby_only:
        map_df = nearby_stations.copy()
        if map_df.empty:
            st.info("No mapped stations match this radius and the analysis filters.")

    #makes sure the original summary is independent of the distance filter
    st.subheader("Network-wide Summary")
    st.caption("Uses the selected teams and dates, without the distance filter.")
    col1, col2, col3 = st.columns(3)
    col1.metric('Station Records Analyzed', len(result_df))
    if not result_df.empty:
        top_station = result_df.iloc[0]
        col2.metric('Top Impact Station', top_station['stationname'])
        col3.metric(
            'Max Rider Surge', f'+{int(top_station["abs_difference"])} riders'
        )

    st.divider()

    # --- 5. RENDER MAP ---
    if not map_df.empty and 'lat' in map_df.columns:
        st.subheader('Interactive Chicago Transit & Stadiums Map')

        # Improved marker sizing: Apply a square-root transformation and minimum floor
        # so small rider increases are clearly visible instead of vanishing into tiny dots.
        map_df['marker_size'] = map_df['abs_difference'].abs().apply(lambda x: max(x, 1)) ** 0.5

        color_col = (
            'abs_difference'
            if metric_mode == 'Absolute Rider Increase (Count)'
            else 'pct_difference'
        )
        color_label = (
            'Raw Rider Increase'
            if metric_mode == 'Absolute Rider Increase (Count)'
            else 'Percentage Increase (%)'
        )

        map_center = {'lat': 41.8781, 'lon': -87.6298}
        map_zoom = 10.5
        if nearby_only:
            map_center = {'lat': selected_venue['lat'], 'lon': selected_venue['lon']}
            map_zoom = 12

        # Base scatter plot for stations (with size_max for proper sizing bounds)
        fig = px.scatter_map(
            map_df,
            lat='lat',
            lon='lon',
            color=color_col,
            size='marker_size',
            size_max=22,
            hover_name='stationname',
            hover_data={
                'avg_rides_game': ':.1f',
                'avg_rides_nongame': ':.1f',
                'abs_difference': ':.1f',
                'pct_difference': ':.1f%',
                'distance_miles': ':.3f',
                'lat': False,
                'lon': False,
                'marker_size': False,
                'join_id': False,
            },
            color_continuous_scale='Viridis',
            zoom=map_zoom,
            center=map_center,
            height=650,
            labels={
                color_col: color_label,
                'distance_miles': 'Miles from ' + selected_stadium,
            },
        )

        # Load rail lines and add them underneath the station markers
        rail_lines = load_rail_lines(rail_lines_path)
        for rline in rail_lines:
            line_color = get_cta_line_color(rline['name'])
            fig.add_trace(
                go.Scattermap(
                    lat=rline['lats'],
                    lon=rline['lons'],
                    mode='lines',
                    line=dict(color=line_color, width=3.5),
                    hoverinfo='none',  # Non-clickable, no popup
                    showlegend=False,
                )
            )

        # Add Stadium Markers Trace (Covering all 5 teams / 4 major venues)
        fig.add_trace(
            go.Scattermap(
                lat=[s["lat"] for s in stadiums_data],
                lon=[s["lon"] for s in stadiums_data],
                mode='markers+text',
                marker=dict(size=14, color='crimson', symbol='circle'),
                text=[s["name"] for s in stadiums_data],
                textposition='top right',
                hoverinfo='text',
                hovertext=[f"<b>{s['name']}</b><br>Home of: {s['team']}" for s in stadiums_data],
                name='Stadiums',
                showlegend=True,
            )
        )

        # Reorder traces so lines render *underneath* the station scatter points and stadium markers
        if rail_lines:
            line_traces = [t for t in fig.data if t.mode == 'lines']
            other_traces = [t for t in fig.data if t.mode != 'lines']
            fig.data = tuple(line_traces + other_traces)

        fig.update_layout(
            map_style='carto-positron', margin={'r': 0, 't': 0, 'l': 0, 'b': 0}
        )
        st.plotly_chart(fig, use_container_width=True)
    elif not nearby_only:
        st.info(
            'Coordinates could not be matched via ID. Showing table view below.'
        )

    #Keeps the full results available regardless of the map filter
    with st.expander('View Network-wide Station Data Table'):
        st.dataframe(result_df, use_container_width=True)

    st.subheader("Nearby Stations")
    st.caption(
        f"Stations within {radius_miles:g} miles of {selected_stadium}, "
        "using the selected teams and dates. Distances are straight-line, not walking distances."
    )
    nearby_count = 0
    if not nearby_stations.empty:
        nearby_count = nearby_stations['station_id'].nunique()
    st.metric("Nearby Stations", nearby_count)

    if nearby_stations.empty:
        st.info("No mapped stations match this radius and filters.")
    else:
        nearby_columns = [
            'station_id', 'stationname', 'distance_miles',
            'avg_rides_game', 'avg_rides_nongame',
            'abs_difference', 'pct_difference'
        ]
        st.dataframe(nearby_stations[nearby_columns], use_container_width=True)

except FileNotFoundError as e:
    st.error(
        f'File not found error: {e}. Please check your CSV and KMZ file paths'
        ' in the sidebar.'
    )
except Exception as e:
    st.error(f'An error occurred during analysis: {e}')