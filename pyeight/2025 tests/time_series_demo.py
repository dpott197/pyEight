#!/usr/bin/env python3
"""
time_series_demo.py
author: github.com/nroszko

Demo of Eight Sleep time series data functionality.
Shows how to fetch and analyze sleep metrics over time.

Usage:
    python time_series_demo.py
"""

import sys
import os
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the current directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from pyeight.eight import EightSleep

# Load credentials from environment variables
EMAIL = os.getenv("EMAIL")
PASSWORD = os.getenv("PASSWORD")
TIMEZONE = os.getenv("TIMEZONE", "America/New_York")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

async def demo_time_series_data():
    """Demo time series data collection and analysis."""
    
    print("📊 Eight Sleep Time Series Data Demo")
    print("=" * 50)
    
    # Connect to Eight Sleep
    es = EightSleep(EMAIL, PASSWORD, TIMEZONE, CLIENT_ID, CLIENT_SECRET)
    
    try:
        print("Connecting to Eight Sleep...")
        success = await es.start()
        
        if not success:
            print("❌ Failed to authenticate")
            return
        
        print("✅ Connected successfully!")
        await es.update_device_data()
        await es.update_user_data()
        
        # Get first available user
        target_user = list(es.users.values())[0] if es.users else None
        if not target_user:
            print("❌ No users found")
            return
        
        profile_name = target_user.user_profile.get('firstName', 'Unknown')
        print(f"✅ Using profile: {profile_name}")
        
        # =================================================================
        # Get current sleep data
        # =================================================================
        print("\n" + "="*50)
        print("🛏️  Current Sleep Session Data")
        print("="*50)
        
        current_stage = target_user.current_sleep_stage
        current_score = target_user.current_sleep_score
        current_breakdown = target_user.current_sleep_breakdown
        
        print(f"Current Sleep Stage: {current_stage or 'N/A'}")
        print(f"Current Sleep Score: {current_score or 'N/A'}")
        
        if current_breakdown:
            print("Current Sleep Breakdown:")
            for key, value in current_breakdown.items():
                print(f"  {key}: {value}")
        
        # =================================================================
        # Get last sleep session data
        # =================================================================
        print("\n" + "="*50)
        print("🌙 Last Sleep Session Data")
        print("="*50)
        
        last_score = target_user.last_sleep_score
        last_breakdown = target_user.last_sleep_breakdown
        
        print(f"Last Sleep Score: {last_score or 'N/A'}")
        
        if last_breakdown:
            print("Last Sleep Breakdown:")
            for key, value in last_breakdown.items():
                print(f"  {key}: {value}")
        
        # =================================================================
        # Get trend data (last 7 days)
        # =================================================================
        print("\n" + "="*50)
        print("📈 Sleep Trends (Last 7 Days)")
        print("="*50)
        
        # Calculate date range
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        
        print(f"Fetching trends from {start_date} to {end_date}...")
        
        await target_user.update_trend_data(start_date, end_date)
        
        if hasattr(target_user, 'trends') and target_user.trends:
            print(f"Found {len(target_user.trends)} days of data:")
            
            for i, day_data in enumerate(target_user.trends):
                date = day_data.get('date', 'Unknown')
                sleep_score = target_user.trend_sleep_score(date)
                fitness_score = target_user.sleep_fitness_score(date)
                
                print(f"\n  Day {i+1} ({date}):")
                print(f"    Sleep Score: {sleep_score or 'N/A'}")
                print(f"    Fitness Score: {fitness_score or 'N/A'}")
                
                # Show more detailed metrics if available
                if isinstance(day_data, dict):
                    sessions = day_data.get('sessions', [])
                    if sessions:
                        for j, session in enumerate(sessions):
                            duration = session.get('duration', 0)
                            start_time = session.get('start', 'Unknown')
                            print(f"    Session {j+1}: {duration}min starting at {start_time}")
        else:
            print("No trend data available")
        
        # =================================================================
        # Temperature data
        # =================================================================
        print("\n" + "="*50)
        print("🌡️  Temperature Data")
        print("="*50)
        
        # Get current temperature readings
        base_data = target_user.base_data_for_side
        if base_data:
            temp_data = base_data.get('temperature', {})
            if temp_data:
                print("Current Temperature Readings:")
                for temp_key, temp_value in temp_data.items():
                    print(f"  {temp_key}: {temp_value}")
            else:
                print("No temperature data available")
        
        # =================================================================
        # Export data summary
        # =================================================================
        print("\n" + "="*50)
        print("📋 Data Summary")
        print("="*50)
        
        summary = {
            "profile": profile_name,
            "current_stage": current_stage,
            "current_score": current_score,
            "last_score": last_score,
            "trend_days": len(target_user.trends) if hasattr(target_user, 'trends') and target_user.trends else 0,
            "date_range": f"{start_date} to {end_date}"
        }
        
        print("Sleep Data Summary:")
        for key, value in summary.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        print("\n🎉 Time series data demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await es.stop()
        print("✓ Disconnected from Eight Sleep")

async def export_sleep_data_to_csv(days: int = 30, filename: str = None):
    """Enhanced CSV export with comprehensive sleep metrics and data validation."""
    import csv
    from io import StringIO
    
    print(f"📁 Exporting {days} days of sleep data to CSV...")
    
    es = EightSleep(EMAIL, PASSWORD, TIMEZONE, CLIENT_ID, CLIENT_SECRET)
    
    try:
        await es.start()
        await es.update_device_data()
        await es.update_user_data()
        
        target_user = list(es.users.values())[0] if es.users else None
        if not target_user:
            print("❌ No user found for CSV export")
            return None
        
        # Get date range
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        print(f"Fetching data from {start_date} to {end_date}...")
        await target_user.update_trend_data(start_date, end_date)
        
        if not hasattr(target_user, 'trends') or not target_user.trends:
            print("❌ No trend data available for export")
            return None
        
        # Enhanced CSV structure with comprehensive metrics
        csv_rows = []
        headers = [
            'date', 'sleep_score', 'fitness_score', 'duration_score', 'latency_score',
            'session_start', 'session_end', 'duration_minutes', 'duration_hours',
            'light_sleep_min', 'deep_sleep_min', 'rem_sleep_min', 'awake_min',
            'light_sleep_pct', 'deep_sleep_pct', 'rem_sleep_pct', 'awake_pct',
            'avg_heart_rate', 'avg_hrv', 'avg_respiratory_rate', 'avg_temp',
            'session_type', 'data_quality'
        ]
        
        # Process each day of trend data
        valid_sessions = 0
        for i, day_data in enumerate(target_user.trends):
            try:
                # Extract date from day_data
                date_str = day_data.get('day', f"day_{i+1}")
                
                # Get scores from the day_data directly
                sleep_score = day_data.get('score')
                fitness_score = None  # Will extract from nested data
                duration_score = None
                latency_score = None
                
                # Extract detailed scores from nested structures
                if 'sleepQualityScore' in day_data:
                    sq_score = day_data['sleepQualityScore']
                    fitness_score = sq_score.get('total')
                    if 'sleepDurationSeconds' in sq_score:
                        duration_score = sq_score['sleepDurationSeconds'].get('score')
                    if 'latencyAsleepSeconds' in sq_score:
                        latency_score = sq_score['latencyAsleepSeconds'].get('score')
                
                # Process sessions for this day
                sessions = day_data.get('sessions', [])
                
                if not sessions:
                    # Add row even without session data
                    row = {
                        'date': date_str,
                        'sleep_score': sleep_score or '',
                        'fitness_score': fitness_score or '',
                        'duration_score': duration_score or '',
                        'latency_score': latency_score or '',
                        'session_start': '',
                        'session_end': '',
                        'duration_minutes': '',
                        'duration_hours': '',
                        'light_sleep_min': '',
                        'deep_sleep_min': '',
                        'rem_sleep_min': '',
                        'awake_min': '',
                        'light_sleep_pct': '',
                        'deep_sleep_pct': '',
                        'rem_sleep_pct': '',
                        'awake_pct': '',
                        'avg_heart_rate': '',
                        'avg_hrv': '',
                        'avg_respiratory_rate': '',
                        'avg_temp': '',
                        'session_type': 'no_data',
                        'data_quality': 'missing'
                    }
                    csv_rows.append(row)
                    continue
                
                for j, session in enumerate(sessions):
                    if not isinstance(session, dict):
                        continue
                    
                    # Extract session data with validation - using seconds, convert to minutes
                    duration_sec = session.get('duration', 0)
                    duration_min = round(duration_sec / 60, 1) if duration_sec else 0
                    duration_hours = round(duration_sec / 3600, 2) if duration_sec else 0
                    
                    start_time = session.get('sleepStart', '')
                    end_time = session.get('sleepEnd', '')
                    
                    # Sleep stage breakdown from stageSummary
                    stage_summary = session.get('stageSummary', {})
                    if stage_summary:
                        light_sec = stage_summary.get('light', 0)
                        deep_sec = stage_summary.get('deep', 0) 
                        rem_sec = stage_summary.get('rem', 0)
                        awake_sec = stage_summary.get('awake', 0)
                        
                        # Convert to minutes
                        light_min = round(light_sec / 60, 1)
                        deep_min = round(deep_sec / 60, 1)
                        rem_min = round(rem_sec / 60, 1)
                        awake_min = round(awake_sec / 60, 1)
                    else:
                        # Fallback to day-level data
                        light_min = round(day_data.get('lightDuration', 0) / 60, 1)
                        deep_min = round(day_data.get('deepDuration', 0) / 60, 1)
                        rem_min = round(day_data.get('remDuration', 0) / 60, 1)
                        awake_min = round((day_data.get('presenceDuration', 0) - day_data.get('sleepDuration', 0)) / 60, 1)
                    
                    # Calculate percentages
                    total_sleep = light_min + deep_min + rem_min + awake_min
                    light_pct = round((light_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    deep_pct = round((deep_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    rem_pct = round((rem_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    awake_pct = round((awake_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    
                    # Biometric data - extract from timeseries if available
                    timeseries = session.get('timeseries', {})
                    avg_hr = ''
                    avg_hrv = ''
                    avg_rr = ''
                    avg_temp = ''
                    
                    # Try to get averages from day-level quality scores
                    if 'sleepQualityScore' in day_data:
                        sq = day_data['sleepQualityScore']
                        if 'heartRate' in sq:
                            avg_hr = sq['heartRate'].get('current', '')
                        if 'hrv' in sq:
                            avg_hrv = sq['hrv'].get('current', '')
                        if 'respiratoryRate' in sq:
                            avg_rr = sq['respiratoryRate'].get('current', '')
                    
                    # Determine session type and data quality
                    session_type = 'nap' if j > 0 else 'main_sleep'
                    data_quality = 'complete' if all([duration_min, light_min + deep_min + rem_min > 0]) else 'partial'
                    
                    row = {
                        'date': date_str,
                        'sleep_score': sleep_score or '',
                        'fitness_score': fitness_score or '',
                        'duration_score': duration_score or '',
                        'latency_score': latency_score or '',
                        'session_start': start_time,
                        'session_end': end_time,
                        'duration_minutes': duration_min,
                        'duration_hours': duration_hours,
                        'light_sleep_min': light_min,
                        'deep_sleep_min': deep_min,
                        'rem_sleep_min': rem_min,
                        'awake_min': awake_min,
                        'light_sleep_pct': light_pct,
                        'deep_sleep_pct': deep_pct,
                        'rem_sleep_pct': rem_pct,
                        'awake_pct': awake_pct,
                        'avg_heart_rate': avg_hr,
                        'avg_hrv': avg_hrv,
                        'avg_respiratory_rate': avg_rr,
                        'avg_temp': avg_temp,
                        'session_type': session_type,
                        'data_quality': data_quality
                    }
                    csv_rows.append(row)
                    valid_sessions += 1
                    
            except Exception as e:
                print(f"⚠️  Warning: Error processing day {i+1}: {e}")
                continue
        
        if not csv_rows:
            print("❌ No valid data rows generated")
            return None
        
        # Create CSV content
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=headers)
        writer.writeheader()
        writer.writerows(csv_rows)
        csv_content = output.getvalue()
        
        # Save to file if filename provided
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"eight_sleep_data_{timestamp}.csv"
        
        try:
            with open(filename, 'w', newline='') as csvfile:
                csvfile.write(csv_content)
            print(f"✅ CSV file saved: {filename}")
            print(f"📊 Exported {len(csv_rows)} sessions across {len(target_user.trends)} days")
            print(f"   Valid sessions: {valid_sessions}")
        except Exception as e:
            print(f"❌ Error saving file: {e}")
        
        # Show preview
        lines = csv_content.split('\n')
        preview_lines = min(10, len(lines))
        print(f"\n📋 CSV Preview (first {preview_lines} lines):")
        print('\n'.join(lines[:preview_lines]))
        
        if len(lines) > preview_lines:
            print(f"... and {len(lines) - preview_lines} more lines")
        
        return csv_content, filename
        
    except Exception as e:
        print(f"❌ Error during CSV export: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        await es.stop()

if __name__ == "__main__":
    # Run the time series demo
    asyncio.run(demo_time_series_data())
    
    # Export data to enhanced CSV format
    print("\n" + "="*50)
    print("🔄 Starting Enhanced CSV Export...")
    result = asyncio.run(export_sleep_data_to_csv(7))
    
    if result:
        csv_content, filename = result
        print(f"\n🎉 Enhanced CSV export completed successfully!")
        print(f"📄 File: {filename}")
    else:
        print("❌ CSV export failed")