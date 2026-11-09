import os
import re
import xml.etree.ElementTree as ET
import zipfile
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import plotly.colors as pc

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="CTA Bus Game-Day Ridership Explorer", page_icon="🚌", layout="wide"
)

st.title("Chicago Transit Authority (CTA) Bus Game-Day Ridership Analyzer")
st.markdown(
    "Explore how Chicago sports games drive passenger volume across bus routes using interactive filters and spatial line mapping."
)


# --- CACHED DATA & KMZ LOADERS ---
@st.cache_data
def load_bus_routes(kmz_path):
    """Extracts bus route geometries, route numbers/IDs, and names from a KMZ/KML file robustly."""
    routes_data = []
    if not os.path.exists(kmz_path):
        return pd.DataFrame(columns=['route', 'routename', 'lats', 'lons'])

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
                    route_id = None
                    route_name = 'Unknown Route'

                    for simple_data in placemark.findall('.//kml:SimpleData', ns):
                        attr_name = simple_data.get('name', '').lower()
                        if 'route' in attr_name and not route_id:
                            route_id = (
                                simple_data.text.strip() if simple_data.text else None
                            )
                        elif 'name' in attr_name:
                            route_name = (
                                simple_data.text.strip()
                                if simple_data.text
                                else route_name
                            )

                    if not route_id:
                        for data_tag in placemark.findall('.//kml:Data', ns):
                            attr_name = data_tag.get('name', '').lower()
                            if 'route' in attr_name:
                                val_elem = data_tag.find('kml:value', ns)
                                if val_elem is not None and val_elem.text:
                                    route_id = val_elem.text.strip()
                                    break

                    name_elem = placemark.find('kml:name', ns)
                    if name_elem is not None and name_elem.text:
                        text_val = name_elem.text.strip()
                        if not route_id:
                            match = re.search(r'\b(\d{1,3}[A-Za-z]?)\b', text_val)
                            if match:
                                route_id = match.group(1)
                        if route_name == 'Unknown Route':
                            route_name = text_val

                    if not route_id:
                        route_id = str(route_name).strip()

                    for linestring in placemark.findall('.//kml:LineString', ns):
                        coord_elem = linestring.find('kml:coordinates', ns)
                        if coord_elem is not None and coord_elem.text:
                            lons, lats = parse_coords(coord_elem.text)
                            if lons and lats:
                                routes_data.append({
                                    'route': str(route_id).strip().upper(),
                                    'routename': route_name,
                                    'lats': lats,
                                    'lons': lons,
                                })
    except Exception as e:
        st.warning(f'Could not parse Bus KMZ file: {e}')

    return pd.DataFrame(routes_data)


@st.cache_data
def load_csv_dataset(csv_path):
    """Loads and caches the raw CSV dataset to avoid reading from disk on every widget tweak."""
    if not os.path.exists(csv_path):
        return pd.DataFrame()
    df = pd.read_csv(csv_path)
    df['rides'] = pd.to_numeric(
        df['rides'].astype(str).str.replace(',', '', regex=False).str.strip(),
        errors='coerce',
    )
    df['date'] = pd.to_datetime(df['date'])
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month
    return df


# --- CORE ANALYSIS FUNCTION ---
def analyze_cta_bus_game_ridership(
    df, teams, exclusive=False, day_of_week=None, month=None, start_year=2010, end_year=2026, strict_baseline=True
):
    if df.empty:
        return pd.DataFrame()

    # Apply filters
    filtered_df = df[(df['year'] >= start_year) & (df['year'] <= end_year)]

    if day_of_week and day_of_week != 'All':
        filtered_df = filtered_df[filtered_df['day_of_week'].str.lower() == day_of_week.lower()]
    if month and month != 'All':
        filtered_df = filtered_df[filtered_df['month'] == int(month)]

    team_cols = [f'{t.lower()}_game' for t in teams]
    all_game_cols = [c for c in filtered_df.columns if c.endswith('_game')]

    if team_cols:
        target_playing = filtered_df[team_cols].any(axis=1)
    else:
        target_playing = pd.Series(False, index=filtered_df.index)

    if exclusive and len(team_cols) > 0:
        other_cols = [c for c in all_game_cols if c not in team_cols]
        others_playing = (
            filtered_df[other_cols].any(axis=1) if other_cols else pd.Series(False, index=filtered_df.index)
        )
        game_mask = target_playing & (~others_playing)
    else:
        game_mask = target_playing

    # Determine baseline non-game days based on strict baseline toggle
    if strict_baseline and all_game_cols:
        non_game_mask = ~filtered_df[all_game_cols].any(axis=1)
    else:
        non_game_mask = ~target_playing

    df_game = filtered_df[game_mask]
    df_nongame = filtered_df[non_game_mask]

    df_game = df_game.copy()
    df_nongame = df_nongame.copy()

    df_game['route_key'] = df_game['route'].astype(str).str.strip().str.upper()
    df_nongame['route_key'] = df_nongame['route'].astype(str).str.strip().str.upper()

    game_avg = (
        df_game.groupby(['route_key', 'routename'] if 'routename' in df_game.columns else ['route_key'])['rides']
        .mean()
        .reset_index(name='avg_rides_game')
    )
    nongame_avg = (
        df_nongame.groupby(['route_key'])['rides']
        .mean()
        .reset_index(name='avg_rides_nongame')
    )

    merged = pd.merge(game_avg, nongame_avg, on=['route_key'], how='inner')
    merged['abs_difference'] = merged['avg_rides_game'] - merged['avg_rides_nongame']
    merged['pct_difference'] = (
        merged['abs_difference'] / merged['avg_rides_nongame']
    ) * 100

    return merged.sort_values(by='abs_difference', ascending=False).reset_index(
        drop=True
    )


# --- 3. SIDEBAR CONTROLS ---
st.sidebar.header('Analysis Parameters')

csv_path = st.sidebar.text_input(
    'Bus Dataset Path',
    value='../CTA_Bus_Ridership_All_Teams_2010_Onward.csv',
)
kmz_path = st.sidebar.text_input(
    'Bus Routes KMZ Path', value='../CTA_BusRoutes.kmz'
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
    value=True,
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

# --- 4. EXECUTION & MAPPING ---
try:
    raw_df = load_csv_dataset(csv_path)
    result_df = analyze_cta_bus_game_ridership(
        df=raw_df,
        teams=selected_teams,
        exclusive=exclusive_mode,
        day_of_week=None if selected_day == 'All' else selected_day,
        month=selected_month,
        start_year=year_range[0],
        end_year=year_range[1],
        strict_baseline=strict_baseline_mode,
    )

    routes_df = load_bus_routes(kmz_path)
    map_df = pd.DataFrame()

    if routes_df.empty:
        st.error('The KMZ file produced **zero** parsed routes. Check your path.')
    elif result_df.empty:
        st.warning('No rows matched your current filters.')
    else:
        map_df = pd.merge(
            routes_df,
            result_df,
            left_on='route',
            right_on='route_key',
            how='inner',
        )

    # Metrics Summary
    col1, col2, col3 = st.columns(3)
    col1.metric('Bus Routes Analyzed', len(result_df))
    if not result_df.empty and 'abs_difference' in result_df.columns:
        top_route = result_df.iloc[0]
        col2.metric('Top Impact Route', str(top_route['route_key']))
        col3.metric(
            'Max Rider Surge', f'+{int(top_route["abs_difference"])} riders'
        )

    st.divider()

    # --- 5. RENDER MAP ---
    if not map_df.empty and 'lats' in map_df.columns:
        st.subheader('Interactive Chicago Bus Routes & Stadiums Map')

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

        fig = go.Figure()

        min_val = map_df[color_col].min()
        max_val = map_df[color_col].max()
        if min_val == max_val:
            max_val += 1e-5

        colorscale = pc.sequential.Viridis

        def get_color_from_scale(val):
            ratio = (val - min_val) / (max_val - min_val)
            ratio = max(0.0, min(1.0, ratio))
            idx = int(ratio * (len(colorscale) - 1))
            return colorscale[idx]

        # Group traces by color to drastically reduce DOM elements and speed up rendering
        color_grouped_traces = {}
        for _, row in map_df.iterrows():
            metric_val = row[color_col]
            line_color = get_color_from_scale(metric_val)
            
            hover_text = (
                f"<b>Route: {row['route']}</b><br>"
                f"Name: {row.get('routename', 'N/A')}<br>"
                f"Game Avg Rides: {row['avg_rides_game']:.1f}<br>"
                f"Non-Game Avg Rides: {row['avg_rides_nongame']:.1f}<br>"
                f"Raw Increase: +{row['abs_difference']:.1f}<br>"
                f"Pct Increase: {row['pct_difference']:.1f}%"
            )

            if line_color not in color_grouped_traces:
                color_grouped_traces[line_color] = {
                    'lats': [], 'lons': [], 'text': []
                }
            
            # Use `None` separators to chain multiple coordinate segments in a single trace per color
            color_grouped_traces[line_color]['lats'].extend(row['lats'] + [None])
            color_grouped_traces[line_color]['lons'].extend(row['lons'] + [None])
            color_grouped_traces[line_color]['text'].extend([hover_text] * (len(row['lats']) + 1))

        for line_color, data in color_grouped_traces.items():
            fig.add_trace(
                go.Scattermap(
                    lat=data['lats'],
                    lon=data['lons'],
                    mode='lines',
                    line=dict(color=line_color, width=4.0),
                    hoverinfo='text',
                    text=data['text'],
                    showlegend=False,
                )
            )

        # Add Stadium Markers Trace (Covering all 5 teams / 4 major venues)
        stadiums_data = [
            {"name": "Wrigley Field", "team": "Cubs", "lat": 41.9484, "lon": -87.6553},
            {"name": "Guaranteed Rate Field", "team": "White Sox", "lat": 41.8303, "lon": -87.6338},
            {"name": "Soldier Field", "team": "Bears", "lat": 41.8623, "lon": -87.6167},
            {"name": "United Center", "team": "Blackhawks & Bulls", "lat": 41.8807, "lon": -87.6742},
        ]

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

        # Add colorbar scale anchor
        fig.add_trace(
            go.Scattermap(
                lat=[None],
                lon=[None],
                mode='markers',
                marker=dict(
                    size=0.1,
                    color=[min_val, max_val],
                    colorscale='Viridis',
                    colorbar=dict(title=color_label),
                    showscale=True,
                ),
                showlegend=False,
                hoverinfo='none',
            )
        )

        fig.update_layout(
            map_style='carto-positron',
            margin={'r': 0, 't': 0, 'l': 0, 'b': 0},
            height=650,
            map_center={'lat': 41.8781, 'lon': -87.6298},
            map_zoom=10.5,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info('No geographic route matches found. Review data table below.')

    # Data Table View
    with st.expander('View Raw Route Data Table'):
        st.dataframe(result_df, use_container_width=True)

except FileNotFoundError as e:
    st.error(f'File not found error: {e}. Please check your CSV and KMZ file paths.')
except Exception as e:
    st.error(f'An error occurred during analysis: {e}')