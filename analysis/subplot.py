import os
import re
import pandas as pd
import matplotlib.pyplot as plt


# --- 1. CORE ANALYSIS FUNCTIONS ---

def analyze_cta_rail_game_ridership(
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


def load_bus_csv_dataset(csv_path):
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
    df,
    teams,
    exclusive=False,
    day_of_week=None,
    month=None,
    start_year=2010,
    end_year=2026,
    strict_baseline=True,
):
    if df.empty:
        return pd.DataFrame()

    filtered_df = df[(df['year'] >= start_year) & (df['year'] <= end_year)]

    if day_of_week and day_of_week != 'All':
        filtered_df = filtered_df[
            filtered_df['day_of_week'].str.lower() == day_of_week.lower()
        ]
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
            filtered_df[other_cols].any(axis=1)
            if other_cols
            else pd.Series(False, index=filtered_df.index)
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
        df_game.groupby(
            ['route_key', 'routename'] if 'routename' in df_game.columns else ['route_key']
        )['rides']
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


# --- 2. COMBINED RAIL + BUS SUBPLOT GENERATOR ---

def _plot_barh_on_ax(ax, labels, values, color, title, xlabel, ylabel):
    bars = ax.barh(
        labels,
        values,
        color=color,
        edgecolor='black',
        linewidth=0.5,
    )

    max_val = max(values) if len(values) > 0 else 1
    for bar in bars:
        width = bar.get_width()
        ax.text(
            width + (max_val * 0.015),
            bar.get_y() + bar.get_height() / 2,
            f'+{int(round(width)):,}',
            ha='left',
            va='center',
            fontsize=8.5,
            fontweight='bold',
            color='#333333',
        )

    ax.set_xlim(0, max_val * 1.16)
    ax.set_title(title, fontsize=11.5, fontweight='bold', pad=10)
    ax.set_xlabel(xlabel, fontsize=10, labelpad=8)
    ax.set_ylabel(ylabel, fontsize=10, labelpad=8)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.xaxis.grid(True, linestyle='--', alpha=0.6, color='grey')
    ax.set_axisbelow(True)


def generate_combined_team_subplots(rail_csv_path, bus_csv_path, output_dir='.'):
    os.makedirs(output_dir, exist_ok=True)
    teams_available = ['cubs', 'whitesox', 'bears', 'blackhawks', 'bulls']

    team_colors = {
        'cubs': '#0E3386',        # Cubs Blue
        'whitesox': '#27251F',    # Sox Black/Dark Gray
        'bears': '#0B162A',       # Bears Navy
        'blackhawks': '#CF0A2C',  # Blackhawks Red
        'bulls': '#CE1141',       # Bulls Red
    }

    rail_df = pd.read_csv(rail_csv_path) if os.path.exists(rail_csv_path) else pd.DataFrame()
    bus_df = load_bus_csv_dataset(bus_csv_path)

    for team in teams_available:
        dow = 'Sunday' if team == 'bears' else None

        rail_res = analyze_cta_rail_game_ridership(
            df_or_path=rail_df,
            teams=[team],
            exclusive=True,
            day_of_week=dow,
            month=None,
            start_year=2010,
            end_year=2026,
            strict_baseline=True,
        ) if not rail_df.empty else pd.DataFrame()

        bus_res = analyze_cta_bus_game_ridership(
            df=bus_df,
            teams=[team],
            exclusive=True,
            day_of_week=dow,
            month=None,
            start_year=2010,
            end_year=2026,
            strict_baseline=True,
        ) if not bus_df.empty else pd.DataFrame()

        if rail_res.empty and bus_res.empty:
            print(f'No rail or bus data found for team: {team}')
            continue

        team_display_name = (
            'Chicago White Sox' if team == 'whitesox' else f'Chicago {team.title()}'
        )
        condition_label = (
            'Exclusive Sunday Games' if team == 'bears' else 'Exclusive Game Days'
        )
        color = team_colors.get(team, '#1f77b4')

        fig, (ax_rail, ax_bus) = plt.subplots(1, 2, figsize=(18, 6.5))

        # Left subplot: CTA 'L' Rail Stations
        if not rail_res.empty:
            top10_rail = rail_res.nlargest(10, 'abs_difference').sort_values(
                'abs_difference', ascending=True
            )
            _plot_barh_on_ax(
                ax=ax_rail,
                labels=top10_rail['stationname'],
                values=top10_rail['abs_difference'],
                color=color,
                title="Top 10 'L' Rail Stations",
                xlabel='Average Rider Increase (Count)',
                ylabel='CTA Rail Station',
            )
        else:
            ax_rail.text(0.5, 0.5, 'No Rail Data Available', ha='center', va='center')
            ax_rail.set_title("Top 10 'L' Rail Stations", fontsize=11.5, fontweight='bold')

        # Right subplot: CTA Bus Routes
        if not bus_res.empty:
            top10_bus = bus_res.nlargest(10, 'abs_difference').sort_values(
                'abs_difference', ascending=True
            )
            bus_labels = []
            for _, row in top10_bus.iterrows():
                r_id = row['route_key']
                r_name = row.get('routename', '')
                if r_name and str(r_name).lower() != 'nan' and str(r_name).strip() != r_id:
                    bus_labels.append(f'Route {r_id}: {r_name}')
                else:
                    bus_labels.append(f'Route {r_id}')

            _plot_barh_on_ax(
                ax=ax_bus,
                labels=bus_labels,
                values=top10_bus['abs_difference'],
                color=color,
                title='Top 10 Bus Routes',
                xlabel='Average Rider Increase (Count)',
                ylabel='CTA Bus Route',
            )
        else:
            ax_bus.text(0.5, 0.5, 'No Bus Data Available', ha='center', va='center')
            ax_bus.set_title('Top 10 Bus Routes', fontsize=11.5, fontweight='bold')

        fig.suptitle(
            f'Top 10 Rider Surge Comparison (Rail vs. Bus): {team_display_name}\n'
            f'{condition_label} | Strict Non-Game Baseline (2010–2026)',
            fontsize=14,
            fontweight='bold',
            y=1.02,
        )

        plt.tight_layout()

        filename = os.path.join(output_dir, f'cta_rail_bus_top10_{team}.png')
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f'Saved combined subplot for {team_display_name} as {filename}')

        plt.show()
        plt.close()


if __name__ == '__main__':
    rail_csv = '/home/avery/bleacher_traffic/CTA_Ridership_All_Teams_2010_Onward.csv'
    bus_csv = '/home/avery/bleacher_traffic/CTA_Bus_Ridership_All_Teams_2010_Onward.csv'
    generate_combined_team_subplots(rail_csv, bus_csv)