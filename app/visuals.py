"""Visualization utilities for data analytics."""

from typing import Any, Dict, List

import pandas as pd
import plotly.graph_objects as go


def generate_peak_hours_chart(data: List[Dict[str, Any]]) -> str:
    """Generate peak hours visualization as base64 HTML."""
    if not data:
        return ""
    
    df = pd.DataFrame(data)
    df = df.sort_values('count', ascending=False).head(10)
    
    fig = go.Figure(data=[
        go.Bar(x=df['hour'], y=df['count'], marker_color='#1f77b4')
    ])
    fig.update_layout(
        title='Peak Hours - Trip Count Distribution',
        xaxis_title='Hour of Day',
        yaxis_title='Number of Trips',
        hovermode='x unified',
        height=400,
    )
    
    return fig.to_html(include_plotlyjs='cdn')


def generate_route_utilization_chart(data: List[Dict[str, Any]]) -> str:
    """Generate route utilization visualization."""
    if not data:
        return ""
    
    df = pd.DataFrame(data)
    df = df.sort_values('trips', ascending=False).head(10)
    
    fig = go.Figure(data=[
        go.Bar(x=df['line_id'], y=df['trips'], marker_color='#2ca02c')
    ])
    fig.update_layout(
        title='Route Utilization - Trips per Line',
        xaxis_title='Line ID',
        yaxis_title='Number of Trips',
        hovermode='x unified',
        height=400,
    )
    
    return fig.to_html(include_plotlyjs='cdn')


def generate_top_stops_chart(data: List[Dict[str, Any]]) -> str:
    """Generate top stop usage visualization."""
    if not data:
        return ""

    df = pd.DataFrame(data).head(10)

    fig = go.Figure(data=[
        go.Bar(x=df['stop_id'], y=df['count'], marker_color='#9467bd')
    ])
    fig.update_layout(
        title='Top Stops - Most Used Stops',
        xaxis_title='Stop ID',
        yaxis_title='Trips',
        hovermode='x unified',
        height=400,
    )

    return fig.to_html(include_plotlyjs='cdn')


def generate_daily_volume_chart(data: List[Dict[str, Any]]) -> str:
    """Generate daily volume chart."""
    if not data:
        return ""

    df = pd.DataFrame(data)

    fig = go.Figure(data=[
        go.Scatter(
            x=df['operating_day'],
            y=df['count'],
            mode='lines+markers',
            line=dict(color='#17becf', width=3),
            marker=dict(size=8),
        )
    ])
    fig.update_layout(
        title='Daily Volume - Trips by Operating Day',
        xaxis_title='Operating Day',
        yaxis_title='Trips',
        height=360,
    )

    return fig.to_html(include_plotlyjs='cdn')


def generate_duration_distribution_chart(data: List[Dict[str, Any]]) -> str:
    """Generate trip duration distribution chart."""
    if not data:
        return ""

    df = pd.DataFrame(data)
    df['bucket_label'] = df.apply(
        lambda row: f"{int(row['bucket_start_seconds'] // 60)}-{int(row['bucket_end_seconds'] // 60)} min",
        axis=1,
    )

    fig = go.Figure(data=[
        go.Bar(x=df['bucket_label'], y=df['count'], marker_color='#8c564b')
    ])
    fig.update_layout(
        title='Trip Duration Distribution',
        xaxis_title='Duration Bucket',
        yaxis_title='Trips',
        height=400,
    )

    return fig.to_html(include_plotlyjs='cdn')


def generate_quality_metrics_chart(stats: Dict[str, Any]) -> str:
    """Generate data quality metrics visualization."""
    
    total = stats.get('total_records', 1)
    clean = stats.get('clean_records', 0)
    rejected = stats.get('rejected_records', 0)
    
    labels = ['Clean Records', 'Rejected Records']
    values = [clean, rejected]
    colors = ['#2ca02c', '#d62728']
    
    fig = go.Figure(data=[go.Pie(labels=labels, values=values, marker=dict(colors=colors))])
    fig.update_layout(
        title='Data Quality: Clean vs Rejected Records',
        height=400,
    )
    
    return fig.to_html(include_plotlyjs='cdn')


def generate_error_distribution_chart(stats: Dict[str, Any]) -> str:
    """Generate error distribution chart."""
    
    error_counts = stats.get('error_counts', {})
    errors = {k: v for k, v in error_counts.items() if v > 0}
    
    if not errors:
        return "<p>No errors detected</p>"
    
    df = pd.DataFrame(list(errors.items()), columns=['Error Type', 'Count'])
    df = df.sort_values('Count', ascending=True)
    
    fig = go.Figure(data=[
        go.Bar(y=df['Error Type'], x=df['Count'], orientation='h', marker_color='#ff7f0e')
    ])
    fig.update_layout(
        title='Error Distribution Breakdown',
        xaxis_title='Count',
        yaxis_title='Error Type',
        height=300,
    )
    
    return fig.to_html(include_plotlyjs='cdn')


def generate_dashboard_html(stats: Dict[str, Any], peak_hours: List[Dict[str, Any]], 
                           route_util: List[Dict[str, Any]],
                           top_stops: List[Dict[str, Any]],
                           daily_volume: List[Dict[str, Any]],
                           duration_distribution: List[Dict[str, Any]]) -> str:
    """Generate complete analytics dashboard HTML."""
    
    quality_chart = generate_quality_metrics_chart(stats)
    error_chart = generate_error_distribution_chart(stats)
    peak_chart = generate_peak_hours_chart(peak_hours)
    route_chart = generate_route_utilization_chart(route_util)
    stop_chart = generate_top_stops_chart(top_stops)
    daily_chart = generate_daily_volume_chart(daily_volume)
    duration_chart = generate_duration_distribution_chart(duration_distribution)
    
    total = stats.get('total_records', 0)
    clean = stats.get('clean_records', 0)
    rejected = stats.get('rejected_records', 0)
    clean_pct = (clean / total * 100) if total > 0 else 0
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Public Transport Analytics Dashboard</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                margin: 0;
                padding: 20px;
                background: #f5f5f5;
            }}
            .container {{
                max-width: 1400px;
                margin: 0 auto;
                background: white;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                padding: 20px;
            }}
            h1 {{
                color: #333;
                margin-top: 0;
            }}
            .metrics {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 15px;
                margin-bottom: 30px;
            }}
            .metric {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 20px;
                border-radius: 6px;
                text-align: center;
            }}
            .metric.success {{
                background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            }}
            .metric.danger {{
                background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
            }}
            .metric-value {{
                font-size: 32px;
                font-weight: bold;
                margin: 10px 0;
            }}
            .metric-label {{
                font-size: 14px;
                opacity: 0.9;
            }}
            .charts {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
                gap: 20px;
                margin-top: 30px;
            }}
            .chart {{
                background: white;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 15px;
            }}
            .full-width {{
                grid-column: 1 / -1;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📊 Public Transport Data Analytics Dashboard</h1>
            
            <div class="metrics">
                <div class="metric">
                    <div class="metric-label">Total Records</div>
                    <div class="metric-value">{total}</div>
                </div>
                <div class="metric success">
                    <div class="metric-label">Clean Records</div>
                    <div class="metric-value">{clean} ({clean_pct:.1f}%)</div>
                </div>
                <div class="metric danger">
                    <div class="metric-label">Rejected Records</div>
                    <div class="metric-value">{rejected}</div>
                </div>
            </div>
            
            <div class="charts">
                <div class="chart">
                    {quality_chart}
                </div>
                <div class="chart">
                    {error_chart}
                </div>
                <div class="chart full-width">
                    {peak_chart}
                </div>
                <div class="chart full-width">
                    {route_chart}
                </div>
                <div class="chart">
                    {stop_chart}
                </div>
                <div class="chart">
                    {daily_chart}
                </div>
                <div class="chart full-width">
                    {duration_chart}
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html
