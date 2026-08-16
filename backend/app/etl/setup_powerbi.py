"""
Setup script to create Power BI views in the database.
Run this after running seed_data.py
"""

import os
from sqlalchemy import text
from app.database import engine

def setup_powerbi_views():
    print("📊 Setting up Power BI views...")
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sql_file = os.path.join(current_dir, "powerbi_views.sql")
    
    with open(sql_file, "r") as f:
        sql_commands = f.read()
        
    with engine.begin() as conn:
        conn.execute(text(sql_commands))
        
    print("✅ Power BI views created successfully!")

if __name__ == "__main__":
    setup_powerbi_views()
