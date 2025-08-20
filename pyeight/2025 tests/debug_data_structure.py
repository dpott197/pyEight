#!/usr/bin/env python3
"""
Debug script to understand the Eight Sleep data structure
"""

import sys
import os
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv
import json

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

async def debug_data_structure():
    """Debug the actual data structure returned by the API."""
    
    print("🔍 Debugging Eight Sleep Data Structure")
    print("=" * 50)
    
    es = EightSleep(EMAIL, PASSWORD, TIMEZONE, CLIENT_ID, CLIENT_SECRET)
    
    try:
        await es.start()
        await es.update_device_data()
        await es.update_user_data()
        
        target_user = list(es.users.values())[0] if es.users else None
        if not target_user:
            print("❌ No user found")
            return
        
        # Get date range
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
        
        print(f"Fetching data from {start_date} to {end_date}...")
        await target_user.update_trend_data(start_date, end_date)
        
        print(f"📋 Trends data type: {type(target_user.trends)}")
        print(f"📋 Trends data length: {len(target_user.trends) if hasattr(target_user.trends, '__len__') else 'N/A'}")
        
        if hasattr(target_user, 'trends') and target_user.trends:
            print("\n🔍 Raw trends data structure:")
            for i, day_data in enumerate(target_user.trends[:2]):  # Just first 2 days
                print(f"\nDay {i+1}:")
                print(f"  Type: {type(day_data)}")
                
                if isinstance(day_data, dict):
                    print("  Dict keys:", list(day_data.keys()))
                    for key, value in day_data.items():
                        if key == 'sessions' and isinstance(value, list):
                            print(f"    {key}: [{len(value)} sessions]")
                            for j, session in enumerate(value[:1]):  # Just first session
                                print(f"      Session {j+1} type: {type(session)}")
                                if isinstance(session, dict):
                                    print(f"      Session {j+1} keys: {list(session.keys())}")
                        else:
                            print(f"    {key}: {value} (type: {type(value)})")
                elif isinstance(day_data, list):
                    print(f"  List with {len(day_data)} items")
                    if day_data:
                        print(f"    First item type: {type(day_data[0])}")
                        if isinstance(day_data[0], dict):
                            print(f"    First item keys: {list(day_data[0].keys())}")
                else:
                    print(f"  Content: {day_data}")
        
        # Also check current and last sleep data structure
        print("\n🔍 Current sleep breakdown structure:")
        current_breakdown = target_user.current_sleep_breakdown
        print(f"Type: {type(current_breakdown)}")
        if isinstance(current_breakdown, dict):
            print(f"Keys: {list(current_breakdown.keys())}")
        print(f"Content: {current_breakdown}")
        
    except Exception as e:
        print(f"❌ Error during debug: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await es.stop()

if __name__ == "__main__":
    asyncio.run(debug_data_structure())