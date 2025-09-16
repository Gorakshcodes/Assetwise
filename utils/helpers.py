"""
Helper utility functions for APM-AI application
Contains common utility functions used across different modules
"""

import re
import hashlib
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional, Union, Tuple
import streamlit as st
import logging

# Configure logging
logger = logging.getLogger(__name__)

def format_currency(amount: float, currency: str = 'USD', decimals: int = 2) -> str:
    """
    Format amount as currency
    
    Args:
        amount: Amount to format
        currency: Currency code (default: USD)
        decimals: Number of decimal places
        
    Returns:
        Formatted currency string
    """
    try:
        if currency == 'USD':
            return f"${amount:,.{decimals}f}"
        elif currency == 'EUR':
            return f"€{amount:,.{decimals}f}"
        else:
            return f"{amount:,.{decimals}f} {currency}"
    except (ValueError, TypeError):
        return "N/A"

def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format value as percentage
    
    Args:
        value: Value to format (0.85 = 85%)
        decimals: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    try:
        return f"{value * 100:.{decimals}f}%"
    except (ValueError, TypeError):
        return "N/A"

def format_duration(hours: float) -> str:
    """
    Format duration in hours to human-readable format
    
    Args:
        hours: Duration in hours
        
    Returns:
        Formatted duration string
    """
    try:
        if hours < 1:
            minutes = int(hours * 60)
            return f"{minutes} min"
        elif hours < 24:
            return f"{hours:.1f} hrs"
        else:
            days = int(hours / 24)
            remaining_hours = int(hours % 24)
            if remaining_hours > 0:
                return f"{days}d {remaining_hours}h"
            else:
                return f"{days} days"
    except (ValueError, TypeError):
        return "N/A"

def format_number(value: Union[int, float], decimals: int = 0, 
                 use_thousands_separator: bool = True) -> str:
    """
    Format number with thousands separator
    
    Args:
        value: Number to format
        decimals: Number of decimal places
        use_thousands_separator: Whether to use thousands separator
        
    Returns:
        Formatted number string
    """
    try:
        if use_thousands_separator:
            return f"{value:,.{decimals}f}"
        else:
            return f"{value:.{decimals}f}"
    except (ValueError, TypeError):
        return "N/A"

def calculate_age_in_years(start_date: Union[datetime, date, str], 
                          end_date: Optional[Union[datetime, date, str]] = None) -> float:
    """
    Calculate age in years between two dates
    
    Args:
        start_date: Start date
        end_date: End date (default: current date)
        
    Returns:
        Age in years
    """
    try:
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        elif isinstance(start_date, datetime):
            start_date = start_date.date()
        
        if end_date is None:
            end_date = datetime.now().date()
        elif isinstance(end_date, str):
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        elif isinstance(end_date, datetime):
            end_date = end_date.date()
        
        delta = end_date - start_date
        return delta.days / 365.25
        
    except (ValueError, TypeError, AttributeError):
        return 0.0

def validate_equipment_tag(tag: str) -> bool:
    """
    Validate equipment tag format
    
    Args:
        tag: Equipment tag to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not tag or not isinstance(tag, str):
        return False
    
    # Basic validation: alphanumeric characters, hyphens, and underscores
    # Length between 3 and 20 characters
    pattern = r'^[A-Za-z0-9\-_]{3,20}$'
    return bool(re.match(pattern, tag.strip()))

def validate_email(email: str) -> bool:
    """
    Validate email address format
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not email or not isinstance(email, str):
        return False
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email.strip()))

def calculate_mtbf(failure_times: List[float]) -> float:
    """
    Calculate Mean Time Between Failures (MTBF)
    
    Args:
        failure_times: List of operating hours between failures
        
    Returns:
        MTBF in hours
    """
    try:
        if not failure_times or len(failure_times) == 0:
            return 0.0
        
        return np.mean(failure_times)
        
    except (ValueError, TypeError):
        return 0.0

def calculate_mttr(repair_times: List[float]) -> float:
    """
    Calculate Mean Time To Repair (MTTR)
    
    Args:
        repair_times: List of repair times in hours
        
    Returns:
        MTTR in hours
    """
    try:
        if not repair_times or len(repair_times) == 0:
            return 0.0
        
        return np.mean(repair_times)
        
    except (ValueError, TypeError):
        return 0.0

def calculate_availability(mtbf: float, mttr: float) -> float:
    """
    Calculate equipment availability
    
    Args:
        mtbf: Mean Time Between Failures (hours)
        mttr: Mean Time To Repair (hours)
        
    Returns:
        Availability as decimal (0.95 = 95%)
    """
    try:
        if mtbf <= 0 or mttr < 0:
            return 0.0
        
        return mtbf / (mtbf + mttr)
        
    except (ValueError, TypeError, ZeroDivisionError):
        return 0.0

def calculate_rpn(severity: int, occurrence: int, detection: int) -> int:
    """
    Calculate Risk Priority Number (RPN) for FMEA
    
    Args:
        severity: Severity rating (1-10)
        occurrence: Occurrence rating (1-10)
        detection: Detection rating (1-10)
        
    Returns:
        RPN value
    """
    try:
        return int(severity * occurrence * detection)
    except (ValueError, TypeError):
        return 0

def calculate_criticality_score(safety: int, environmental: int, 
                              production: int, cost: int,
                              weights: Optional[Dict[str, float]] = None) -> float:
    """
    Calculate weighted criticality score
    
    Args:
        safety: Safety score (1-10)
        environmental: Environmental score (1-10)
        production: Production score (1-10)
        cost: Cost score (1-10)
        weights: Optional weights dict (default: equal weights)
        
    Returns:
        Weighted criticality score
    """
    try:
        if weights is None:
            weights = {'safety': 0.25, 'environmental': 0.25, 'production': 0.25, 'cost': 0.25}
        
        score = (
            safety * weights.get('safety', 0.25) +
            environmental * weights.get('environmental', 0.25) +
            production * weights.get('production', 0.25) +
            cost * weights.get('cost', 0.25)
        )
        
        return min(10.0, max(0.0, score))
        
    except (ValueError, TypeError):
        return 0.0

def categorize_criticality(score: float) -> str:
    """
    Categorize criticality score into High/Medium/Low
    
    Args:
        score: Criticality score (0-10)
        
    Returns:
        Criticality category
    """
    try:
        if score >= 7.0:
            return "High"
        elif score >= 4.0:
            return "Medium"
        else:
            return "Low"
    except (ValueError, TypeError):
        return "Unknown"

def generate_hash(text: str) -> str:
    """
    Generate MD5 hash of text
    
    Args:
        text: Text to hash
        
    Returns:
        MD5 hash string
    """
    try:
        return hashlib.md5(text.encode()).hexdigest()
    except (ValueError, TypeError, AttributeError):
        return ""

def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """
    Safely load JSON string with fallback
    
    Args:
        json_str: JSON string to parse
        default: Default value if parsing fails
        
    Returns:
        Parsed JSON or default value
    """
    try:
        if not json_str or not isinstance(json_str, str):
            return default
        
        return json.loads(json_str)
        
    except (json.JSONDecodeError, ValueError, TypeError):
        return default

def safe_json_dumps(obj: Any, default: str = "{}") -> str:
    """
    Safely dump object to JSON string with fallback
    
    Args:
        obj: Object to serialize
        default: Default JSON string if serialization fails
        
    Returns:
        JSON string or default value
    """
    try:
        return json.dumps(obj, default=str)
    except (TypeError, ValueError):
        return default

def clean_text(text: str, max_length: Optional[int] = None) -> str:
    """
    Clean and normalize text
    
    Args:
        text: Text to clean
        max_length: Maximum length (optional)
        
    Returns:
        Cleaned text
    """
    try:
        if not text or not isinstance(text, str):
            return ""
        
        # Remove extra whitespace and normalize
        cleaned = ' '.join(text.strip().split())
        
        # Truncate if max_length specified
        if max_length and len(cleaned) > max_length:
            cleaned = cleaned[:max_length-3] + "..."
        
        return cleaned
        
    except (ValueError, TypeError, AttributeError):
        return ""

def get_date_range_options() -> Dict[str, Tuple[date, date]]:
    """
    Get common date range options
    
    Returns:
        Dictionary of date range options
    """
    today = datetime.now().date()
    
    return {
        "Last 7 days": (today - timedelta(days=7), today),
        "Last 30 days": (today - timedelta(days=30), today),
        "Last 90 days": (today - timedelta(days=90), today),
        "Last 6 months": (today - timedelta(days=180), today),
        "Last 12 months": (today - timedelta(days=365), today),
        "Year to date": (date(today.year, 1, 1), today),
        "Previous year": (date(today.year-1, 1, 1), date(today.year-1, 12, 31))
    }

def create_download_link(data: bytes, filename: str, 
                        mime_type: str = "application/octet-stream") -> None:
    """
    Create a download button in Streamlit
    
    Args:
        data: Data to download
        filename: Name of the file
        mime_type: MIME type of the file
    """
    st.download_button(
        label=f"📥 Download {filename}",
        data=data,
        file_name=filename,
        mime=mime_type
    )

def display_error_message(error: Exception, context: str = "") -> None:
    """
    Display standardized error message in Streamlit
    
    Args:
        error: Exception object
        context: Additional context information
    """
    error_msg = f"An error occurred"
    if context:
        error_msg += f" while {context}"
    
    error_msg += f": {str(error)}"
    
    st.error(error_msg)
    logger.error(f"Error in {context}: {str(error)}", exc_info=True)

def display_success_message(message: str, details: Optional[str] = None) -> None:
    """
    Display standardized success message in Streamlit
    
    Args:
        message: Success message
        details: Optional additional details
    """
    st.success(message)
    if details:
        st.info(details)

def display_warning_message(message: str, details: Optional[str] = None) -> None:
    """
    Display standardized warning message in Streamlit
    
    Args:
        message: Warning message
        details: Optional additional details
    """
    st.warning(message)
    if details:
        st.caption(details)

def paginate_dataframe(df: pd.DataFrame, page_size: int = 50, 
                      page_key: str = "page") -> pd.DataFrame:
    """
    Paginate a DataFrame in Streamlit
    
    Args:
        df: DataFrame to paginate
        page_size: Number of rows per page
        page_key: Unique key for the page selector
        
    Returns:
        Paginated DataFrame
    """
    if df.empty:
        return df
    
    total_rows = len(df)
    total_pages = (total_rows - 1) // page_size + 1
    
    if total_pages <= 1:
        return df
    
    # Create pagination controls
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        page_number = st.selectbox(
            f"Page (showing {min(page_size, total_rows)} of {total_rows} rows)",
            range(1, total_pages + 1),
            key=page_key
        )
    
    # Calculate start and end indices
    start_idx = (page_number - 1) * page_size
    end_idx = min(start_idx + page_size, total_rows)
    
    return df.iloc[start_idx:end_idx]

def convert_dataframe_to_csv(df: pd.DataFrame) -> str:
    """
    Convert DataFrame to CSV string
    
    Args:
        df: DataFrame to convert
        
    Returns:
        CSV string
    """
    try:
        return df.to_csv(index=False)
    except Exception as e:
        logger.error(f"Error converting DataFrame to CSV: {str(e)}")
        return ""

def filter_dataframe_by_date(df: pd.DataFrame, date_column: str,
                           start_date: date, end_date: date) -> pd.DataFrame:
    """
    Filter DataFrame by date range
    
    Args:
        df: DataFrame to filter
        date_column: Name of the date column
        start_date: Start date for filtering
        end_date: End date for filtering
        
    Returns:
        Filtered DataFrame
    """
    try:
        if date_column not in df.columns:
            return df
        
        # Convert date column to datetime if it's not already
        df[date_column] = pd.to_datetime(df[date_column]).dt.date
        
        # Filter by date range
        mask = (df[date_column] >= start_date) & (df[date_column] <= end_date)
        return df[mask]
        
    except Exception as e:
        logger.error(f"Error filtering DataFrame by date: {str(e)}")
        return df

def create_summary_metrics(data: List[Dict[str, Any]], 
                         metric_configs: List[Dict[str, Any]]) -> None:
    """
    Create summary metrics display in Streamlit
    
    Args:
        data: List of data dictionaries
        metric_configs: List of metric configuration dictionaries
                       Each config should have: 'key', 'label', 'format', 'calculation'
    """
    if not data or not metric_configs:
        return
    
    df = pd.DataFrame(data)
    cols = st.columns(len(metric_configs))
    
    for i, config in enumerate(metric_configs):
        with cols[i]:
            try:
                key = config.get('key')
                label = config.get('label', key)
                format_type = config.get('format', 'number')
                calculation = config.get('calculation', 'sum')
                
                if key not in df.columns:
                    st.metric(label, "N/A")
                    continue
                
                # Calculate value based on configuration
                if calculation == 'sum':
                    value = df[key].sum()
                elif calculation == 'mean':
                    value = df[key].mean()
                elif calculation == 'count':
                    value = df[key].count()
                elif calculation == 'max':
                    value = df[key].max()
                elif calculation == 'min':
                    value = df[key].min()
                else:
                    value = df[key].sum()  # Default to sum
                
                # Format value based on type
                if format_type == 'currency':
                    formatted_value = format_currency(value)
                elif format_type == 'percentage':
                    formatted_value = format_percentage(value)
                elif format_type == 'duration':
                    formatted_value = format_duration(value)
                else:
                    formatted_value = format_number(value)
                
                st.metric(label, formatted_value)
                
            except Exception as e:
                logger.error(f"Error creating metric for {config}: {str(e)}")
                st.metric(config.get('label', 'Metric'), "Error")

def get_color_scale(value: float, min_val: float, max_val: float,
                   color_low: str = "#2E8B57", color_high: str = "#DC143C") -> str:
    """
    Get color for value based on scale
    
    Args:
        value: Value to get color for
        min_val: Minimum value in scale
        max_val: Maximum value in scale
        color_low: Color for low values (hex)
        color_high: Color for high values (hex)
        
    Returns:
        Hex color string
    """
    try:
        if max_val == min_val:
            return color_low
        
        # Normalize value to 0-1 scale
        normalized = (value - min_val) / (max_val - min_val)
        normalized = max(0, min(1, normalized))  # Clamp to 0-1
        
        # Simple linear interpolation between colors
        # This is a basic implementation - could be enhanced with proper color space interpolation
        if normalized < 0.5:
            return color_low
        else:
            return color_high
            
    except (ValueError, TypeError, ZeroDivisionError):
        return color_low

def is_empty_or_none(value: Any) -> bool:
    """
    Check if value is empty or None
    
    Args:
        value: Value to check
        
    Returns:
        True if value is empty/None, False otherwise
    """
    if value is None:
        return True
    
    if isinstance(value, str):
        return len(value.strip()) == 0
    
    if isinstance(value, (list, dict, tuple)):
        return len(value) == 0
    
    if isinstance(value, (int, float)):
        return False
    
    return not bool(value)

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers with fallback
    
    Args:
        numerator: Numerator value
        denominator: Denominator value
        default: Default value if division fails
        
    Returns:
        Division result or default value
    """
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except (ValueError, TypeError, ZeroDivisionError):
        return default

def round_to_significant_figures(value: float, sig_figs: int = 3) -> float:
    """
    Round value to specified number of significant figures
    
    Args:
        value: Value to round
        sig_figs: Number of significant figures
        
    Returns:
        Rounded value
    """
    try:
        if value == 0:
            return 0
        
        return round(value, -int(np.floor(np.log10(abs(value)))) + (sig_figs - 1))
    except (ValueError, TypeError):
        return value

def get_equipment_icon(equipment_type: str) -> str:
    """
    Get appropriate icon for equipment type
    
    Args:
        equipment_type: Type of equipment
        
    Returns:
        Unicode icon string
    """
    icon_mapping = {
        'pump': '⚙️',
        'compressor': '🔧',
        'turbine': '⚡',
        'heat exchanger': '🔥',
        'vessel': '🛢️',
        'valve': '🚰',
        'motor': '⚡',
        'generator': '🔌',
        'tank': '🛢️',
        'pipeline': '🚇',
        'separator': '⚙️',
        'reactor': '⚗️'
    }
    
    equipment_lower = equipment_type.lower()
    
    for key, icon in icon_mapping.items():
        if key in equipment_lower:
            return icon
    
    return '⚙️'  # Default icon

def get_status_color(status: str) -> str:
    """
    Get color for status
    
    Args:
        status: Status string
        
    Returns:
        Hex color string
    """
    status_colors = {
        'active': '#2E8B57',
        'inactive': '#DC143C',
        'maintenance': '#FF8C00',
        'standby': '#4682B4',
        'out of service': '#DC143C',
        'under maintenance': '#FF8C00',
        'operational': '#2E8B57',
        'failed': '#DC143C',
        'warning': '#FF8C00',
        'normal': '#2E8B57',
        'critical': '#DC143C',
        'high': '#DC143C',
        'medium': '#FF8C00',
        'low': '#2E8B57',
        'open': '#FF8C00',
        'closed': '#2E8B57',
        'approved': '#2E8B57',
        'pending': '#FF8C00',
        'rejected': '#DC143C'
    }
    
    return status_colors.get(status.lower(), '#808080')
