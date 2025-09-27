"""
Database management for Harness AI Punter
Handles SQLite database operations for races, horses and user data
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from cryptography.fernet import Fernet
import json

class DatabaseManager:
    """Manages SQLite database operations"""
    
    def __init__(self, db_path: str = "harness_ai_punter.db"):
        self.db_path = db_path
        self.key = self._get_or_create_key()
        self.cipher = Fernet(self.key)
    
    def _get_or_create_key(self) -> bytes:
        """Get or create encryption key for sensitive data"""
        key_file = "encryption.key"
        if os.path.exists(key_file):
            with open(key_file, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, "wb") as f:
                f.write(key)
            return key
    
    def initialize_database(self):
        """Initialize database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Races table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS races (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    race_date DATE NOT NULL,
                    track_name TEXT NOT NULL,
                    race_type TEXT,
                    race_time TEXT,
                    meeting_code TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(race_date, track_name)
                )
            """)
            
            # Horses table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS horses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    race_id INTEGER,
                    race_number TEXT,
                    race_name TEXT,
                    race_time TEXT,
                    distance TEXT,
                    horse_url TEXT,
                    horse_name TEXT NOT NULL,
                    horse_number TEXT,
                    driver_name TEXT,
                    trainer_name TEXT,
                    barrier INTEGER,
                    open_today REAL,
                    tab_odds REAL,
                    ai_price REAL,
                    result_price REAL,
                    my_price REAL,
                    bet_flag BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (race_id) REFERENCES races (id)
                )
            """)
            
            # TAB accounts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tab_accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_name TEXT NOT NULL,
                    username TEXT NOT NULL,
                    password_encrypted TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Settings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # TAB odds history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tab_odds_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    race_id INTEGER NOT NULL,
                    horse_name TEXT NOT NULL,
                    odds REAL NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (race_id) REFERENCES races (id)
                )
            """)
            
            # Performance analysis table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS performance_analysis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    race_id INTEGER NOT NULL,
                    horse_name TEXT NOT NULL,
                    ai_price REAL,
                    my_price REAL,
                    tab_odds REAL,
                    actual_result INTEGER,
                    price_accuracy REAL, -- How close AI price was to actual odds
                    betting_value REAL, -- Value if bet was placed
                    profit_loss REAL,
                    analysis_data TEXT, -- JSON string of detailed analysis
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (race_id) REFERENCES races (id)
                )
            """)
            
            conn.commit()
    
    def add_race(self, race_data: Dict) -> int:
        """Add a new race to the database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO races 
                (race_date, track_name, race_type, race_time, meeting_code)
                VALUES (?, ?, ?, ?, ?)
            """, (
                race_data['race_date'],
                race_data['track_name'],
                race_data['race_type'],
                race_data['race_time'],
                race_data['meeting_code']
            ))
            return cursor.lastrowid
    
    def add_horse(self, horse_data: Dict) -> int:
        """Add a horse to a race"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO horses 
                (race_id, race_number, race_name, race_time, distance, horse_url, horse_name, horse_number, driver_name, trainer_name, barrier)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                horse_data['meeting_code'],
                horse_data['race_number'],
                horse_data['race_name'],
                horse_data['race_time'], 
                horse_data['distance'],
                horse_data['horse_url'],
                horse_data['horse_name'],
                horse_data['horse_number'],
                horse_data['driver_name'],
                horse_data['trainer_name'],
                horse_data.get('barrier', 0)
            ))
          
            return cursor.lastrowid
    
    def get_races_by_date(self, date: str) -> List[Dict]:
        date_obj = datetime.strptime(date, "%Y-%m-%d").date()
        day = date_obj.strftime('%A')
        month = date_obj.strftime('%B')
        day_number = str(int(date_obj.strftime('%d')))
        selected_date = f"{day} {day_number} {month}"
        """Get all races for a specific date"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM races WHERE race_date = ? 
            """, (selected_date,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_horses_for_race(self, race_id: int) -> List[Dict]:
        """Get all horses for a specific race"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM horses WHERE race_id = ? ORDER BY barrier
            """, (race_id,))
            horses = []
            for row in cursor.fetchall():
                horse = dict(row)
                horses.append(horse)
            return horses
    
    def get_all_horses(self) -> List[Dict]:
        """Get all horses from the database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM horses ORDER BY race_id, race_number, barrier
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    def update_horse_price(self, horse_id: int, my_price: float):
        """Update user's price for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE horses SET my_price = ? WHERE id = ?
            """, (my_price, horse_id))
    
    def update_horse_tab_odd(self, horse_id: int, tab_odd: float):
        """Update AI price for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE horses SET tab_odds = ? WHERE id = ?
            """, (tab_odd, horse_id))
            
    def update_horse_result(self, horse_id: int, result_price: float):
        """Update Result price for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE horses SET result_price = ? WHERE id = ?
            """, (result_price, horse_id))
    
    def update_horse_open_today(self, horse_id: int, open_today: float):
        """Update Open Today for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE horses SET open_today = ? WHERE id = ?
            """, (open_today, horse_id))
    
    def update_horse_ai_price(self, horse_id: int, ai_price: float):
        """Update AI price for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE horses SET ai_price = ? WHERE id = ?
            """, (ai_price, horse_id))
    
    def get_race_by_id(self, race_id: int) -> Dict:
        """Get race by ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM races WHERE id = ?
            """, (race_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_horse_bet_flag(self, horse_id: int, bet_flag: bool):
        """Update bet flag for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE horses SET bet_flag = ? WHERE id = ?
            """, (bet_flag, horse_id))
    
    def add_tab_account(self, account_name: str, username: str, password: str) -> int:
        """Add a new TAB account with encrypted password"""
        encrypted_password = self.cipher.encrypt(password.encode()).decode()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO tab_accounts (account_name, username, password_encrypted)
                VALUES (?, ?, ?)
            """, (account_name, username, encrypted_password))
            return cursor.lastrowid
    
    def get_tab_accounts(self) -> List[Dict]:
        """Get all TAB accounts (without decrypted passwords)"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, account_name, username, is_active, created_at 
                FROM tab_accounts ORDER BY account_name
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_tab_password(self, account_id: int) -> str:
        """Get decrypted password for a TAB account"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT password_encrypted FROM tab_accounts WHERE id = ?
            """, (account_id,))
            result = cursor.fetchone()
            if result:
                return self.cipher.decrypt(result[0].encode()).decode()
            return ""
     
    def remove_tab_account_item(self, account_id: int):
        """Remove a TAB account"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM tab_accounts WHERE id = ?
            """, (account_id,))
    
    def get_horses_by_race(self, race_id: int) -> List[Dict]:
        """Get all horses for a specific race"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM horses WHERE race_id = ? ORDER BY barrier
            """, (race_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def save_setting(self, key: str, value: str):
        """Save a setting to the database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO settings (key, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (key, value))
            conn.commit()
    
    def get_setting(self, key: str, default_value: str = "") -> str:
        """Get a setting from the database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
            result = cursor.fetchone()
            return result[0] if result else default_value
    
    def get_all_settings(self) -> Dict[str, str]:
        """Get all settings from the database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM settings")
            return dict(cursor.fetchall())
    
    def add_tab_odds(self, race_id: int, horse_name: str, odds: float):
        """Add TAB odds for a horse"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO tab_odds_history (race_id, horse_name, odds)
                VALUES (?, ?, ?)
            """, (race_id, horse_name, odds))
    
    def get_latest_tab_odds(self, race_id: int) -> Dict[str, float]:
        """Get latest TAB odds for all horses in a race"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT horse_name, odds 
                FROM tab_odds_history 
                WHERE race_id = ? 
                AND timestamp = (
                    SELECT MAX(timestamp) 
                    FROM tab_odds_history h2 
                    WHERE h2.race_id = tab_odds_history.race_id 
                    AND h2.horse_name = tab_odds_history.horse_name
                )
            """, (race_id,))
            return dict(cursor.fetchall())
    
    def add_performance_analysis(self, analysis_data: Dict) -> int:
        """Add performance analysis for a horse in a race"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO performance_analysis 
                (race_id, horse_name, ai_price, my_price, tab_odds, actual_result, 
                 price_accuracy, betting_value, profit_loss, analysis_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                analysis_data['race_id'],
                analysis_data['horse_name'],
                analysis_data.get('ai_price'),
                analysis_data.get('my_price'),
                analysis_data.get('tab_odds'),
                analysis_data.get('actual_result'),
                analysis_data.get('price_accuracy'),
                analysis_data.get('betting_value'),
                analysis_data.get('profit_loss'),
                json.dumps(analysis_data.get('analysis_data', {}))
            ))
            return cursor.lastrowid
    
    def clear_races_for_date(self):
        """Clear all races and associated data for a specific date"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Delete TAB odds history
            cursor.execute("DELETE FROM tab_odds_history")
            
            # Delete performance analysis
            cursor.execute("DELETE FROM performance_analysis")
            
            # Delete horses
            cursor.execute("DELETE FROM horses")
            
            # Finally delete races
            cursor.execute("DELETE FROM races")
            
    def clear_horses(self, meeting_code: Dict) -> int:
        """Clear all races and associated data for a specific date"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
             # Delete horses
            cursor.execute("""
                DELETE FROM horses WHERE race_id = ?
            """, (meeting_code,))
        
            
      