import os
import xml.etree.ElementTree as ET
import zipfile
import re
import pandas as pd
import matplotlib.pyplot as plt

# --- 1. DATA EXTRACTION & ANALYSIS FUNCTIONS ---

@st.cache_data if 'st' in globals() else (lambda f: f)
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
                            route_id = simple_data.text.strip() if simple_data.text else None
                        elif 'name' in attr_name:
                            route_name = simple_data.text.strip() if simple_data.text else route_name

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
        print(f'Could not parse Bus KMZ file: {e}')

    return pd.DataFrame(routes_data)


def load_csv_dataset(csv_path):
    """Loads and caches the raw CSV dataset."""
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


def analyze_cta_bus_game_ridership(
    df, teams, exclusive=False, day_of_week=None, month=None, start_year=2010, end_year=2026, strict_baseline=True
):
    if df.empty:
        return pd.DataFrame()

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

    if strict_baseline and all_game_cols:
        non_game_mask = ~filtered_df[all_game_cols].any(axis=1)
    else:
        non_game_mask = ~target_playing

    df_game = filtered_df[game_mask].copy()
    df_nongame = filtered_df[non_game_mask].copy()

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


# --- 2. GENERATE INDIVIDUAL TEAM MATPLOTLIB CHARTS ---

def generate_individual_bus_charts(csv_path):
    teams_available = ['cubs', 'whitesox', 'bears', 'blackhawks', 'bulls']

    team_colors = {
        'cubs': '#0E3386',       # Cubs Blue
        'whitesox': '#27251F',   # Sox Black/Dark Gray
        'bears': '#0B162A',      # Bears Navy
        'blackhawks': '#CF0A2C', # Blackhawks Red
        'bulls': '#CE1141'       # Bulls Red
    }

    raw_df = load_csv_dataset(csv_path)
    if raw_df.empty:
        print(f"Could not load dataset from {csv_path}")
        return

    for team in teams_available:
        # Restrict Bears to Sunday only; leave other teams unfiltered by day of week
        dow = 'Sunday' if team == 'bears' else None

        result_df = analyze_cta_bus_game_ridership(
            df=raw_df,
            teams=[team],
            exclusive=True,
            day_of_week=dow,
            month=None,
            start_year=2010,
            end_year=2026,
            strict_baseline=True
        )

        if result_df.empty:
            print(f"No bus data found for team: {team}")
            continue

        # Get Top 10 bus routes by absolute rider increase and sort ascending for horizontal bar chart
        top10_df = result_df.nlargest(10, 'abs_difference').sort_values('abs_difference', ascending=True)

        fig, ax = plt.subplots(figsize=(10, 6))

        # Format route labels to include route number and route name if available
        labels = []
        for _, row in top10_df.iterrows():
            r_id = row['route_key']
            r_name = row.get('routename', '')
            if r_name and str(r_name).lower() != 'nan' and r_name != r_id:
                labels.append(f"Route {r_id}: {r_name}")
            else:
                labels.append(f"Route {r_id}")

        bars = ax.barh(
            labels,
            top10_df['abs_difference'],
            color=team_colors.get(team, '#1f77b4'),
            edgecolor='black',
            linewidth=0.5
        )

        # Add data labels next to bars
        max_val = top10_df['abs_difference'].max() if not top10_df.empty else 1
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + (max_val * 0.01),
                bar.get_y() + bar.get_height() / 2,
                f"+{int(width):,}",
                ha='left', va='center',
                fontsize=9, fontweight='bold', color='#333333'
            )

        team_display_name = 'Chicago White Sox' if team == 'whitesox' else f'Chicago {team.title()}'
        
        condition_label = 'Exclusive Sunday Games' if team == 'bears' else 'Exclusive Game Days'
        
        ax.set_title(
            f"Top 10 Bus Route Rider Surge: {team_display_name}\n"
            f"{condition_label} | Strict Non-Game Baseline (2010–2026)",
            fontsize=13, fontweight='bold', pad=15
        )
        ax.set_xlabel("Average Rider Increase (Count)", fontsize=11, labelpad=10)
        ax.set_ylabel("CTA Bus Route", fontsize=11, labelpad=10)

        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.xaxis.grid(True, linestyle='--', alpha=0.6, color='grey')
        ax.set_axisbelow(True)

        plt.tight_layout()

        filename = f"cta_bus_top10_riders_{team}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Saved chart for {team_display_name} as {filename}")

        plt.show()
        plt.close()


if __name__ == "__main__":
    csv_path = "/home/avery/bleacher_traffic/CTA_Bus_Ridership_All_Teams_2010_Onward.csv"
    
    generate_individual_bus_charts(csv_path)