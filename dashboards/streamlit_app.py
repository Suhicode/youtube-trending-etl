 #!/usr/bin/env python3
"""
YouTube Trending Videos Dashboard

An interactive Streamlit dashboard for analyzing YouTube trending videos data.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta, timezone
import psycopg2
from psycopg2 import sql
import os
from pathlib import Path
import json
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy import create_engine

# Page configuration
st.set_page_config(
    page_title="YouTube Trending Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .stPlotlyChart {
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 15px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    </style>
""", unsafe_allow_html=True)

# Database connection function
def get_db_connection():
    """Establish connection to the PostgreSQL database using SQLAlchemy."""
    try:
        # Load database configuration
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "config.json"
        
        if not config_path.exists():
            example_path = config_dir / "config.example.json"
            st.warning(f"⚠️ config.json not found, using example config at {example_path}")
            config_path = example_path
            
        with open(config_path) as f:
            config = json.load(f)
        
        db_config = config.get('database', {})
        user = db_config.get('user', 'postgres')
        password = db_config.get('password', '')
        host = db_config.get('host', 'localhost')
        port = db_config.get('port', 5432)
        dbname = db_config.get('dbname', 'youtube_trending')
        
        db_url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{dbname}"
        engine = create_engine(db_url)
        return engine
    except Exception as e:
        st.error(f"❌ Error connecting to database: {e}")
        return None

# Data loading functions
@st.cache_data(ttl=3600)  # Cache data for 1 hour
def load_data() -> pd.DataFrame:
    """Load trending videos data from the database."""
    conn = get_db_connection()
    if not conn:
        return pd.DataFrame()
    
    try:
        # Use SQLAlchemy engine directly with pandas
        engine = conn
        # First, find the correct table name
        with engine.connect() as connection:
            result = connection.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND (table_name = 'youtube_trending' OR table_name = 'youtube_videos')
                LIMIT 1;
            """)
            row = result.fetchone()
        if not row:
            st.error("❌ No YouTube data tables found in the database.")
            return pd.DataFrame()
        table_name = 'youtube_trending'
        # Get all column names from the table
        with engine.connect() as connection:
            result = connection.execute(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = '{table_name}';
            """)
            columns = [r[0] for r in result.fetchall()]
        
        # Map possible column names to standard names
        column_mapping = {
            'video_id': 'video_id',
            'title': 'title',
            'channel_title': 'channel_title',
            'category_id': 'category_id',
            'view_count': 'view_count',
            'like_count': 'likes',           # Changed from 'like_count' to 'likes' to match database
            'comment_count': 'comment_count',
            'published_at': 'published_at',  
            'region': 'region_code',        # Using region_code from youtube_trending table
            'trending_date': 'etl_timestamp'  
        }
        
        # Find the actual column names in the database
        actual_columns = {}
        for std_name, possible_name in column_mapping.items():
            for col in columns:
                if col.lower() == possible_name.lower():
                    actual_columns[std_name] = col
                    break
        
        # Build the SELECT part of the query
        select_parts = []
        
        # Add required columns
        for std_name, db_name in actual_columns.items():
            if std_name in ['video_id', 'title', 'channel_title', 'category_id', 'view_count', 'region', 'likes']:
                select_parts.append(f'"{db_name}" as "{std_name}"')
        
        # Add optional columns with NULL fallback
        for std_name, db_name in actual_columns.items():
            if std_name in ['like_count', 'comment_count', 'published_at', 'trending_date']:
                if db_name in columns:
                    select_parts.append(f'"{db_name}" as "{std_name}"')
                elif std_name == 'like_count' and 'likes' in actual_columns:
                    # Map 'likes' to 'like_count' if 'like_count' doesn't exist but 'likes' does
                    select_parts.append(f'"{actual_columns["likes"]}" as "like_count"')
                else:
                    select_parts.append(f'NULL as "{std_name}"')
        
        # Add calculated columns - using the actual column names from the database
        if 'view_count' in actual_columns and 'likes' in actual_columns:
            select_parts.append('(CASE WHEN "view_count" > 0 THEN ("likes"::float / NULLIF("view_count", 0)) * 100 ELSE 0 END) as like_ratio')
        else:
            select_parts.append('0 as like_ratio')
            
        if 'view_count' in actual_columns and 'comment_count' in actual_columns:
            select_parts.append('(CASE WHEN "view_count" > 0 THEN ("comment_count"::float / NULLIF("view_count", 0)) * 100 ELSE 0 END) as comment_ratio')
        else:
            select_parts.append('0 as comment_ratio')
        
        # Build the WHERE clause - using etl_timestamp for filtering recent data
        date_column = actual_columns.get('trending_date')  # This will be 'etl_timestamp' from our mapping
        # Only filter if the column exists
        where_clause = ''
        # If we couldn't find a date column, don't filter by date
        if not date_column:
            st.warning("⚠️ Could not find a suitable date column for filtering. Showing all data.")
        
        # Build the final query
        query = f"""
        SELECT {', '.join(select_parts)}
        FROM "{table_name}"
        {where_clause}
        """.strip()
        
        # Execute the query
        st.write("SQL Query:", query)
        df = pd.read_sql_query(query, engine)
        st.write("Loaded DataFrame shape:", df.shape)
        st.write("Loaded DataFrame columns:", df.columns.tolist())
        st.write("Loaded DataFrame sample:", df.head())
        # Map published_at to publish_time for dashboard compatibility
        if 'published_at' in df.columns and 'publish_time' not in df.columns:
            df['publish_time'] = df['published_at']
        
        # Ensure like_count is available - either from like_count or likes column
        if 'like_count' not in df.columns and 'likes' in df.columns:
            df['like_count'] = df['likes']
        elif 'like_count' not in df.columns:
            df['like_count'] = 0  # Default to 0 if no like data is available
        
        # Ensure required columns exist
        required_columns = ['video_id', 'title', 'channel_title', 'view_count']
        for col in required_columns:
            if col not in df.columns:
                st.error(f"❌ Required column '{col}' not found in the database")
                return pd.DataFrame()
        
        # Ensure numeric columns are correctly typed
        numeric_cols = ['view_count', 'like_count', 'comment_count', 'like_ratio', 'comment_ratio']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Ensure date columns are properly typed
        date_columns = ['publish_time', 'trending_date']
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        return df
        
    except Exception as e:
        st.error(f"❌ Error loading data: {e}")
        return pd.DataFrame()
    finally:
        pass

# Load data
df = load_data()

# Sidebar filters
def create_sidebar_filters(df: pd.DataFrame) -> Dict[str, Any]:
    """Create sidebar filters and return filter values."""
    st.sidebar.title("🔍 Filters")
    
    # Date range filter - default to last 3 days or available data range
    if not df.empty and 'publish_time' in df.columns:
        min_date = df['publish_time'].min().to_pydatetime()
        max_date = df['publish_time'].max().to_pydatetime()
        # If we have very recent data (last 3 days), use that as default range
        if (datetime.now(timezone.utc) - min_date).days <= 3:
            default_start = min_date
            default_end = max_date
        else:
            default_start = max_date - timedelta(days=3)
            default_end = max_date
    else:
        min_date = datetime.now() - timedelta(days=3)
        max_date = datetime.now()
        default_start = min_date
        default_end = max_date
    
    # Ensure dates are valid
    if pd.isna(min_date) or min_date is None:
        min_date = datetime.now() - timedelta(days=3)
    if pd.isna(max_date) or max_date is None:
        max_date = datetime.now()
    
    # Ensure min_date is not after max_date
    if min_date > max_date:
        min_date = max_date - timedelta(days=3)
    
    # If we have very little data, show a warning
    if not df.empty and (max_date - min_date).days < 1:
        st.sidebar.warning("⚠️ Limited data available. Consider collecting more data for better insights.")
    
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(default_start, default_end),
        min_value=min_date,
        max_value=max_date,
        key="date_range"
    )
    
    # Region filter - check for different possible region column names
    region_col = None
    for col in ['region', 'region_code', 'country']:
        if col in df.columns:
            region_col = col
            break
    
    if region_col:
        regions = sorted(df[region_col].dropna().unique())
        selected_regions = st.sidebar.multiselect(
            "Regions",
            options=regions,
            default=regions[:3] if len(regions) > 0 else [],
            key="regions"
        )
    else:
        regions = []
        selected_regions = []
    
    # Category filter
    categories = []
    if 'category_id' in df.columns:
        categories = sorted(df['category_id'].dropna().unique())
    
    selected_categories = st.sidebar.multiselect(
        "Categories",
        options=categories,
        default=categories[:3] if len(categories) > 0 else [],
        key="categories"
    )
    
    # Minimum views filter
    min_views = 0
    if 'view_count' in df.columns:
        max_views = int(df['view_count'].max()) if not df.empty and not df['view_count'].isna().all() else 1000000
        min_views = st.sidebar.number_input(
            "Minimum Views",
            min_value=0,
            max_value=max_views,
            value=0,
            step=1000,
            key="min_views"
        )
    
    return {
        'date_range': date_range if isinstance(date_range, tuple) and len(date_range) == 2 else (min_date, max_date),
        'regions': selected_regions,
        'categories': selected_categories,
        'min_views': min_views,
        'region_col': region_col  # Pass the actual column name for filtering
    }

# Apply filters
def apply_filters(df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
    """Filter the dataframe based on the selected filters."""
    if df.empty:
        return df
    
    # Make a copy to avoid SettingWithCopyWarning
    filtered_df = df.copy()
    
    # Apply date filter
    if 'date_range' in filters and len(filters['date_range']) == 2 and 'publish_time' in filtered_df.columns:
        start_date, end_date = filters['date_range']
        if start_date and end_date:
            filtered_df = filtered_df[
                (filtered_df['publish_time'].dt.date >= start_date) & 
                (filtered_df['publish_time'].dt.date <= end_date)
            ]
    
    # Apply region filter
    if 'regions' in filters and filters['regions'] and 'region_col' in filters and filters['region_col']:
        region_col = filters['region_col']
        if region_col in filtered_df.columns:
            filtered_df = filtered_df[filtered_df[region_col].isin(filters['regions'])]
    
    # Apply category filter
    if 'categories' in filters and filters['categories'] and 'category_id' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['category_id'].isin(filters['categories'])]
    
    # Apply minimum views filter
    if 'min_views' in filters and 'view_count' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['view_count'] >= filters['min_views']]
    
    return filtered_df

# Visualization functions
def plot_trending_over_time(df: pd.DataFrame):
    """Plot trending videos over time."""
    if df.empty:
        st.warning("No data available for the selected filters.")
        return
    
    # Ensure we have the required columns
    if 'publish_time' not in df.columns or 'title' not in df.columns:
        st.error("Required columns ('publish_time', 'title') not found in the data.")
        return
    
    # Make a copy to avoid SettingWithCopyWarning
    plot_df = df.copy()
    
    # Convert to datetime if not already
    plot_df['publish_time'] = pd.to_datetime(plot_df['publish_time'])
    
    # For small date ranges, group by hour, otherwise by day
    date_range = plot_df['publish_time'].max() - plot_df['publish_time'].min()
    
    if date_range.days <= 1:
        # For single day, group by hour
        plot_df['time_group'] = plot_df['publish_time'].dt.floor('H')
        freq_label = 'Hour'
    else:
        # For multiple days, group by day
        plot_df['time_group'] = plot_df['publish_time'].dt.date
        freq_label = 'Date'
    
    # Group by time group and count videos
    df_grouped = plot_df.groupby('time_group').size().reset_index(name='count')
    
    # Create the plot
    fig = px.bar(
        df_grouped,
        x='time_group',
        y='count',
        title=f'Trending Videos Over Time (Grouped by {freq_label})',
        labels={'time_group': freq_label, 'count': 'Number of Videos'},
        text='count'
    )
    
    # Update layout
    fig.update_layout(
        xaxis_title=freq_label,
        yaxis_title='Number of Videos',
        hovermode='x unified',
        xaxis=dict(tickformat='%Y-%m-%d %H:00' if freq_label == 'Hour' else '%Y-%m-%d')
    )
    
    # Add count labels on top of bars
    fig.update_traces(texttemplate='%{text}', textposition='outside')
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Show data summary
    if len(df_grouped) < 10:  # Only show if we don't have too many data points
        st.caption(f"Showing {len(df_grouped)} time periods with {len(plot_df)} total videos")

def plot_top_categories(df: pd.DataFrame):
    """Plot top categories by video count and engagement."""
    if df.empty:
        st.warning("No data available for category analysis.")
        return
    
    # Check for required columns
    if 'category_id' not in df.columns:
        st.warning("Category data not available in the dataset.")
        return
    
    # Create a copy to avoid modifying the original dataframe
    df_cat = df.copy()
    
    # Get category counts
    category_counts = df_cat['category_id'].value_counts().reset_index()
    category_counts.columns = ['category_id', 'video_count']
    
    # If we have very few categories, show all, otherwise top 10
    max_categories = min(10, len(category_counts))
    top_categories = category_counts.nlargest(max_categories, 'video_count')
    
    # If we have engagement data, calculate average metrics per category
    engagement_metrics = pd.DataFrame()
    if all(col in df_cat.columns for col in ['view_count', 'like_count', 'comment_count']):
        # Calculate average engagement per category
        engagement = df_cat.groupby('category_id').agg({
            'view_count': 'mean',
            'like_count': 'mean',
            'comment_count': 'mean'
        }).reset_index()
        
        # Calculate engagement ratios (avoiding division by zero)
        engagement['avg_likes_per_view'] = engagement['like_count'] / engagement['view_count'].replace(0, float('nan'))
        engagement['avg_comments_per_view'] = engagement['comment_count'] / engagement['view_count'].replace(0, float('nan'))
        
        # Merge with category counts
        engagement_metrics = engagement.merge(category_counts, on='category_id')
        
        # Sort by video count for display
        engagement_metrics = engagement_metrics.sort_values('video_count', ascending=False)
    
    # Create tabs for different views
    if engagement_metrics is not None and not engagement_metrics.empty:
        tab1, tab2 = st.tabs(["By Video Count", "Engagement Metrics"])
    else:
        tab1 = st.tabs(["By Video Count"])[0]
    
    with tab1:
        # Create horizontal bar chart for video counts
        fig_count = px.bar(
            top_categories,
            y='category_id',
            x='video_count',
            orientation='h',
            title=f'Top {max_categories} Categories by Video Count',
            labels={'category_id': 'Category', 'video_count': 'Number of Videos'},
            text='video_count',
            color='video_count',
            color_continuous_scale='Viridis'
        )
        
        # Update layout for better readability
        fig_count.update_layout(
            yaxis=dict(
                categoryorder='total ascending',
                title='Category',
                showline=True,
                linecolor='lightgray',
                automargin=True
            ),
            height=max(400, 40 * max_categories),  # Adjust height based on number of categories
            coloraxis_showscale=False,
            margin=dict(l=50, r=20, t=80, b=50),
            plot_bgcolor='rgba(0,0,0,0.02)',
            xaxis=dict(
                title='Number of Videos',
                showgrid=True,
                gridcolor='lightgray',
                showline=True,
                linecolor='lightgray'
            )
        )
        
        # Add count labels to bars
        fig_count.update_traces(
            texttemplate='%{text:,}',
            textposition='outside',
            marker_line_color='rgba(0,0,0,0.2)',
            marker_line_width=0.5
        )
        
        st.plotly_chart(fig_count, use_container_width=True)
        
        # Show data summary
        st.caption(f"Showing {len(top_categories)} of {len(category_counts)} total categories")
    
    # Add engagement metrics tab if we have the data
    if engagement_metrics is not None and not engagement_metrics.empty and len(engagement_metrics) > 1:
        with tab2:
            # Create a figure with secondary y-axis
            fig_engage = make_subplots(specs=[[{"secondary_y": True}]])
            
            # Add bars for video count
            fig_engage.add_trace(
                go.Bar(
                    x=engagement_metrics['category_id'],
                    y=engagement_metrics['video_count'],
                    name='Video Count',
                    marker_color='#636efa',
                    opacity=0.7,
                    text=engagement_metrics['video_count'],
                    texttemplate='%{text:,}',
                    textposition='auto'
                ),
                secondary_y=False,
            )
            
            # Add line for likes per view
            fig_engage.add_trace(
                go.Scatter(
                    x=engagement_metrics['category_id'],
                    y=engagement_metrics['avg_likes_per_view'] * 1000,  # Per 1000 views
                    name='Avg. Likes/1000 Views',
                    mode='lines+markers',
                    line=dict(color='#ef553b', width=3),
                    yaxis='y2'
                ),
                secondary_y=True,
            )
            
            # Update layout
            fig_engage.update_layout(
                title='Category Engagement (Likes per 1000 Views)',
                height=500,
                plot_bgcolor='rgba(0,0,0,0.02)',
                margin=dict(l=50, r=50, t=80, b=50),
                xaxis=dict(
                    title='Category',
                    tickangle=45,
                    showline=True,
                    linecolor='lightgray'
                ),
                yaxis=dict(
                    title='Number of Videos',
                    showgrid=False,
                    showline=True,
                    linecolor='lightgray'
                ),
                yaxis2=dict(
                    title='Avg. Likes per 1000 Views',
                    showgrid=False,
                    showline=True,
                    linecolor='lightgray',
                    side='right',
                    overlaying='y'
                ),
                legend=dict(
                    orientation='h',
                    yanchor='bottom',
                    y=1.02,
                    xanchor='right',
                    x=1
                )
            )
            
            st.plotly_chart(fig_engage, use_container_width=True)
            
            # Add a small table with the top categories by engagement
            st.subheader("Top Categories by Engagement")
            
            # Prepare data for display
            display_df = engagement_metrics[['category_id', 'video_count', 'avg_likes_per_view']].copy()
            display_df = display_df.rename(columns={
                'category_id': 'Category',
                'video_count': 'Videos',
                'avg_likes_per_view': 'Avg. Likes/View'
            })
            
            # Format values
            display_df['Avg. Likes/View'] = (display_df['Avg. Likes/View'] * 1000).round(2)  # Per 1000 views
            display_df = display_df.sort_values('Avg. Likes/View', ascending=False)
            
            # Display as a nice table
            st.dataframe(
                display_df,
                column_config={
                    'Videos': st.column_config.NumberColumn(format='%d')
                },
                hide_index=True,
                use_container_width=True
            )

def plot_engagement_metrics(df: pd.DataFrame):
    """Plot engagement metrics (views vs likes/comments)."""
    if df.empty:
        st.warning("No data available for engagement metrics.")
        return
    
    # Check for required columns
    required_cols = ['view_count', 'like_count', 'comment_count', 'title']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        st.error(f"Missing required columns for engagement metrics: {', '.join(missing_cols)}")
        return
    
    # Filter out rows with zero views to avoid division by zero
    df_engagement = df[df['view_count'] > 0].copy()
    
    if df_engagement.empty:
        st.warning("No valid data (all view counts are zero).")
        return
    
    # Calculate engagement metrics
    df_engagement['likes_per_view'] = df_engagement['like_count'] / df_engagement['view_count']
    df_engagement['comments_per_view'] = df_engagement['comment_count'] / df_engagement['view_count']
    
    # Create subplots with a more compact layout
    fig = make_subplots(
        rows=1, 
        cols=2, 
        subplot_titles=(
            'Likes per 1,000 Views', 
            'Comments per 1,000 Views'
        ),
        horizontal_spacing=0.15
    )
    
    # Add scatter plots with better formatting
    hover_template = "<b>%{hovertext}</b><br>" + \
                   "Views: %{x:,}<br>" + \
                   "Value: %{y:.4f}<extra></extra>"
    
    # Likes per view (multiply by 1000 for per 1000 views)
    fig.add_trace(
        go.Scatter(
            x=df_engagement['view_count'],
            y=df_engagement['likes_per_view'] * 1000,  # Show per 1000 views
            mode='markers',
            name='Likes/1000 Views',
            hovertext=df_engagement['title'],
            hoverinfo='text',
            hoverlabel=dict(namelength=0),
            hovertemplate=hover_template,
            marker=dict(
                size=10, 
                opacity=0.7,
                color='#1f77b4',
                line=dict(width=1, color='DarkSlateGrey')
            )
        ),
        row=1, col=1
    )
    
    # Comments per view (multiply by 1000 for per 1000 views)
    fig.add_trace(
        go.Scatter(
            x=df_engagement['view_count'],
            y=df_engagement['comments_per_view'] * 1000,  # Show per 1000 views
            mode='markers',
            name='Comments/1000 Views',
            hovertext=df_engagement['title'],
            hoverinfo='text',
            hoverlabel=dict(namelength=0),
            hovertemplate=hover_template,
            marker=dict(
                size=10, 
                opacity=0.7,
                color='#ff7f0e',
                line=dict(width=1, color='DarkSlateGrey')
            )
        ),
        row=1, col=2
    )
    
    # Update layout with better formatting
    fig.update_layout(
        title=dict(
            text='Engagement Metrics',
            x=0.5,
            xanchor='center',
            font=dict(size=18)
        ),
        showlegend=False,
        height=500,
        margin=dict(l=50, r=50, t=80, b=50),
        plot_bgcolor='rgba(0,0,0,0.02)',
        hoverlabel=dict(
            bgcolor="white",
            font_size=12,
            font_family="Arial"
        )
    )
    
    # Format axes
    xaxis_common = dict(
        type='log',
        gridcolor='lightgray',
        showgrid=True,
        showline=True,
        linecolor='lightgray',
        title_font=dict(size=12),
        tickfont=dict(size=10)
    )
    
    yaxis_common = dict(
        gridcolor='lightgray',
        showgrid=True,
        showline=True,
        linecolor='lightgray',
        title_font=dict(size=12),
        tickfont=dict(size=10),
        tickformat=".2f"
    )
    
    fig.update_xaxes(title_text='View Count (log scale)', row=1, col=1, **xaxis_common)
    fig.update_xaxes(title_text='View Count (log scale)', row=1, col=2, **xaxis_common)
    fig.update_yaxes(title_text='Likes per 1,000 Views', row=1, col=1, **yaxis_common)
    fig.update_yaxes(title_text='Comments per 1,000 Views', row=1, col=2, **yaxis_common)
    
    # Add annotation if data is limited
    if len(df_engagement) < 5:
        fig.add_annotation(
            x=0.5,
            y=1.1,
            xref="paper",
            yref="paper",
            text="ℹ️ Limited data points - consider expanding your date range",
            showarrow=False,
            font=dict(size=10, color="gray")
        )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add some summary statistics
    if not df_engagement.empty:
        avg_likes = df_engagement['likes_per_view'].mean() * 1000
        avg_comments = df_engagement['comments_per_view'].mean() * 1000
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Avg. Likes per 1,000 Views", f"{avg_likes:.2f}")
        with col2:
            st.metric("Avg. Comments per 1,000 Views", f"{avg_comments:.2f}")

def plot_channel_performance(df: pd.DataFrame):
    """Plot top performing channels by views and engagement."""
    if df.empty:
        return
    
    # Ensure like_count column exists for aggregation
    if 'like_count' not in df.columns:
        if 'likes' in df.columns:
            df['like_count'] = df['likes']
        else:
            st.warning("No 'like_count' or 'likes' column available for channel performance analysis.")
            return
    
    # Aggregate by channel
    channel_stats = df.groupby('channel_title').agg({
        'view_count': 'sum',
        'like_count': 'sum',
        'comment_count': 'sum',
        'video_id': 'count'
    }).reset_index()
    
    channel_stats['avg_engagement'] = (channel_stats['like_count'] + channel_stats['comment_count']) / channel_stats['view_count']
    
    # Get top 10 channels by views
    top_channels = channel_stats.nlargest(10, 'view_count')
    
    fig = go.Figure()
    
    # Add bar for views
    fig.add_trace(go.Bar(
        x=top_channels['channel_title'],
        y=top_channels['view_count'],
        name='Total Views',
        marker_color='#1f77b4'
    ))
    
    # Add line for engagement
    fig.add_trace(go.Scatter(
        x=top_channels['channel_title'],
        y=top_channels['avg_engagement'] * 100,  # Convert to percentage
        name='Engagement Rate (%)',
        yaxis='y2',
        line=dict(color='#ff7f0e', width=2),
        mode='lines+markers'
    ))
    
    fig.update_layout(
        title='Top Performing Channels by Views and Engagement',
        xaxis_title='Channel',
        yaxis_title='Total Views',
        yaxis2=dict(
            title='Engagement Rate (%)',
            overlaying='y',
            side='right',
            range=[0, 20]  # Adjust based on your data
        ),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        height=500,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)

def plot_regional_heatmap(df: pd.DataFrame):
    """Plot heatmap of trending videos by region and category."""
    if df.empty:
        return
    
    # Count videos by region and category
    heatmap_data = df.groupby(['region', 'category_id']).size().unstack(fill_value=0)
    
    fig = px.imshow(
        heatmap_data,
        labels=dict(x="Category", y="Region", color="Number of Videos"),
        x=heatmap_data.columns,
        y=heatmap_data.index,
        aspect="auto",
        title="Trending Videos by Region and Category",
        color_continuous_scale='Viridis'
    )
    
    fig.update_xaxes(side="bottom")
    fig.update_layout(
        height=600,
        xaxis_title="Category",
        yaxis_title="Region"
    )
    
    st.plotly_chart(fig, use_container_width=True)

# Main app
def main():
    st.title("📊 YouTube Trending Videos Dashboard")
    
    # Add a brief description
    st.markdown("""
    Explore trending YouTube videos data with interactive visualizations. 
    Use the filters in the sidebar to customize your view.
    """)
    
    # Create sidebar filters
    filters = create_sidebar_filters(df)
    
    # Apply filters to data
    filtered_df = apply_filters(df, filters)
    
    # Display key metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Videos", len(filtered_df))
    with col2:
        st.metric("Unique Channels", filtered_df['channel_title'].nunique())
    with col3:
        st.metric("Total Views", f"{filtered_df['view_count'].sum():,}")
    with col4:
        st.metric("Avg. Engagement", f"{filtered_df['like_ratio'].mean():.2f}%")
    
    # Display visualizations
    st.markdown("---")
    
    # Row 1: Time series and categories
    col1, col2 = st.columns([2, 1])
    
    with col1:
        plot_trending_over_time(filtered_df)
    
    with col2:
        plot_top_categories(filtered_df)
    
    # Row 2: Engagement metrics
    st.markdown("### Engagement Analysis")
    plot_engagement_metrics(filtered_df)
    
    # Row 3: Channel performance and regional heatmap
    st.markdown("### Channel & Regional Analysis")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        plot_channel_performance(filtered_df)
    
    with col2:
        plot_regional_heatmap(filtered_df)
    
    # Add some space at the bottom
    st.markdown("---")
    st.caption("Dashboard created with Streamlit and Plotly | Data from YouTube Trending API")

if __name__ == "__main__":
    main()
