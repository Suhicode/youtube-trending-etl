#!/usr/bin/env python3
"""
Check data quality in the YouTube trending database.
"""
import pandas as pd
import psycopg2
import json
from pathlib import Path
from datetime import datetime, timedelta

def get_db_connection():
    """Establish connection to the PostgreSQL database."""
    try:
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "config.json"
        
        if not config_path.exists():
            example_path = config_dir / "config.example.json"
            print(f"⚠️ config.json not found, using example config at {example_path}")
            config_path = example_path
            
        with open(config_path) as f:
            config = json.load(f)
        
        db_config = config.get('database', {})
        
        conn = psycopg2.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 5432),
            database=db_config.get('dbname', 'youtube_trending'),
            user=db_config.get('user', 'youtube_etl'),
            password=db_config.get('password', '')
        )
        return conn
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return None

def check_table_data():
    """Check data quality in the database tables."""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        
        # Check which tables exist
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND (table_name = 'youtube_trending' OR table_name = 'youtube_videos')
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        print("\n📊 Found tables:", [t[0] for t in tables])
        
        for table in tables:
            table_name = table[0]
            print(f"\n🔍 Analyzing table: {table_name}")
            
            # Get row count
            cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
            row_count = cursor.fetchone()[0]
            print(f"📈 Total rows: {row_count:,}")
            
            if row_count == 0:
                print("⚠️  Table is empty!")
                continue
            
            # Check date ranges
            date_columns = []
            cursor.execute(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = '{table_name}'
                AND data_type IN ('timestamp without time zone', 'timestamp with time zone', 'date')
            """)
            
            date_columns = [col[0] for col in cursor.fetchall()]
            
            for col in date_columns:
                cursor.execute(f"""
                    SELECT MIN("{col}"), MAX("{col}"), NOW() - MIN("{col}") as age
                    FROM "{table_name}"
                    WHERE "{col}" IS NOT NULL
                """)
                min_date, max_date, age = cursor.fetchone()
                print(f"\n📅 Date column: {col}")
                print(f"   Earliest date: {min_date}")
                print(f"   Latest date: {max_date}")
                print(f"   Data age: {age}")
            
            # Check for null/zero values in key metrics
            metrics = ['view_count', 'likes', 'like_count', 'comment_count']
            for metric in metrics:
                cursor.execute(f"""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = '{table_name}'
                    AND column_name = %s
                """, (metric,))
                
                if cursor.fetchone():
                    # Check for nulls and zeros
                    cursor.execute(f"""
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN "{metric}" IS NULL THEN 1 ELSE 0 END) as null_count,
                            SUM(CASE WHEN "{metric}" = 0 THEN 1 ELSE 0 END) as zero_count
                        FROM "{table_name}"
                    """)
                    total, null_count, zero_count = cursor.fetchone()
                    
                    print(f"\n📊 Metric: {metric}")
                    print(f"   Total rows: {total:,}")
                    print(f"   Null values: {null_count:,} ({null_count/total*100:.1f}%)")
                    print(f"   Zero values: {zero_count:,} ({zero_count/total*100:.1f}%)")
                    
                    # Get basic statistics
                    cursor.execute(f"""
                        SELECT 
                            MIN("{metric}") as min_val,
                            MAX("{metric}") as max_val,
                            AVG("{metric}") as avg_val,
                            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "{metric}") as median_val
                        FROM "{table_name}"
                        WHERE "{metric}" > 0
                    """)
                    min_val, max_val, avg_val, median_val = cursor.fetchone()
                    
                    print(f"   Min (non-zero): {min_val:,}")
                    print(f"   Max: {max_val:,}")
                    print(f"   Avg (non-zero): {avg_val:,.1f}")
                    print(f"   Median (non-zero): {median_val:,.1f}")
        
        print("\n✅ Data quality check completed!")
        
    except Exception as e:
        print(f"❌ Error checking data quality: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("🔍 Starting YouTube trending data quality check...")
    check_table_data()
