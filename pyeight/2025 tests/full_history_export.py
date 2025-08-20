#!/usr/bin/env python3
"""
full_history_export.py

Export ALL Eight Sleep historical data ever recorded.
This script will fetch and export your complete sleep history to CSV.

Usage:
    python full_history_export.py
"""

import sys
import os
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv
import csv
from io import StringIO

# Load environment variables
load_dotenv()

# Add the current directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from pyeight.eight import EightSleep

# Load credentials
EMAIL = os.getenv("EMAIL")
PASSWORD = os.getenv("PASSWORD")
TIMEZONE = os.getenv("TIMEZONE", "America/New_York")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

async def export_full_sleep_history():
    """Export ALL historical sleep data to CSV."""
    
    print("📊 Eight Sleep COMPLETE History Export")
    print("=" * 60)
    print("⚠️  This will fetch ALL your sleep data ever recorded!")
    print("   This may take several minutes depending on history length...")
    print("=" * 60)
    
    es = EightSleep(EMAIL, PASSWORD, TIMEZONE, CLIENT_ID, CLIENT_SECRET)
    
    try:
        print("🔐 Connecting to Eight Sleep...")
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
            print("❌ No user found")
            return
        
        profile_name = target_user.user_profile.get('firstName', 'Unknown')
        print(f"👤 Exporting data for profile: {profile_name}")
        
        # Calculate maximum possible date range
        # Eight Sleep launched around 2019, so we'll start from then
        start_date = "2019-01-01"
        end_date = datetime.now().strftime('%Y-%m-%d')
        
        print(f"📅 Fetching ALL data from {start_date} to {end_date}...")
        print("⏳ Please wait, this may take 1-3 minutes...")
        
        # Fetch all historical data
        await target_user.update_trend_data(start_date, end_date)
        
        if not hasattr(target_user, 'trends') or not target_user.trends:
            print("❌ No historical data found")
            return
        
        print(f"📈 Found {len(target_user.trends)} days of historical data!")
        
        # Enhanced CSV structure
        csv_rows = []
        headers = [
            'date', 'sleep_score', 'fitness_score', 'routine_score', 'duration_score', 'latency_score',
            'session_start', 'session_end', 'presence_start', 'presence_end',
            'duration_minutes', 'duration_hours', 'presence_minutes', 'presence_hours',
            'light_sleep_min', 'deep_sleep_min', 'rem_sleep_min', 'awake_min',
            'light_sleep_pct', 'deep_sleep_pct', 'rem_sleep_pct', 'awake_pct',
            'avg_heart_rate', 'avg_hrv', 'avg_respiratory_rate', 'avg_temp',
            'snore_duration_min', 'heavy_snore_duration_min', 'snore_percent', 'heavy_snore_percent',
            'tnt_score', 'session_type', 'data_quality', 'incomplete', 'session_id'
        ]
        
        print("🔄 Processing historical data...")
        valid_sessions = 0
        total_days_processed = 0
        
        for i, day_data in enumerate(target_user.trends):
            try:
                total_days_processed += 1
                if total_days_processed % 50 == 0:
                    print(f"   Processed {total_days_processed}/{len(target_user.trends)} days...")
                
                # Extract date
                date_str = day_data.get('day', f"day_{i+1}")
                
                # Get all scores from the day_data
                sleep_score = day_data.get('score')
                fitness_score = None
                routine_score = None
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
                
                if 'sleepRoutineScore' in day_data:
                    sr_score = day_data['sleepRoutineScore']
                    routine_score = sr_score.get('total')
                
                # Day-level timing and durations
                presence_start = day_data.get('presenceStart', '')
                presence_end = day_data.get('presenceEnd', '')
                sleep_start = day_data.get('sleepStart', '')
                sleep_end = day_data.get('sleepEnd', '')
                
                presence_duration_sec = day_data.get('presenceDuration', 0)
                sleep_duration_sec = day_data.get('sleepDuration', 0)
                
                presence_min = round(presence_duration_sec / 60, 1)
                presence_hours = round(presence_duration_sec / 3600, 2)
                sleep_min = round(sleep_duration_sec / 60, 1)
                sleep_hours = round(sleep_duration_sec / 3600, 2)
                
                # Day-level sleep stages (fallback if session data unavailable)
                day_light_min = round(day_data.get('lightDuration', 0) / 60, 1)
                day_deep_min = round(day_data.get('deepDuration', 0) / 60, 1)
                day_rem_min = round(day_data.get('remDuration', 0) / 60, 1)
                day_awake_min = round((presence_duration_sec - sleep_duration_sec) / 60, 1)
                
                # Day-level snoring data
                snore_min = round(day_data.get('snoreDuration', 0) / 60, 1)
                heavy_snore_min = round(day_data.get('heavySnoreDuration', 0) / 60, 1)
                snore_percent = day_data.get('snorePercent', 0)
                heavy_snore_percent = day_data.get('heavySnorePercent', 0)
                
                # TNT score and incomplete flag
                tnt_score = day_data.get('tnt', '')
                incomplete = day_data.get('incomplete', False)
                
                # Process sessions for this day
                sessions = day_data.get('sessions', [])
                
                if not sessions:
                    # Add row with day-level data only
                    total_sleep = day_light_min + day_deep_min + day_rem_min + day_awake_min
                    light_pct = round((day_light_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    deep_pct = round((day_deep_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    rem_pct = round((day_rem_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    awake_pct = round((day_awake_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    
                    # Get biometric data from quality scores
                    avg_hr, avg_hrv, avg_rr = '', '', ''
                    if 'sleepQualityScore' in day_data:
                        sq = day_data['sleepQualityScore']
                        if 'heartRate' in sq:
                            avg_hr = sq['heartRate'].get('current', '')
                        if 'hrv' in sq:
                            avg_hrv = sq['hrv'].get('current', '')
                        if 'respiratoryRate' in sq:
                            avg_rr = sq['respiratoryRate'].get('current', '')
                    
                    row = {
                        'date': date_str,
                        'sleep_score': sleep_score or '',
                        'fitness_score': fitness_score or '',
                        'routine_score': routine_score or '',
                        'duration_score': duration_score or '',
                        'latency_score': latency_score or '',
                        'session_start': sleep_start,
                        'session_end': sleep_end,
                        'presence_start': presence_start,
                        'presence_end': presence_end,
                        'duration_minutes': sleep_min,
                        'duration_hours': sleep_hours,
                        'presence_minutes': presence_min,
                        'presence_hours': presence_hours,
                        'light_sleep_min': day_light_min,
                        'deep_sleep_min': day_deep_min,
                        'rem_sleep_min': day_rem_min,
                        'awake_min': day_awake_min,
                        'light_sleep_pct': light_pct,
                        'deep_sleep_pct': deep_pct,
                        'rem_sleep_pct': rem_pct,
                        'awake_pct': awake_pct,
                        'avg_heart_rate': avg_hr,
                        'avg_hrv': avg_hrv,
                        'avg_respiratory_rate': avg_rr,
                        'avg_temp': '',
                        'snore_duration_min': snore_min,
                        'heavy_snore_duration_min': heavy_snore_min,
                        'snore_percent': snore_percent,
                        'heavy_snore_percent': heavy_snore_percent,
                        'tnt_score': tnt_score,
                        'session_type': 'day_summary',
                        'data_quality': 'complete' if sleep_duration_sec > 0 else 'missing',
                        'incomplete': incomplete,
                        'session_id': ''
                    }
                    csv_rows.append(row)
                    continue
                
                # Process each session
                for j, session in enumerate(sessions):
                    if not isinstance(session, dict):
                        continue
                    
                    # Session-specific data
                    session_duration_sec = session.get('duration', 0)
                    session_duration_min = round(session_duration_sec / 60, 1)
                    session_duration_hours = round(session_duration_sec / 3600, 2)
                    
                    session_start = session.get('sleepStart', '')
                    session_end = session.get('sleepEnd', '')
                    session_id = session.get('id', '')
                    
                    # Sleep stage breakdown from session
                    stage_summary = session.get('stageSummary', {})
                    if stage_summary:
                        light_sec = stage_summary.get('light', 0)
                        deep_sec = stage_summary.get('deep', 0) 
                        rem_sec = stage_summary.get('rem', 0)
                        awake_sec = stage_summary.get('awake', 0)
                        
                        light_min = round(light_sec / 60, 1)
                        deep_min = round(deep_sec / 60, 1)
                        rem_min = round(rem_sec / 60, 1)
                        awake_min = round(awake_sec / 60, 1)
                    else:
                        # Use day-level data as fallback
                        light_min = day_light_min
                        deep_min = day_deep_min
                        rem_min = day_rem_min
                        awake_min = day_awake_min
                    
                    # Calculate percentages
                    total_sleep = light_min + deep_min + rem_min + awake_min
                    light_pct = round((light_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    deep_pct = round((deep_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    rem_pct = round((rem_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    awake_pct = round((awake_min / total_sleep) * 100, 1) if total_sleep > 0 else 0
                    
                    # Biometric data
                    avg_hr, avg_hrv, avg_rr = '', '', ''
                    if 'sleepQualityScore' in day_data:
                        sq = day_data['sleepQualityScore']
                        if 'heartRate' in sq:
                            avg_hr = sq['heartRate'].get('current', '')
                        if 'hrv' in sq:
                            avg_hrv = sq['hrv'].get('current', '')
                        if 'respiratoryRate' in sq:
                            avg_rr = sq['respiratoryRate'].get('current', '')
                    
                    # Session type and data quality
                    session_type = 'nap' if j > 0 else 'main_sleep'
                    data_quality = 'complete' if all([session_duration_min > 0, light_min + deep_min + rem_min > 0]) else 'partial'
                    
                    row = {
                        'date': date_str,
                        'sleep_score': sleep_score or '',
                        'fitness_score': fitness_score or '',
                        'routine_score': routine_score or '',
                        'duration_score': duration_score or '',
                        'latency_score': latency_score or '',
                        'session_start': session_start,
                        'session_end': session_end,
                        'presence_start': presence_start,
                        'presence_end': presence_end,
                        'duration_minutes': session_duration_min,
                        'duration_hours': session_duration_hours,
                        'presence_minutes': presence_min,
                        'presence_hours': presence_hours,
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
                        'avg_temp': '',
                        'snore_duration_min': snore_min,
                        'heavy_snore_duration_min': heavy_snore_min,
                        'snore_percent': snore_percent,
                        'heavy_snore_percent': heavy_snore_percent,
                        'tnt_score': tnt_score,
                        'session_type': session_type,
                        'data_quality': data_quality,
                        'incomplete': incomplete,
                        'session_id': session_id
                    }
                    csv_rows.append(row)
                    valid_sessions += 1
                    
            except Exception as e:
                print(f"⚠️  Warning: Error processing day {date_str}: {e}")
                continue
        
        if not csv_rows:
            print("❌ No valid data rows generated")
            return
        
        print(f"✅ Processing complete!")
        print(f"   📊 Total days processed: {total_days_processed}")
        print(f"   📊 Valid sessions found: {valid_sessions}")
        
        # Create CSV content
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=headers)
        writer.writeheader()
        writer.writerows(csv_rows)
        csv_content = output.getvalue()
        
        # Save to file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"eight_sleep_COMPLETE_history_{timestamp}.csv"
        
        try:
            with open(filename, 'w', newline='') as csvfile:
                csvfile.write(csv_content)
            print(f"🎉 COMPLETE HISTORY EXPORTED!")
            print(f"📁 CSV file saved: {filename}")
            print(f"📊 Total records: {len(csv_rows)}")
            print(f"📅 Date range: {csv_rows[-1]['date']} to {csv_rows[0]['date']}")
            
            # Calculate some stats
            total_sleep_hours = sum(float(row['duration_hours']) for row in csv_rows if row['duration_hours'])
            avg_sleep_score = sum(float(row['sleep_score']) for row in csv_rows if row['sleep_score']) / len([r for r in csv_rows if r['sleep_score']])
            
            print(f"📈 Statistics:")
            print(f"   Total sleep time: {total_sleep_hours:,.1f} hours")
            print(f"   Average sleep score: {avg_sleep_score:.1f}")
            print(f"   Sleep sessions: {len([r for r in csv_rows if r['session_type'] == 'main_sleep'])}")
            print(f"   Naps: {len([r for r in csv_rows if r['session_type'] == 'nap'])}")
            
        except Exception as e:
            print(f"❌ Error saving file: {e}")
        
        # Show preview
        lines = csv_content.split('\n')
        preview_lines = min(5, len(lines))
        print(f"\n📋 CSV Preview (first {preview_lines} lines):")
        for line in lines[:preview_lines]:
            if len(line) > 120:
                print(line[:120] + "...")
            else:
                print(line)
        
        if len(lines) > preview_lines:
            print(f"... and {len(lines) - preview_lines} more lines")
        
        return csv_content, filename
        
    except Exception as e:
        print(f"❌ Error during complete history export: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        await es.stop()
        print("✓ Disconnected from Eight Sleep")

if __name__ == "__main__":
    asyncio.run(export_full_sleep_history())