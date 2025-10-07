# src/charts.py
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

@dataclass
class FigureInfo:
    title: str
    figure: Any
    file_path: str
    html_path: str  # Store HTML version

def _is_numeric_table(df: pd.DataFrame) -> bool:
    """Check if DataFrame has numeric data worth visualizing"""
    if df is None or df.empty:
        return False
    numeric_cols = df.select_dtypes(include=["number"]).columns
    return len(numeric_cols) >= 1 and len(df) >= 1

def _choose_chart(df: pd.DataFrame) -> str:
    """Auto-detect best chart type based on data structure"""
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    
    if len(numeric_cols) >= 2 and len(df) >= 5:
        return "scatter"
    if len(numeric_cols) >= 1:
        return "bar"
    return "table"

def _make_figure(df: pd.DataFrame, title: str):
    """Generate appropriate Plotly figure from DataFrame"""
    chart_type = _choose_chart(df)
    
    try:
        if chart_type == "scatter":
            nums = df.select_dtypes(include=["number"]).columns.tolist()
            fig = px.scatter(df, x=nums[0], y=nums[1], title=title)
            
        elif chart_type == "bar":
            nums = df.select_dtypes(include=["number"]).columns.tolist()
            cat_cols = [col for col in df.columns if col not in nums]
            
            if cat_cols:
                x_col = cat_cols[0]
            else:
                df = df.reset_index()
                x_col = 'index'
            
            fig = px.bar(df, x=x_col, y=nums[0], title=title)
            
        else:
            numeric_df = df.select_dtypes(include=["number"])
            if len(numeric_df.columns) >= 2:
                corr = numeric_df.corr()
                fig = px.imshow(
                    corr, 
                    text_auto=True, 
                    title=f"{title} (Correlation)",
                    color_continuous_scale='RdBu_r'
                )
            else:
                fig = px.bar(df, x=df.columns[0], y=df.columns[1] if len(df.columns) > 1 else df.columns[0], title=title)
        
        fig.update_layout(
            template="plotly_white",
            height=500,
            showlegend=True
        )
        
        return fig
        
    except Exception as e:
        fig = go.Figure()
        fig.add_annotation(
            text=f"Error generating chart: {str(e)}",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig

def extract_numeric_tables_and_generate_figures(
    ingestion_result, 
    sections: Dict[str, str]
) -> List[FigureInfo]:
    """Extract tables and generate visualizations WITHOUT Kaleido"""
    figures: List[FigureInfo] = []
    os.makedirs("artifacts", exist_ok=True)

    for idx, df in enumerate(ingestion_result.tables):
        if not isinstance(df, pd.DataFrame):
            continue
        
        if not _is_numeric_table(df):
            continue
        
        title = f"Table {idx+1} Visualization"
        fig = _make_figure(df, title)
        
        # Save as HTML (works without Kaleido)
        html_path = os.path.join("artifacts", f"figure_{idx+1}.html")
        fig.write_html(html_path, include_plotlyjs='cdn')
        
        # Use HTML as main file path
        figures.append(FigureInfo(
            title=title, 
            figure=fig, 
            file_path=html_path,
            html_path=html_path
        ))

    return figures
