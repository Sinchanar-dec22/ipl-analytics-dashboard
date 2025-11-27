import pandas as pd
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# BASIC CONFIG & LIGHT STYLING
# --------------------------------------------------
st.set_page_config(
    page_title="IPL Analytics Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for a cleaner look
st.markdown(
    """
    <style>
        .main > div {
            padding-top: 1rem;
            padding-bottom: 1rem;
        }
        .metric-card {
            background: #0f172a;
            padding: 16px;
            border-radius: 12px;
            color: white;
        }
        .metric-label {
            font-size: 0.85rem;
            color: #cbd5f5;
        }
        .metric-value {
            font-size: 1.4rem;
            font-weight: 700;
        }
        .stTabs [role="tablist"] {
            gap: 8px;
        }
        .stTabs [role="tab"] {
            padding: 8px 16px;
            border-radius: 999px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🏏 IPL Analytics Dashboard")
st.caption("Interactive dashboard built from Spark SQL outputs (CSV files exported from Colab).")

# --------------------------------------------------
# SIDEBAR – FILE UPLOADS
# --------------------------------------------------
st.sidebar.header("① Upload CSV files")

season_file = st.sidebar.file_uploader("season_summary.csv", type="csv")
batsman_file = st.sidebar.file_uploader("batsman_stats.csv", type="csv")
bowler_file = st.sidebar.file_uploader("bowler_stats.csv", type="csv")
team_wins_file = st.sidebar.file_uploader("team_wins_by_season.csv", type="csv")
venue_file = st.sidebar.file_uploader("venue_summary.csv", type="csv")


def read_csv(uploaded):
    if uploaded is None:
        return None
    return pd.read_csv(uploaded)


season_df = read_csv(season_file)
batsman_df = read_csv(batsman_file)
bowler_df = read_csv(bowler_file)
team_wins_df = read_csv(team_wins_file)
venue_df = read_csv(venue_file)

if all(df is None for df in [season_df, batsman_df, bowler_df, team_wins_df, venue_df]):
    st.info("⬅️ Upload at least **season_summary.csv** to get started.")
    st.stop()

# --------------------------------------------------
# GLOBAL FILTER – SEASONS
# --------------------------------------------------
st.sidebar.header("② Global Filters")


def get_seasons():
    seasons = set()
    for df in [season_df, batsman_df, bowler_df, team_wins_df]:
        if df is not None and "season_year" in df.columns:
            seasons.update(df["season_year"].dropna().unique())
    return sorted(list(seasons))


all_seasons = get_seasons()
selected_seasons = (
    st.sidebar.multiselect(
        "Season filter",
        all_seasons,
        default=all_seasons,
    )
    if all_seasons
    else []
)

# --------------------------------------------------
# TABS
# --------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "📊 Season Overview",
        "🏏 Batsmen Analysis",
        "🎯 Bowlers Analysis",
        "👥 Teams & Rankings",
        "🏟️ Venues",
    ]
)

# ==================================================
# TAB 1 – SEASON OVERVIEW
# ==================================================
with tab1:
    st.subheader("📊 Season Overview")

    if season_df is None:
        st.warning("Please upload **season_summary.csv** to view this section.")
    else:
        df = season_df.copy()
        if selected_seasons:
            df = df[df["season_year"].isin(selected_seasons)]

        if df.empty:
            st.warning("No data after applying filters.")
        else:
            # KPI-like metrics
            c1, c2, c3, c4 = st.columns(4)
            total_seasons = df["season_year"].nunique()
            total_matches = int(df["matches"].sum())
            total_runs = int(df["total_runs"].sum())
            max_run_season = df.loc[df["total_runs"].idxmax(), "season_year"]

            with c1:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Total Seasons</div>
                        <div class="metric-value">{total_seasons}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Total Matches</div>
                        <div class="metric-value">{total_matches}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c3:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Total Runs Scored</div>
                        <div class="metric-value">{total_runs}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c4:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">Highest Run Season</div>
                        <div class="metric-value">{max_run_season}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("---")

            col_a, col_b = st.columns(2)

            with col_a:
                st.markdown("#### Total Runs per Season")
                fig = px.bar(
                    df,
                    x="season_year",
                    y="total_runs",
                    labels={"season_year": "Season", "total_runs": "Total Runs"},
                )
                st.plotly_chart(fig, use_container_width=True)

            with col_b:
                st.markdown("#### Average Runs per Match per Season")
                fig2 = px.line(
                    df,
                    x="season_year",
                    y="avg_runs_per_match",
                    markers=True,
                    labels={
                        "season_year": "Season",
                        "avg_runs_per_match": "Avg Runs / Match",
                    },
                )
                st.plotly_chart(fig2, use_container_width=True)

            st.markdown("#### Raw Season Summary Data")
            st.dataframe(df, use_container_width=True)

# ==================================================
# TAB 2 – BATSMEN ANALYSIS
# ==================================================
with tab2:
    st.subheader("🏏 Batsmen Analysis")

    if batsman_df is None:
        st.warning("Please upload **batsman_stats.csv** to view this section.")
    else:
        df = batsman_df.copy()
        if selected_seasons:
            df = df[df["season_year"].isin(selected_seasons)]

        if df.empty:
            st.warning("No batsman data after applying filters.")
        else:
            # Sidebar controls (specific to this tab)
            st.sidebar.markdown("---")
            st.sidebar.subheader("Batsmen Options")
            top_n_bat = st.sidebar.slider(
                "Top N batsmen (by runs)", 5, 50, 15, key="top_n_bat"
            )

            # Player search
            search_name = st.text_input("🔍 Search player (contains):")
            if search_name:
                df_filtered = df[
                    df["player_name"].str.contains(
                        search_name, case=False, na=False
                    )
                ]
            else:
                df_filtered = df

            # Aggregate career stats for top N
            career = (
                df_filtered.groupby("player_name", as_index=False)
                .agg({"runs": "sum", "balls_faced": "sum"})
            )
            career["strike_rate"] = (
                career["runs"] * 100.0 / career["balls_faced"]
            ).round(2)
            career = career.sort_values("runs", ascending=False).head(top_n_bat)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### Top Batsmen by Total Runs")
                fig = px.bar(
                    career,
                    x="player_name",
                    y="runs",
                    hover_data=["strike_rate"],
                    labels={"player_name": "Batsman", "runs": "Total Runs"},
                )
                fig.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig, use_container_width=True)

            with c2:
                st.markdown("#### Runs vs Strike Rate")
                fig_scatter = px.scatter(
                    career,
                    x="runs",
                    y="strike_rate",
                    text="player_name",
                    labels={"runs": "Total Runs", "strike_rate": "Strike Rate"},
                )
                fig_scatter.update_traces(textposition="top center")
                st.plotly_chart(fig_scatter, use_container_width=True)

            # Detailed view for a selected player
            st.markdown("---")
            st.markdown("#### Player Season-wise Breakdown")

            unique_players = sorted(
                df_filtered["player_name"].dropna().unique().tolist()
            )
            selected_player = st.selectbox(
                "Select a player", ["(All)"] + unique_players
            )

            if selected_player != "(All)":
                player_season = df[
                    df["player_name"] == selected_player
                ].sort_values("season_year")
                st.write(f"**{selected_player} – Season-wise Stats**")
                st.dataframe(player_season, use_container_width=True)

                fig_ps = px.bar(
                    player_season,
                    x="season_year",
                    y="runs",
                    labels={"season_year": "Season", "runs": "Runs"},
                    title=f"Runs by Season – {selected_player}",
                )
                st.plotly_chart(fig_ps, use_container_width=True)
            else:
                st.dataframe(df_filtered, use_container_width=True)

# ==================================================
# TAB 3 – BOWLERS ANALYSIS
# ==================================================
with tab3:
    st.subheader("🎯 Bowlers Analysis")

    if bowler_df is None:
        st.warning("Please upload **bowler_stats.csv** to view this section.")
    else:
        df = bowler_df.copy()
        if selected_seasons:
            df = df[df["season_year"].isin(selected_seasons)]

        if df.empty:
            st.warning("No bowler data after applying filters.")
        else:
            st.sidebar.subheader("Bowlers Options")
            top_n_bowl = st.sidebar.slider(
                "Top N bowlers (by wickets)", 5, 50, 15, key="top_n_bowl"
            )

            search_bowler = st.text_input("🔍 Search bowler (contains):")
            if search_bowler:
                df_filtered = df[
                    df["player_name"].str.contains(
                        search_bowler, case=False, na=False
                    )
                ]
            else:
                df_filtered = df

            career = (
                df_filtered.groupby("player_name", as_index=False)
                .agg(
                    {
                        "wickets": "sum",
                        "runs_conceded": "sum",
                        "legal_balls": "sum",
                    }
                )
            )
            career["economy"] = (
                career["runs_conceded"] * 6.0 / career["legal_balls"]
            ).round(2)
            career = career.sort_values(
                ["wickets", "economy"], ascending=[False, True]
            ).head(top_n_bowl)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### Top Bowlers by Wickets")
                fig = px.bar(
                    career,
                    x="player_name",
                    y="wickets",
                    hover_data=["economy"],
                    labels={"player_name": "Bowler", "wickets": "Total Wickets"},
                )
                fig.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig, use_container_width=True)

            with c2:
                st.markdown("#### Wickets vs Economy")
                fig_scatter = px.scatter(
                    career,
                    x="wickets",
                    y="economy",
                    text="player_name",
                    labels={"wickets": "Wickets", "economy": "Economy"},
                )
                fig_scatter.update_traces(textposition="top center")
                st.plotly_chart(fig_scatter, use_container_width=True)

            st.markdown("---")
            st.markdown("#### Bowler Season-wise Breakdown")

            unique_bowlers = sorted(
                df_filtered["player_name"].dropna().unique().tolist()
            )
            selected_bowler = st.selectbox(
                "Select a bowler", ["(All)"] + unique_bowlers
            )

            if selected_bowler != "(All)":
                bowler_season = df[
                    df["player_name"] == selected_bowler
                ].sort_values("season_year")
                st.write(f"**{selected_bowler} – Season-wise Stats**")
                st.dataframe(bowler_season, use_container_width=True)

                fig_bs = px.bar(
                    bowler_season,
                    x="season_year",
                    y="wickets",
                    labels={"season_year": "Season", "wickets": "Wickets"},
                    title=f"Wickets by Season – {selected_bowler}",
                )
                st.plotly_chart(fig_bs, use_container_width=True)
            else:
                st.dataframe(df_filtered, use_container_width=True)

# ==================================================
# TAB 4 – TEAMS & RANKINGS
# ==================================================
with tab4:
    st.subheader("👥 Teams & Rankings")

    if team_wins_df is None:
        st.warning("Please upload **team_wins_by_season.csv** to view this section.")
    else:
        df = team_wins_df.copy()
        if selected_seasons:
            df = df[df["season_year"].isin(selected_seasons)]

        if df.empty:
            st.warning("No team data after applying filters.")
        else:
            # Overall ranking (within selected seasons)
            st.markdown("#### Overall Team Wins (across selected seasons)")
            overall = (
                df.groupby("team_name", as_index=False)["matches_won"].sum()
            ).sort_values("matches_won", ascending=False)

            fig_rank = px.bar(
                overall,
                x="team_name",
                y="matches_won",
                labels={"team_name": "Team", "matches_won": "Total Wins"},
            )
            fig_rank.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig_rank, use_container_width=True)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### Team Wins by Season")

                teams = sorted(df["team_name"].dropna().unique().tolist())
                selected_team = st.selectbox("Select a team", teams)

                team_season = df[
                    df["team_name"] == selected_team
                ].sort_values("season_year")
                fig_ts = px.bar(
                    team_season,
                    x="season_year",
                    y="matches_won",
                    labels={
                        "season_year": "Season",
                        "matches_won": "Matches Won",
                    },
                    title=f"{selected_team} – Wins by Season",
                )
                st.plotly_chart(fig_ts, use_container_width=True)

            with c2:
                st.markdown("#### Share of Wins (Pie Chart)")
                fig_pie = px.pie(
                    overall,
                    names="team_name",
                    values="matches_won",
                )
                st.plotly_chart(fig_pie, use_container_width=True)

            st.markdown("---")
            st.markdown("#### Raw Team Wins Data")
            st.dataframe(df, use_container_width=True)

# ==================================================
# TAB 5 – VENUES
# ==================================================
with tab5:
    st.subheader("🏟️ Venues")

    if venue_df is None:
        st.warning("Please upload **venue_summary.csv** to view this section.")
    else:
        df = venue_df.copy()

        if df.empty:
            st.warning("No venue data available.")
        else:
            st.sidebar.subheader("Venue Options")
            top_n_venues = st.sidebar.slider(
                "Top N venues (by matches)", 5, 50, 20, key="top_n_venues"
            )

            # Filters for city / country
            col_filter_1, col_filter_2 = st.columns(2)
            with col_filter_1:
                cities = ["(All)"] + sorted(
                    df["city_name"].dropna().unique().tolist()
                )
                selected_city = st.selectbox("Filter by city", cities)
            with col_filter_2:
                countries = ["(All)"] + sorted(
                    df["country_name"].dropna().unique().tolist()
                )
                selected_country = st.selectbox("Filter by country", countries)

            df_filtered = df.copy()
            if selected_city != "(All)":
                df_filtered = df_filtered[
                    df_filtered["city_name"] == selected_city
                ]
            if selected_country != "(All)":
                df_filtered = df_filtered[
                    df_filtered["country_name"] == selected_country
                ]

            if df_filtered.empty:
                st.warning("No venues match the selected filters.")
            else:
                st.markdown("#### Top Venues by Matches Hosted")
                top_venues = df_filtered.sort_values(
                    "matches", ascending=False
                ).head(top_n_venues)

                fig_v = px.bar(
                    top_venues,
                    x="venue_name",
                    y="matches",
                    hover_data=["avg_runs_per_match"],
                    labels={"venue_name": "Venue", "matches": "Matches"},
                )
                fig_v.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig_v, use_container_width=True)

                st.markdown("#### Venue Details Table")
                st.dataframe(df_filtered, use_container_width=True)
