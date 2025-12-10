#!/usr/bin/env python3
"""
Strava Activity Summary Script
Analyzes activities from the past year and calculates key metrics.
"""

import csv
from datetime import datetime, timedelta
from collections import defaultdict
import sys

try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.patches import Rectangle, FancyBboxPatch
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("Warning: matplotlib not found. Install with: pip install matplotlib")

def parse_strava_date(date_str):
    """Parse Strava date format: 'Sep 7, 2024, 5:58:05 AM'"""
    try:
        # Remove the time part and parse the date
        # Format: "Sep 7, 2024, 5:58:05 AM" -> "Sep 7, 2024"
        date_part = date_str.split(',')[0] + ',' + date_str.split(',')[1]
        return datetime.strptime(date_part.strip(), "%b %d, %Y")
    except Exception as e:
        return None

def safe_float(value):
    """Safely convert a value to float, returning 0 if conversion fails."""
    try:
        if value == '' or value is None:
            return 0.0
        # Handle comma-separated numbers (e.g., "5,600")
        value_str = str(value).replace(',', '')
        return float(value_str)
    except (ValueError, TypeError):
        return 0.0

def create_summary_image(one_year_ago, last_date, total_activities, 
                        total_active_days, total_hours, total_minutes, 
                        total_secs, year_activities,
                        sorted_months, month_labels, month_activity_counts, month_hour_counts):
    """Create a Strava-inspired summary image."""
    # Strava colors
    STRAVA_ORANGE = '#FC4C02'
    STRAVA_BLACK = '#000000'
    STRAVA_DARK_GRAY = '#1A1A1A'
    STRAVA_LIGHT_GRAY = '#2A2A2A'
    WHITE = '#FFFFFF'
    
    # Create figure with black background
    fig = plt.figure(figsize=(12, 16), facecolor=STRAVA_BLACK)
    
    # Main axes for text and boxes
    ax = fig.add_subplot(111, facecolor=STRAVA_BLACK)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 18)
    ax.axis('off')
    
    # Use a better font - try Arial, fallback to DejaVu Sans
    # Check available fonts
    import matplotlib.font_manager as fm
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    if 'Arial' in available_fonts:
        font_family = 'Arial'
    elif 'DejaVu Sans' in available_fonts:
        font_family = 'DejaVu Sans'
    else:
        font_family = 'sans-serif'
    
    # Title
    title_y = 17.5
    ax.text(5, title_y, 'YEAR IN REVIEW', 
            fontsize=52, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='top', fontfamily=font_family)
    
    # Metrics section - better spacing
    metrics_y_start = 12.5
    
    # Metric boxes
    box_width = 2.8
    box_height = 3.5
    box_spacing = 0.4
    box_y = metrics_y_start
    
    # Calculate positions for 3 boxes
    total_width = 3 * box_width + 2 * box_spacing
    start_x = (10 - total_width) / 2
    
    metrics = [
        {
            'value': f"{total_activities:,}",
            'label': 'ACTIVITIES',
            'subtitle': 'Total workouts'
        },
        {
            'value': f"{total_active_days:,}",
            'label': 'ACTIVE DAYS',
            'subtitle': 'Days with activity'
        },
        {
            'value': f"{total_hours:,}h {total_minutes}m",
            'label': 'TOTAL TIME',
            'subtitle': 'Time exercising'
        }
    ]
    
    for i, metric in enumerate(metrics):
        x = start_x + i * (box_width + box_spacing)
        
        # Draw box with rounded corners
        box = FancyBboxPatch((x, box_y), box_width, box_height,
                            boxstyle="round,pad=0.1", 
                            linewidth=2, edgecolor=STRAVA_ORANGE,
                            facecolor=STRAVA_DARK_GRAY, transform=ax.transData)
        ax.add_patch(box)
        
        # Value
        ax.text(x + box_width/2, box_y + box_height - 0.8, metric['value'],
                fontsize=32, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='top', fontfamily=font_family)
        
        # Label
        ax.text(x + box_width/2, box_y + box_height - 2.2, metric['label'],
                fontsize=14, fontweight='bold', color=WHITE,
                ha='center', va='top', fontfamily=font_family)
        
        # Subtitle
        ax.text(x + box_width/2, box_y + 0.3, metric['subtitle'],
                fontsize=11, color=WHITE, ha='center', va='bottom',
                fontfamily=font_family, alpha=0.6)
    
    # Calculate total time in days
    # Convert hours, minutes, seconds to total seconds
    total_seconds_calc = total_hours * 3600 + total_minutes * 60 + total_secs
    total_days_exercising = total_seconds_calc / (24 * 3600)  # Convert seconds to days
    
    # Display time statistics below key metrics - moved higher
    time_stats_y = 11.0
    stats_box_width = 6
    stats_box_height = 1.5
    stats_box_x = (10 - stats_box_width) / 2
    
    # Draw box for time statistics
    stats_box = FancyBboxPatch((stats_box_x, time_stats_y - stats_box_height), 
                              stats_box_width, stats_box_height,
                              boxstyle="round,pad=0.1", 
                              linewidth=2, edgecolor=STRAVA_ORANGE,
                              facecolor=STRAVA_DARK_GRAY, transform=ax.transData)
    ax.add_patch(stats_box)
    
    # Title for the stats box
    ax.text(5, time_stats_y - 0.3, 'TIME INVESTED',
            fontsize=16, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='top', fontfamily=font_family)
    
    # Total days
    days_text = f"{total_days_exercising:.2f} days"
    ax.text(5, time_stats_y - 1.0, days_text,
            fontsize=20, fontweight='bold', color=WHITE,
            ha='center', va='center', fontfamily=font_family)
    
    # Monthly activities and hours line graph with dual y-axis
    graph_y_start = 7.5
    ax.text(5, graph_y_start + 0.2, 'MONTHLY ACTIVITIES & HOURS',
            fontsize=22, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='top', fontfamily=font_family)
    
    # Create a subplot for the line graph with dual y-axis
    graph_ax = fig.add_axes([0.1, 0.12, 0.8, 0.28])  # [left, bottom, width, height] - adjusted for new content
    graph_ax.set_facecolor(STRAVA_DARK_GRAY)
    graph_ax.spines['bottom'].set_color(STRAVA_ORANGE)
    graph_ax.spines['top'].set_color(STRAVA_DARK_GRAY)
    graph_ax.spines['right'].set_color(STRAVA_ORANGE)
    graph_ax.spines['left'].set_color(STRAVA_ORANGE)
    graph_ax.tick_params(colors=WHITE, labelsize=10)
    graph_ax.set_facecolor(STRAVA_DARK_GRAY)
    graph_ax.grid(True, color=STRAVA_LIGHT_GRAY, alpha=0.3, linestyle='--')
    
    # Plot the line graphs with dual y-axis
    if len(month_labels) > 0:
        x_positions = range(len(month_labels))
        
        # Left y-axis for activities
        ax1 = graph_ax
        line1 = ax1.plot(x_positions, month_activity_counts, 
                        color=STRAVA_ORANGE, linewidth=3, marker='o', 
                        markersize=8, markerfacecolor=STRAVA_ORANGE,
                        markeredgecolor=STRAVA_BLACK, markeredgewidth=1.5,
                        label='Activities')
        ax1.set_ylabel('Number of Activities', color=STRAVA_ORANGE, fontsize=12, 
                       fontweight='bold', fontfamily=font_family)
        ax1.tick_params(axis='y', labelcolor=STRAVA_ORANGE)
        
        # Right y-axis for hours
        ax2 = ax1.twinx()
        line2 = ax2.plot(x_positions, month_hour_counts, 
                        color='#FFA500', linewidth=3, marker='s', 
                        markersize=8, markerfacecolor='#FFA500',
                        markeredgecolor=STRAVA_BLACK, markeredgewidth=1.5,
                        label='Hours', linestyle='--')
        ax2.set_ylabel('Hours', color='#FFA500', fontsize=12, 
                      fontweight='bold', fontfamily=font_family)
        ax2.tick_params(axis='y', labelcolor='#FFA500')
        ax2.spines['right'].set_color('#FFA500')
        
        # Set x-axis labels
        ax1.set_xticks(x_positions)
        ax1.set_xticklabels(month_labels, rotation=45, ha='right', fontfamily=font_family, color=WHITE)
        ax1.set_xlabel('Month', color=WHITE, fontsize=12, 
                      fontweight='bold', fontfamily=font_family)
        
        # Add legend
        lines = line1 + line2
        labels = [l.get_label() for l in lines]
        from matplotlib import font_manager
        legend_font = font_manager.FontProperties(family=font_family)
        ax1.legend(lines, labels, loc='upper left', frameon=True, 
                  facecolor=STRAVA_DARK_GRAY, edgecolor=STRAVA_ORANGE,
                  labelcolor=WHITE, prop=legend_font)
    
    # Footer
    ax.text(5, 0.5, 'Generated from Strava data',
            fontsize=10, color=WHITE, ha='center', va='bottom',
            fontfamily=font_family, alpha=0.5)
    
    # Save image
    output_file = 'strava_year_summary.png'
    plt.savefig(output_file, facecolor=STRAVA_BLACK, dpi=300, 
                bbox_inches='tight', pad_inches=0.5)
    print(f"\nSummary image saved as: {output_file}")
    plt.close()

def create_busiest_month_image(month_label, total_activities, total_active_days,
                              total_hours, total_minutes, total_secs, month_activities):
    """Create a Strava-inspired image for the busiest month."""
    # Strava colors
    STRAVA_ORANGE = '#FC4C02'
    STRAVA_BLACK = '#000000'
    STRAVA_DARK_GRAY = '#1A1A1A'
    STRAVA_LIGHT_GRAY = '#2A2A2A'
    WHITE = '#FFFFFF'
    
    # Create figure with black background
    fig = plt.figure(figsize=(12, 18), facecolor=STRAVA_BLACK)
    
    # Main axes for text and boxes
    ax = fig.add_subplot(111, facecolor=STRAVA_BLACK)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 20)
    ax.axis('off')
    
    # Use a better font
    import matplotlib.font_manager as fm
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    if 'Arial' in available_fonts:
        font_family = 'Arial'
    elif 'DejaVu Sans' in available_fonts:
        font_family = 'DejaVu Sans'
    else:
        font_family = 'sans-serif'
    
    # Title
    title_y = 19
    ax.text(5, title_y, 'BUSIEST MONTH IN REVIEW', 
            fontsize=48, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='top', fontfamily=font_family)
    
    # Month label
    ax.text(5, 17.5, month_label,
            fontsize=24, color=WHITE, ha='center', va='top',
            fontfamily=font_family, fontweight='bold')
    
    # Metrics section
    metrics_y_start = 14
    
    # Metric boxes
    box_width = 2.8
    box_height = 3.5
    box_spacing = 0.4
    box_y = metrics_y_start
    
    # Calculate positions for 3 boxes
    total_width = 3 * box_width + 2 * box_spacing
    start_x = (10 - total_width) / 2
    
    metrics = [
        {
            'value': f"{total_activities:,}",
            'label': 'ACTIVITIES',
            'subtitle': 'Total workouts'
        },
        {
            'value': f"{total_active_days:,}",
            'label': 'ACTIVE DAYS',
            'subtitle': 'Days with activity'
        },
        {
            'value': f"{total_hours:,}h {total_minutes}m",
            'label': 'TOTAL TIME',
            'subtitle': 'Time exercising'
        }
    ]
    
    for i, metric in enumerate(metrics):
        x = start_x + i * (box_width + box_spacing)
        
        # Draw box with rounded corners
        box = FancyBboxPatch((x, box_y), box_width, box_height,
                            boxstyle="round,pad=0.1", 
                            linewidth=2, edgecolor=STRAVA_ORANGE,
                            facecolor=STRAVA_DARK_GRAY, transform=ax.transData)
        ax.add_patch(box)
        
        # Value
        ax.text(x + box_width/2, box_y + box_height - 0.8, metric['value'],
                fontsize=32, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='top', fontfamily=font_family)
        
        # Label
        ax.text(x + box_width/2, box_y + box_height - 2.2, metric['label'],
                fontsize=14, fontweight='bold', color=WHITE,
                ha='center', va='top', fontfamily=font_family)
        
        # Subtitle
        ax.text(x + box_width/2, box_y + 0.3, metric['subtitle'],
                fontsize=11, color=WHITE, ha='center', va='bottom',
                fontfamily=font_family, alpha=0.6)
    
    # Activity breakdown
    activity_types = defaultdict(int)
    activity_type_hours = defaultdict(float)
    
    for act in month_activities:
        activity_type = act['activity_type']
        activity_types[activity_type] += 1
        activity_type_hours[activity_type] += act['elapsed_time'] / 3600.0
    
    if activity_types:
        breakdown_y = 11  # Moved up by 2 units
        ax.text(5, breakdown_y + 1.5, 'ACTIVITY BREAKDOWN',
                fontsize=22, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='top', fontfamily=font_family)
        
        # Sort by count
        sorted_types = sorted(activity_types.items(), key=lambda x: x[1], reverse=True)
        max_count = sorted_types[0][1] if sorted_types else 1
        max_hours = max(activity_type_hours.values()) if activity_type_hours else 1
        
        # Show all activity types
        bar_height = 0.4
        bar_spacing = 0.15
        bar_y_start = breakdown_y
        
        for idx, (activity_type, count) in enumerate(sorted_types):
            y_pos = bar_y_start - idx * (bar_height + bar_spacing)
            percentage = (count / total_activities) * 100
            hours = activity_type_hours[activity_type]
            
            # Bar background for activities
            bar_bg = Rectangle((0.5, y_pos - bar_height/2), 4, bar_height,
                             facecolor=STRAVA_LIGHT_GRAY, edgecolor=None,
                             transform=ax.transData)
            ax.add_patch(bar_bg)
            
            # Bar fill for activities
            bar_width = (count / max_count) * 4
            bar_fill = Rectangle((0.5, y_pos - bar_height/2), bar_width, bar_height,
                               facecolor=STRAVA_ORANGE, edgecolor=None,
                               transform=ax.transData, alpha=0.9)
            ax.add_patch(bar_fill)
            
            # Activity type name
            ax.text(0.4, y_pos, activity_type,
                   fontsize=11, color=WHITE, ha='right', va='center',
                   fontfamily=font_family, fontweight='bold')
            
            # Count
            ax.text(4.6, y_pos, f"{count} ({percentage:.1f}%)",
                   fontsize=10, color=WHITE, ha='left', va='center',
                   fontfamily=font_family)
            
            # Hours bar
            hours_bar_bg = Rectangle((5.5, y_pos - bar_height/2), 4, bar_height,
                                    facecolor=STRAVA_LIGHT_GRAY, edgecolor=None,
                                    transform=ax.transData)
            ax.add_patch(hours_bar_bg)
            
            hours_bar_width = (hours / max_hours) * 4 if max_hours > 0 else 0
            hours_bar_fill = Rectangle((5.5, y_pos - bar_height/2), hours_bar_width, bar_height,
                                      facecolor='#FFA500', edgecolor=None,
                                      transform=ax.transData, alpha=0.9)
            ax.add_patch(hours_bar_fill)
            
            # Hours value
            ax.text(9.6, y_pos, f"{hours:.1f}h",
                   fontsize=10, color=WHITE, ha='right', va='center',
                   fontfamily=font_family, fontweight='bold')
        
        # Column headers
        ax.text(2.5, breakdown_y + 0.8, 'Activities',
                fontsize=12, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='bottom', fontfamily=font_family)
        ax.text(7.5, breakdown_y + 0.8, 'Hours',
                fontsize=12, fontweight='bold', color='#FFA500',
                ha='center', va='bottom', fontfamily=font_family)
    
    # Footer
    ax.text(5, 0.5, 'Generated from Strava data',
            fontsize=10, color=WHITE, ha='center', va='bottom',
            fontfamily=font_family, alpha=0.5)
    
    # Save image
    output_file = 'strava_busiest_month.png'
    plt.savefig(output_file, facecolor=STRAVA_BLACK, dpi=300, 
                bbox_inches='tight', pad_inches=0.5)
    print(f"Busiest month image saved as: {output_file}")
    plt.close()

def create_runs_image(total_distance, total_hours, total_minutes, total_secs,
                     sorted_months, month_labels, month_distances, month_paces, total_runs, run_activities):
    """Create a Strava-inspired image focused on runs."""
    # Strava colors
    STRAVA_ORANGE = '#FC4C02'
    STRAVA_BLACK = '#000000'
    STRAVA_DARK_GRAY = '#1A1A1A'
    STRAVA_LIGHT_GRAY = '#2A2A2A'
    WHITE = '#FFFFFF'
    
    # Create figure with black background
    fig = plt.figure(figsize=(12, 16), facecolor=STRAVA_BLACK)
    
    # Main axes for text and boxes
    ax = fig.add_subplot(111, facecolor=STRAVA_BLACK)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 18)
    ax.axis('off')
    
    # Use a better font
    import matplotlib.font_manager as fm
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    if 'Arial' in available_fonts:
        font_family = 'Arial'
    elif 'DejaVu Sans' in available_fonts:
        font_family = 'DejaVu Sans'
    else:
        font_family = 'sans-serif'
    
    # Title
    title_y = 17.5
    ax.text(5, title_y, 'RUNS IN REVIEW', 
            fontsize=52, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='top', fontfamily=font_family)
    
    # Metrics section
    metrics_y_start = 12.5
    
    # Metric boxes - 2 boxes for distance and time
    box_width = 3.5
    box_height = 3.5
    box_spacing = 0.5
    box_y = metrics_y_start
    
    # Calculate positions for 2 boxes
    total_width = 2 * box_width + box_spacing
    start_x = (10 - total_width) / 2
    
    metrics = [
        {
            'value': f"{total_distance:.1f} km",
            'label': 'TOTAL DISTANCE',
            'subtitle': 'Distance run'
        },
        {
            'value': f"{total_hours:,}h {total_minutes}m",
            'label': 'TOTAL TIME',
            'subtitle': 'Time running'
        }
    ]
    
    for i, metric in enumerate(metrics):
        x = start_x + i * (box_width + box_spacing)
        
        # Draw box with rounded corners
        box = FancyBboxPatch((x, box_y), box_width, box_height,
                            boxstyle="round,pad=0.1", 
                            linewidth=2, edgecolor=STRAVA_ORANGE,
                            facecolor=STRAVA_DARK_GRAY, transform=ax.transData)
        ax.add_patch(box)
        
        # Value
        ax.text(x + box_width/2, box_y + box_height - 0.8, metric['value'],
                fontsize=32, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='top', fontfamily=font_family)
        
        # Label
        ax.text(x + box_width/2, box_y + box_height - 2.2, metric['label'],
                fontsize=14, fontweight='bold', color=WHITE,
                ha='center', va='top', fontfamily=font_family)
        
        # Subtitle
        ax.text(x + box_width/2, box_y + 0.3, metric['subtitle'],
                fontsize=11, color=WHITE, ha='center', va='bottom',
                fontfamily=font_family, alpha=0.6)
    
    # Calculate month with most runs and its total distance
    monthly_run_counts = defaultdict(int)
    monthly_run_distances_for_best = defaultdict(float)
    for act in run_activities:
        month_key = act['date'].replace(day=1)
        monthly_run_counts[month_key] += 1
        monthly_run_distances_for_best[month_key] += act['distance'] / 1000.0  # Convert to km
    
    most_runs_month = None
    most_runs_count = 0
    most_runs_month_label = ""
    most_runs_distance = 0.0
    if monthly_run_counts:
        most_runs_month = max(monthly_run_counts.items(), key=lambda x: x[1])[0]
        most_runs_count = monthly_run_counts[most_runs_month]
        most_runs_month_label = most_runs_month.strftime('%b %Y')
        most_runs_distance = monthly_run_distances_for_best[most_runs_month]
    
    # Stats boxes - 2 boxes matching width of metrics above
    stats_y = 12.0  # Same level as before
    stats_box_width = 3.5  # Same as metrics boxes above
    stats_box_height = 1.5
    stats_box_spacing = 0.5  # Same as metrics boxes above
    
    # Calculate positions for 2 boxes to match metrics above
    total_stats_width = 2 * stats_box_width + stats_box_spacing
    stats_start_x = (10 - total_stats_width) / 2
    
    # Total runs box
    runs_box_x = stats_start_x
    runs_stat_box = FancyBboxPatch((runs_box_x, stats_y - stats_box_height), 
                                   stats_box_width, stats_box_height,
                                   boxstyle="round,pad=0.1", 
                                   linewidth=2, edgecolor=STRAVA_ORANGE,
                                   facecolor=STRAVA_DARK_GRAY, transform=ax.transData)
    ax.add_patch(runs_stat_box)
    
    ax.text(runs_box_x + stats_box_width/2, stats_y - 0.5, f"{total_runs:,}",
            fontsize=24, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='center', fontfamily=font_family)
    ax.text(runs_box_x + stats_box_width/2, stats_y - 1.2, 'TOTAL RUNS',
            fontsize=12, fontweight='bold', color=WHITE,
            ha='center', va='center', fontfamily=font_family)
    
    # Most runs month box
    if most_runs_month:
        most_runs_box_x = stats_start_x + stats_box_width + stats_box_spacing
        most_runs_box = FancyBboxPatch((most_runs_box_x, stats_y - stats_box_height), 
                                       stats_box_width, stats_box_height,
                                       boxstyle="round,pad=0.1", 
                                       linewidth=2, edgecolor=STRAVA_ORANGE,
                                       facecolor=STRAVA_DARK_GRAY, transform=ax.transData)
        ax.add_patch(most_runs_box)
        
        ax.text(most_runs_box_x + stats_box_width/2, stats_y - 0.3, f"{most_runs_count} runs",
                fontsize=22, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='center', fontfamily=font_family)
        ax.text(most_runs_box_x + stats_box_width/2, stats_y - 0.8, f"{most_runs_distance:.1f} km",
                fontsize=16, fontweight='bold', color=STRAVA_ORANGE,
                ha='center', va='center', fontfamily=font_family)
        ax.text(most_runs_box_x + stats_box_width/2, stats_y - 1.3, f'BEST MONTH\n{most_runs_month_label}',
                fontsize=10, fontweight='bold', color=WHITE,
                ha='center', va='center', fontfamily=font_family)
    
    # Monthly distance line graph - moved up by 1 unit
    graph_y_start = 9.0  # Moved up by 1 unit from 8.0
    ax.text(5, graph_y_start + 0.2, 'MONTHLY DISTANCE',
            fontsize=22, fontweight='bold', color=STRAVA_ORANGE,
            ha='center', va='top', fontfamily=font_family)
    
    # Create a subplot for the line graph - moved up by 2 units
    graph_ax = fig.add_axes([0.1, 0.20, 0.8, 0.25])  # Moved up (0.15 + 0.05 = 0.20)
    graph_ax.set_facecolor(STRAVA_DARK_GRAY)
    graph_ax.spines['bottom'].set_color(STRAVA_ORANGE)
    graph_ax.spines['top'].set_color(STRAVA_DARK_GRAY)
    graph_ax.spines['right'].set_color(STRAVA_DARK_GRAY)
    graph_ax.spines['left'].set_color(STRAVA_ORANGE)
    graph_ax.tick_params(colors=WHITE, labelsize=10)
    graph_ax.set_facecolor(STRAVA_DARK_GRAY)
    graph_ax.grid(True, color=STRAVA_LIGHT_GRAY, alpha=0.3, linestyle='--')
    
    # Plot the line graph with dual y-axis
    if len(month_labels) > 0:
        x_positions = range(len(month_labels))
        
        # Left y-axis for distance
        ax1 = graph_ax
        line1 = ax1.plot(x_positions, month_distances, 
                        color=STRAVA_ORANGE, linewidth=3, marker='o', 
                        markersize=8, markerfacecolor=STRAVA_ORANGE,
                        markeredgecolor=STRAVA_BLACK, markeredgewidth=1.5,
                        label='Distance')
        ax1.set_ylabel('Distance (km)', color=STRAVA_ORANGE, fontsize=12, 
                       fontweight='bold', fontfamily=font_family)
        ax1.tick_params(axis='y', labelcolor=STRAVA_ORANGE)
        
        # Right y-axis for pace
        ax2 = ax1.twinx()
        line2 = ax2.plot(x_positions, month_paces, 
                        color='#FFA500', linewidth=3, marker='s', 
                        markersize=8, markerfacecolor='#FFA500',
                        markeredgecolor=STRAVA_BLACK, markeredgewidth=1.5,
                        label='Pace', linestyle='--')
        ax2.set_ylabel('Pace (min/km)', color='#FFA500', fontsize=12, 
                      fontweight='bold', fontfamily=font_family)
        ax2.tick_params(axis='y', labelcolor='#FFA500')
        ax2.spines['right'].set_color('#FFA500')
        
        # Set x-axis labels
        ax1.set_xticks(x_positions)
        ax1.set_xticklabels(month_labels, rotation=45, ha='right', fontfamily=font_family, color=WHITE)
        ax1.set_xlabel('Month', color=WHITE, fontsize=12, 
                      fontweight='bold', fontfamily=font_family)
        
        # Add legend
        lines = line1 + line2
        labels = [l.get_label() for l in lines]
        from matplotlib import font_manager
        legend_font = font_manager.FontProperties(family=font_family)
        ax1.legend(lines, labels, loc='upper left', frameon=True, 
                  facecolor=STRAVA_DARK_GRAY, edgecolor=STRAVA_ORANGE,
                  labelcolor=WHITE, prop=legend_font)
        
    
    # Footer
    ax.text(5, 0.5, 'Generated from Strava data',
            fontsize=10, color=WHITE, ha='center', va='bottom',
            fontfamily=font_family, alpha=0.5)
    
    # Save image
    output_file = 'strava_runs_summary.png'
    plt.savefig(output_file, facecolor=STRAVA_BLACK, dpi=300, 
                bbox_inches='tight', pad_inches=0.5)
    print(f"Runs summary image saved as: {output_file}")
    plt.close()

def main():
    print("Loading activities.csv...")
    
    # Read the CSV file
    try:
        with open('activities.csv', 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            headers = next(reader)  # Read header row
            
            # Find column indices
            date_col_idx = None
            elapsed_time_col_idx = None
            activity_type_col_idx = None
            distance_col_idx = None
            avg_speed_col_idx = None
            
            for i, header in enumerate(headers):
                if header == 'Activity Date':
                    date_col_idx = i
                elif header == 'Elapsed Time':
                    # There are two "Elapsed Time" columns, use the second one (index 14)
                    if elapsed_time_col_idx is None:
                        elapsed_time_col_idx = i
                    elif i == 14:  # Prefer the second one at index 14
                        elapsed_time_col_idx = i
                elif header == 'Activity Type':
                    activity_type_col_idx = i
                elif header == 'Distance':
                    # There are two "Distance" columns, use the second one (index 17)
                    if distance_col_idx is None:
                        distance_col_idx = i
                    elif i == 17:  # Prefer the second one at index 17
                        distance_col_idx = i
                elif header == 'Average Speed':
                    avg_speed_col_idx = i
            
            if date_col_idx is None:
                print("Error: Could not find 'Activity Date' column!")
                sys.exit(1)
            
            if elapsed_time_col_idx is None:
                print("Warning: Could not find 'Elapsed Time' column, will use index 14")
                elapsed_time_col_idx = 14 if len(headers) > 14 else None
            
            # Read all data rows
            activities = []
            for row in reader:
                if len(row) <= date_col_idx:
                    continue
                
                date_str = row[date_col_idx]
                parsed_date = parse_strava_date(date_str)
                
                if parsed_date is None:
                    continue
                
                # Get elapsed time
                elapsed_time = 0.0
                if elapsed_time_col_idx and len(row) > elapsed_time_col_idx:
                    elapsed_time = safe_float(row[elapsed_time_col_idx])
                
                # Get activity type
                activity_type = ""
                if activity_type_col_idx and len(row) > activity_type_col_idx:
                    activity_type = row[activity_type_col_idx]
                
                # Get distance (in meters)
                distance = 0.0
                if distance_col_idx and len(row) > distance_col_idx:
                    distance = safe_float(row[distance_col_idx])
                
                # Get average speed (in m/s)
                avg_speed = 0.0
                if avg_speed_col_idx and len(row) > avg_speed_col_idx:
                    avg_speed = safe_float(row[avg_speed_col_idx])
                
                activities.append({
                    'date': parsed_date,
                    'elapsed_time': elapsed_time,
                    'activity_type': activity_type,
                    'distance': distance,
                    'avg_speed': avg_speed
                })
    
    except FileNotFoundError:
        print("Error: activities.csv not found!")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    
    print(f"Total rows loaded: {len(activities)}")
    
    if len(activities) == 0:
        print("Error: No valid activities found!")
        sys.exit(1)
    
    # Find the last date in the file
    last_date = max(act['date'] for act in activities)
    print(f"\nLast activity date: {last_date.strftime('%b %d, %Y')}")
    
    # Calculate one year before the last date
    one_year_ago = last_date - timedelta(days=365)
    print(f"Analyzing activities from: {one_year_ago.strftime('%b %d, %Y')} to {last_date.strftime('%b %d, %Y')}")
    
    # Filter activities within the past year
    year_activities = [act for act in activities 
                      if one_year_ago <= act['date'] <= last_date]
    
    print(f"\nActivities found in this period: {len(year_activities)}")
    
    if len(year_activities) == 0:
        print("No activities found in the specified period!")
        sys.exit(0)
    
    # Calculate metrics
    total_seconds = sum(act['elapsed_time'] for act in year_activities)
    total_activities = len(year_activities)
    
    # Total active days (unique dates)
    unique_dates = set(act['date'].date() for act in year_activities)
    total_active_days = len(unique_dates)
    
    # Convert seconds to hours, minutes, seconds
    total_hours = int(total_seconds // 3600)
    total_minutes = int((total_seconds % 3600) // 60)
    total_secs = int(total_seconds % 60)
    
    # Calculate monthly activities and hours for each month
    monthly_activities = defaultdict(int)
    monthly_hours = defaultdict(float)
    
    for act in year_activities:
        # Get year-month key
        month_key = act['date'].replace(day=1)  # First day of month for grouping
        monthly_activities[month_key] += 1
        monthly_hours[month_key] += act['elapsed_time'] / 3600.0  # Convert to hours
    
    # Sort by month
    sorted_months = sorted(monthly_activities.keys())
    month_labels = [m.strftime('%b %Y') for m in sorted_months]
    month_activity_counts = [monthly_activities[m] for m in sorted_months]
    month_hour_counts = [monthly_hours[m] for m in sorted_months]
    
    # Calculate overall monthly average
    months_in_period = (last_date - one_year_ago).days / 30.44  # Average days per month
    avg_activities_monthly = total_activities / months_in_period
    avg_hours_monthly = total_seconds / 3600.0 / months_in_period
    
    # Print summary
    print("\n" + "="*60)
    print("STRAVA ACTIVITY SUMMARY - PAST YEAR")
    print("="*60)
    print(f"\nAnalysis Period:")
    print(f"  From: {one_year_ago.strftime('%B %d, %Y')}")
    print(f"  To:   {last_date.strftime('%B %d, %Y')}")
    print(f"\nKey Metrics:")
    print(f"  Total Activities:     {total_activities:,}")
    print(f"  Total Active Days:    {total_active_days:,}")
    print(f"  Total Exercise Time:  {total_hours:,} hours, {total_minutes} minutes, {total_secs} seconds")
    print(f"                      ({total_seconds:,.0f} seconds total)")
    print(f"\nAverage Metrics:")
    print(f"  Average Hours/Month:  {avg_hours_monthly:.1f} hours")
    print(f"  Average Activities/Month: {avg_activities_monthly:.1f}")
    print("\n" + "="*60)
    
    # Generate visual summary
    if HAS_MATPLOTLIB:
        create_summary_image(one_year_ago, last_date, total_activities, 
                           total_active_days, total_hours, total_minutes, 
                           total_secs, year_activities,
                           sorted_months, month_labels, month_activity_counts, month_hour_counts)
        
        # Find busiest month and create separate image
        if len(month_activity_counts) > 0:
            busiest_month_idx = month_activity_counts.index(max(month_activity_counts))
            busiest_month = sorted_months[busiest_month_idx]
            busiest_month_label = month_labels[busiest_month_idx]
            
            # Filter activities for busiest month
            busiest_month_activities = [act for act in year_activities 
                                       if act['date'].year == busiest_month.year 
                                       and act['date'].month == busiest_month.month]
            
            if len(busiest_month_activities) > 0:
                # Calculate stats for busiest month
                busiest_total_seconds = sum(act['elapsed_time'] for act in busiest_month_activities)
                busiest_total_activities = len(busiest_month_activities)
                busiest_unique_dates = set(act['date'].date() for act in busiest_month_activities)
                busiest_total_active_days = len(busiest_unique_dates)
                
                busiest_total_hours = int(busiest_total_seconds // 3600)
                busiest_total_minutes = int((busiest_total_seconds % 3600) // 60)
                busiest_total_secs = int(busiest_total_seconds % 60)
                
                create_busiest_month_image(busiest_month_label, busiest_total_activities,
                                         busiest_total_active_days, busiest_total_hours,
                                         busiest_total_minutes, busiest_total_secs,
                                         busiest_month_activities)
        
        # Create runs-focused image
        run_activities = [act for act in year_activities if act['activity_type'] == 'Run']
        if len(run_activities) > 0:
            # Calculate total distance and time for runs
            total_run_distance = sum(act['distance'] for act in run_activities) / 1000.0  # Convert meters to km
            total_run_seconds = sum(act['elapsed_time'] for act in run_activities)
            total_run_hours = int(total_run_seconds // 3600)
            total_run_minutes = int((total_run_seconds % 3600) // 60)
            total_run_secs = int(total_run_seconds % 60)
            
            # Calculate monthly distances and average paces for runs
            monthly_run_distances = defaultdict(float)
            monthly_run_speeds = defaultdict(list)  # Store speeds to calculate average
            
            for act in run_activities:
                month_key = act['date'].replace(day=1)
                monthly_run_distances[month_key] += act['distance'] / 1000.0  # Convert to km
                if act['avg_speed'] > 0:  # Only include if speed is valid
                    monthly_run_speeds[month_key].append(act['avg_speed'])
            
            # Sort by month
            sorted_run_months = sorted(monthly_run_distances.keys())
            run_month_labels = [m.strftime('%b %Y') for m in sorted_run_months]
            run_month_distances = [monthly_run_distances[m] for m in sorted_run_months]
            
            # Calculate average pace per month (convert m/s to min/km)
            # pace (min/km) = 1 / (speed in km/min) = 1 / (speed in m/s * 60 / 1000) = 1000 / (speed in m/s * 60)
            monthly_run_paces = []
            for month_key in sorted_run_months:
                if month_key in monthly_run_speeds and len(monthly_run_speeds[month_key]) > 0:
                    avg_speed_ms = sum(monthly_run_speeds[month_key]) / len(monthly_run_speeds[month_key])
                    # Convert m/s to min/km: 1000 meters / (speed in m/s * 60 seconds/min)
                    pace_min_per_km = 1000.0 / (avg_speed_ms * 60.0) if avg_speed_ms > 0 else 0
                    monthly_run_paces.append(pace_min_per_km)
                else:
                    monthly_run_paces.append(0)
            
            total_runs = len(run_activities)
            create_runs_image(total_run_distance, total_run_hours, total_run_minutes,
                            total_run_secs, sorted_run_months, run_month_labels, 
                            run_month_distances, monthly_run_paces, total_runs, run_activities)
    else:
        print("\nSkipping image generation (matplotlib not available)")

if __name__ == "__main__":
    main()

