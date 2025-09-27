"""
Main window for Harness AI Punter application
"""

import sys
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTabWidget, QCalendarWidget, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QCheckBox, QComboBox,
    QGroupBox, QGridLayout, QMessageBox, QHeaderView,
    QSplitter, QFrame, QTextEdit, QSpinBox, QDoubleSpinBox,
    QDateEdit, QAbstractItemView, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QDate
from PyQt6.QtGui import QFont, QPalette, QColor
from .race_calendar import RaceCalendarWidget
from .form_scraper import FormScraper
from .tab_integration import TABIntegration

import pandas as pd
import numpy as np
from seleniumbase import SB
from bs4 import BeautifulSoup

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.current_race_id = None
        self.current_horses = []
        
        # Initialize components
        self.form_scraper = FormScraper(self.db_manager)
        self.tab_integration = TABIntegration()
        
        self.setup_ui()
        self.setup_connections()
        
        # Load settings from database
        self.load_settings()
        
        # Load existing race items from database
        # self.load_race_items_from_database()
    
    def setup_ui(self):
        """Setup the main user interface"""
        self.setWindowTitle("Harness AI Punter v1.0")
        self.setGeometry(100, 100, 1400, 900)
        
        # Set application style
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                padding: 8px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #0078d4;
            }
            QTableWidget {
                gridline-color: #d0d0d0;
                background-color: white;
                alternate-background-color: #f8f8f8;
            }
            QTableWidget::item:selected {
                background-color: #0078d4;
                color: white;
            }
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #c0c0c0;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_race_calendar_tab()
        self.create_race_analysis_tab()
        self.create_tab_integration_tab()
        self.create_settings_tab()
    
    def create_race_calendar_tab(self):
        """Create the race calendar tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Race Calendar & Navigation")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setMaximumHeight(30)
        title.setContentsMargins(0, 5, 0, 5)
        layout.addWidget(title)
        
        # Race calendar widget
        self.race_calendar = RaceCalendarWidget(self.db_manager)
        layout.addWidget(self.race_calendar)
        
        # Connect calendar selection
        self.race_calendar.race_selected.connect(self.on_race_selected)
        
        self.tab_widget.addTab(tab, "Race Calendar")
    
    def create_race_analysis_tab(self):
        """Create the race analysis tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Race Analysis & AI Pricing")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setMaximumHeight(30)
        title.setContentsMargins(0, 5, 0, 5)
        layout.addWidget(title)
        
        # Create splitter for race info and horse table
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)
        
        # Left panel - Race information
        race_info_widget = QWidget()
        race_info_layout = QVBoxLayout(race_info_widget)
        
        # Race details group
        race_group = QGroupBox("Race Details")
        race_layout = QGridLayout(race_group)
        
        self.race_date_label = QLabel("Date: Not selected")
        self.race_meeting_label = QLabel("Meeting: Not selected")
        self.race_number_label = QLabel("Race: Not selected")
        self.race_name_label = QLabel("Name: Not selected")
        self.race_code_label = QLabel("Code: Not selected")
        self.race_bet_label = QLabel("Betting State: N/A")
        
        race_layout.addWidget(self.race_date_label, 0, 0)
        race_layout.addWidget(self.race_meeting_label, 0, 1)
        race_layout.addWidget(self.race_number_label, 1, 0)
        race_layout.addWidget(self.race_name_label, 1, 1)
        race_layout.addWidget(self.race_code_label, 2, 0)
        race_layout.addWidget(self.race_bet_label, 2, 1)
        
        race_info_layout.addWidget(race_group)
        
        # Race Items
        race_items_group = QGroupBox("Race Items")
        race_items_layout = QVBoxLayout(race_items_group)
        
        # Create a scrollable list for race items
        self.race_items_list = QListWidget()
        self.race_items_list.setMaximumHeight(220)
        self.race_items_list.setAlternatingRowColors(True)
        self.race_items_list.setSelectionBehavior(QListWidget.SelectionBehavior.SelectRows)
        
        race_items_layout.addWidget(self.race_items_list)
        
        race_info_layout.addWidget(race_items_group)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.scrape_form_btn = QPushButton("Scrape Form Data")
        self.scrape_form_btn.setEnabled(False)
        self.scrape_form_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; font-weight: bold; }")
        self.get_tab_odd_btn = QPushButton("Get Tab Odd")
        self.get_tab_odd_btn.setEnabled(False)
        self.generate_ai_price_btn = QPushButton("Generate AI Prices")
        self.generate_ai_price_btn.setEnabled(False)
        self.generate_ai_price_btn.setStyleSheet("QPushButton { background-color: #37AF50; color: white; font-weight: bold; }")
        self.save_prices_btn = QPushButton("Save My Prices")
        self.save_prices_btn.setEnabled(False)
        
        button_layout.addWidget(self.scrape_form_btn)
        button_layout.addWidget(self.get_tab_odd_btn)
        button_layout.addWidget(self.generate_ai_price_btn)
        button_layout.addWidget(self.save_prices_btn)
        button_layout.addStretch()
        
        race_info_layout.addLayout(button_layout)
        race_info_layout.addStretch()
        
        splitter.addWidget(race_info_widget)
        
        # Right panel - Horse table
        horse_widget = QWidget()
        horse_layout = QVBoxLayout(horse_widget)
        
        # Horse table
        self.horse_table = QTableWidget()
        self.horse_table.setColumnCount(9)
        self.horse_table.setHorizontalHeaderLabels([
            "Horse", "Driver", "Trainer", "Open Today", "Tab Odd", "AI Price", "Result", "My Price", "Bet?"
        ])
        
        # Set table properties
        header = self.horse_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)  # Horse name
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # Driver
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # Trainer
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Open Today
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)  # Tab odd
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)  # AI Price
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)  # Result
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)  # My Price
        header.setSectionResizeMode(8, QHeaderView.ResizeMode.ResizeToContents)  # Bet?
        
        
        self.horse_table.setAlternatingRowColors(True)
        self.horse_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
        horse_layout.addWidget(self.horse_table)
        
        splitter.addWidget(horse_widget)
        splitter.setSizes([300, 700])
        
        self.tab_widget.addTab(tab, "Race Analysis")
    
    def create_tab_integration_tab(self):
        """Create the TAB integration tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("TAB Account Integration")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setMaximumHeight(30)
        title.setContentsMargins(0, 5, 0, 5)
        layout.addWidget(title)
        
        # Create splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)
        
        # Left panel - Account management
        account_widget = QWidget()
        account_layout = QVBoxLayout(account_widget)
        
        # Add account group
        add_account_group = QGroupBox("Add TAB Account")
        add_account_layout = QGridLayout(add_account_group)
        
        add_account_layout.addWidget(QLabel("Account Name:"), 0, 0)
        self.account_name_input = QLineEdit()
        add_account_layout.addWidget(self.account_name_input, 0, 1)
        
        add_account_layout.addWidget(QLabel("Username:"), 1, 0)
        self.username_input = QLineEdit()
        add_account_layout.addWidget(self.username_input, 1, 1)
        
        add_account_layout.addWidget(QLabel("Password:"), 2, 0)
        self.password_input = QLineEdit()
        add_account_layout.addWidget(self.password_input, 2, 1)
        
        self.add_account_btn = QPushButton("Add Account")
        add_account_layout.addWidget(self.add_account_btn, 3, 0, 1, 2)
        
        account_layout.addWidget(add_account_group)
        
        # Account list
        account_list_group = QGroupBox("Saved Accounts")
        account_list_layout = QVBoxLayout(account_list_group)
        
        self.account_list = QTableWidget()
        self.account_list.setColumnCount(3)
        self.account_list.setHorizontalHeaderLabels(["Account Name", "Username", "Status"])
        self.account_list.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
        account_list_layout.addWidget(self.account_list)
        
        self.remove_account_btn = QPushButton("Remove Selected Account")
        account_list_layout.addWidget(self.remove_account_btn)
        
        account_layout.addWidget(account_list_group)
        account_layout.addStretch()
        
        splitter.addWidget(account_widget)
        
        # Right panel - Auto-betting settings
        betting_widget = QWidget()
        betting_layout = QVBoxLayout(betting_widget)
        
        # Auto-betting settings
        auto_betting_group = QGroupBox("Auto-Betting Settings")
        auto_betting_layout = QGridLayout(auto_betting_group)
        
        auto_betting_layout.addWidget(QLabel("Active Account:"), 0, 0)
        self.active_account_combo = QComboBox()
        auto_betting_layout.addWidget(self.active_account_combo, 0, 1)
        
        auto_betting_layout.addWidget(QLabel("Default Stake ($):"), 1, 0)
        self.default_stake_input = QDoubleSpinBox()
        self.default_stake_input.setRange(1.0, 1000.0)
        self.default_stake_input.setValue(10.0)
        auto_betting_layout.addWidget(self.default_stake_input, 1, 1)
        
        auto_betting_layout.addWidget(QLabel("Bet Delay (seconds):"), 2, 0)
        self.bet_delay_input = QSpinBox()
        self.bet_delay_input.setRange(1, 60)
        self.bet_delay_input.setValue(5)
        auto_betting_layout.addWidget(self.bet_delay_input, 2, 1)
        
        betting_layout.addWidget(auto_betting_group)
        
        # Odds monitoring
        odds_group = QGroupBox("Live Odds Monitoring")
        odds_layout = QVBoxLayout(odds_group)
        
        self.odds_status_label = QLabel("Status: ready for monitoring")
        odds_layout.addWidget(self.odds_status_label)
        
        self.start_monitoring_btn = QPushButton("Start Monitoring")
        self.start_monitoring_btn.setEnabled(True)
        odds_layout.addWidget(self.start_monitoring_btn)
        
        self.stop_monitoring_btn = QPushButton("Stop Monitoring")
        self.stop_monitoring_btn.setEnabled(False)
        odds_layout.addWidget(self.stop_monitoring_btn)
        
        betting_layout.addWidget(odds_group)
        betting_layout.addStretch()
        
        splitter.addWidget(betting_widget)
        splitter.setSizes([400, 400])
        
        self.tab_widget.addTab(tab, "TAB Integration")
    
    def create_settings_tab(self):
        """Create the settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Settings & Configuration")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setMaximumHeight(30)
        title.setContentsMargins(0, 5, 0, 5)
        layout.addWidget(title)
        
        # AI Settings
        ai_group = QGroupBox("AI Pricing Settings")
        ai_layout = QGridLayout(ai_group)
        
        ai_layout.addWidget(QLabel("Market Shaping (%):"), 0, 0)
        self.market_shaping_input = QSpinBox()
        self.market_shaping_input.setRange(100, 200)
        self.market_shaping_input.setValue(130)
        ai_layout.addWidget(self.market_shaping_input, 0, 1)
        
        ai_layout.addWidget(QLabel("Minimum Price:"), 1, 0)
        self.min_price_input = QDoubleSpinBox()
        self.min_price_input.setRange(1.01, 10.0)
        self.min_price_input.setValue(1.50)
        ai_layout.addWidget(self.min_price_input, 1, 1)
        
        ai_layout.addWidget(QLabel("Maximum Price:"), 2, 0)
        self.max_price_input = QDoubleSpinBox()
        self.max_price_input.setRange(10.0, 100.0)
        self.max_price_input.setValue(50.0)
        ai_layout.addWidget(self.max_price_input, 2, 1)
        
        layout.addWidget(ai_group)
        
        # Data Settings
        data_group = QGroupBox("Data Collection Settings")
        data_layout = QGridLayout(data_group)
        
        # Auto-scrape functionality removed
        
        data_layout.addWidget(QLabel("Cache form data (days):"), 0, 0)
        self.cache_days_input = QSpinBox()
        self.cache_days_input.setRange(1, 30)
        self.cache_days_input.setValue(7)
        data_layout.addWidget(self.cache_days_input, 0, 1)
        
        layout.addWidget(data_group)
        
        # Save settings button
        save_settings_btn = QPushButton("Save Settings")
        save_settings_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_settings_btn)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Settings")
    
    def setup_connections(self):
        """Setup signal connections"""
        # Race analysis buttons
        self.scrape_form_btn.clicked.connect(self.scrape_form_data)
        self.get_tab_odd_btn.clicked.connect(self.get_tab_odd)
        self.generate_ai_price_btn.clicked.connect(self.generate_ai_prices)
        self.save_prices_btn.clicked.connect(self.save_my_prices)
        
        # Connect race items list selection
        self.race_items_list.itemClicked.connect(self.on_race_item_selected)
        
        # TAB integration buttons
        self.add_account_btn.clicked.connect(self.add_tab_account)
        self.remove_account_btn.clicked.connect(self.remove_tab_account)
        self.start_monitoring_btn.clicked.connect(self.start_odds_monitoring)
        self.stop_monitoring_btn.clicked.connect(self.stop_odds_monitoring)
        
        # Connect tab change signal to load accounts when TAB Integration tab is selected
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
    
    def on_tab_changed(self, index: int):
        """Handle tab change events"""
        tab_name = self.tab_widget.tabText(index)
        
        if tab_name == "TAB Integration":
            # Load TAB accounts when TAB Integration tab is selected
            self.load_tab_accounts()
            self.load_active_accounts_combo()
        elif tab_name == "Betting Tracker":
            # Refresh betting tracker when selected
            if hasattr(self, 'betting_tracker'):
                # The betting tracker will refresh automatically when needed
                pass
        elif tab_name == "Results Analysis":
            # Results Analysis tab - no automatic loading, user must click "Load Results"
            pass

    def on_race_selected(self, race_id: int, race_data: dict):
        """Handle race selection from calendar"""
        self.current_race_id = race_id
        self.current_horses = []
        
        # Clear race items list
        self.race_items_list.clear()
        
        # Update race details
        self.race_date_label.setText(f"Date: {race_data['race_date']}")
        self.race_meeting_label.setText(f"Meeting: {race_data['track_name']}")
        self.race_number_label.setText(f"Type: {race_data['race_type']}")
        self.race_name_label.setText(f"Time: {race_data['race_time']}")
        self.race_code_label.setText(f"Code: {race_data['meeting_code']}")
        
        # Enable buttons
        self.scrape_form_btn.setEnabled(True)
        self.get_tab_odd_btn.setEnabled(True)
        self.generate_ai_price_btn.setEnabled(True)
        self.save_prices_btn.setEnabled(True)
        
        # Load horses for this race
        self.load_horses_for_race(race_id)
    
    def save_settings(self):
        """Save settings to database"""
        try:
            # AI Settings
            self.db_manager.save_setting('market_shaping', str(self.market_shaping_input.value()))
            self.db_manager.save_setting('min_price', str(self.min_price_input.value()))
            self.db_manager.save_setting('max_price', str(self.max_price_input.value()))
            
            # Data Settings
            # Auto-scrape setting removed
            self.db_manager.save_setting('cache_days', str(self.cache_days_input.value()))
            
            # Show success message
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.information(self, "Settings Saved", "Settings have been saved successfully!")
            
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Error", f"Failed to save settings: {str(e)}")
    
    def load_settings(self):
        """Load settings from database"""
        try:
            # AI Settings
            market_shaping = int(self.db_manager.get_setting('market_shaping', '130'))
            min_price = float(self.db_manager.get_setting('min_price', '1.50'))
            max_price = float(self.db_manager.get_setting('max_price', '50.0'))
            
            self.market_shaping_input.setValue(market_shaping)
            self.min_price_input.setValue(min_price)
            self.max_price_input.setValue(max_price)
            
            # Data Settings
            cache_days = int(self.db_manager.get_setting('cache_days', '7'))
            self.cache_days_input.setValue(cache_days)
            
        except Exception as e:
            print(f"Error loading settings: {str(e)}")
            # Use default values if loading fails
                      
    def load_horses_for_race(self, race_id: int):
        """Load horses for the selected race"""
        horses = self.db_manager.get_horses_for_race(race_id)
        self.current_horses = horses
        
        # Populate race items list if we have horses
        if horses:
            self.populate_race_items_list(horses)
        else:
            # If no horses found, try to load from all horses in database
            self.load_race_items_from_database()
        
        # Populate horse table with all horses initially
        self.refresh_horse_table()
    
    def scrape_form_data(self):
        """Scrape form data for the selected race using real harness.org.au data"""
        try:
            meeting_code = self.race_code_label.text()
            
            # Check if race has meeting code
            if not meeting_code:
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Error", "Race missing meeting code - cannot scrape form data")
                return
            
            # Update status
            self.scrape_form_btn.setText("Scraping...")
            self.scrape_form_btn.setEnabled(False)
            
            # Scrape form data using real URL
            horses_data = self.form_scraper.scrape_horses_field(meeting_code)
            
            if horses_data:
                # Save horses to database
                for horse_data in horses_data:
                    horse_data['race_id'] = self.current_race_id
                
                # Populate race items list
                self.populate_race_items_list(horses_data)
                
                # Enable other buttons
                self.get_tab_odd_btn.setEnabled(True)
                self.generate_ai_price_btn.setEnabled(True)
                self.save_prices_btn.setEnabled(True)
                
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.information(self, "Success", f"Scraped {len(horses_data)} horses from {meeting_code} successfully!")
            else:
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "No Data", f"No horse data found for meeting {meeting_code}")
            
            self.refresh_horse_table()
            self.load_race_items_from_database()
                
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Error", f"Failed to scrape form data: {str(e)}")
        finally:
            # Reset button
            self.scrape_form_btn.setText("Scrape Form Data")
            self.scrape_form_btn.setEnabled(True)
    
    def get_tab_odd(self):
        """Get Tab Odd for all horses"""
               
        if not self.current_horses:
            # Auto-load horses if none found
            if self.current_race_id:
                self.load_horses_for_race(self.current_race_id)
                if not self.current_horses:
                    QMessageBox.warning(self, "Error", "No horses found for this race.")
                    return
            else:
                QMessageBox.warning(self, "Error", "No race selected.")
                return
        
        meeting_code = self.race_meeting_label.text().split(': ')[1]
        race_number = self.race_number_label.text().split(' ')[1]

        [tab_odd, open_today, tab_odds_state] = self.form_scraper.get_tab_odd(meeting_code, race_number)
        open_todays =[]
        if len(open_today) > 0:
            j = 0
            for i in range(len(tab_odd)):
                if "SCR" in tab_odd[i][1]:
                    open_todays.append(tab_odd[i][1])
                else:
                    open_todays.append(open_today[j])
                    j += 1
        
        if tab_odds_state == 0:
            self.race_bet_label.setText(f"Betting State: finished betting. tab odds are results.")
        elif tab_odds_state == 1:
            self.race_bet_label.setText(f"Betting State: please have betting open on TAB website.")
        elif tab_odds_state == 2:
            self.race_bet_label.setText(f"Betting State: wait for betting to open on TAB website.")
        
        try:
            # Get Tab Odd for each horse
            updated_horses = []

            for i, horse in enumerate(self.current_horses):
          
                # Update horse in database
                if len(open_today) > 0 :
                    self.db_manager.update_horse_open_today(horse['id'], open_todays[i])
                    horse['open_today'] = open_todays[i]
                
                if tab_odds_state == 0:
                    self.db_manager.update_horse_result(horse['id'], tab_odd[i][1])
                    horse['result'] = tab_odd[i][1]
                    
                else:    
                    self.db_manager.update_horse_tab_odd(horse['id'], tab_odd[i][1])
                    horse['tab_odds'] = tab_odd[i][1]
                
                # Update local data
                
                updated_horses.append(horse)
            
            # Update the horse table
            self.current_horses = updated_horses
            self.refresh_horse_table()
            
            QMessageBox.information(self, "Tab Odd", f"Tab odd scraped for {len(updated_horses)} horses!")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to get Tab Odd: {str(e)}")
    
    def generate_ai_prices(self):
        print("Generating AI prices...")
        """Generate AI prices for all horses"""
        if not self.current_horses:
            # Auto-load horses if none found
            if self.current_race_id:
                self.load_horses_for_race(self.current_race_id)
                if not self.current_horses:
                    QMessageBox.warning(self, "Error", "No horses found for this race.")
                    return
            else:
                QMessageBox.warning(self, "Error", "No race selected.")
                return
            
        filter_horses = list(
            filter(lambda h: "SCR" not in str(h["tab_odds"]), self.current_horses)
        )
                    
        last_starts = self.form_scraper.generate_prices(filter_horses)
        race_horses = self.form_scraper.get_horse_data(filter_horses)
        
        # Convert data to DataFrames
        df_horses = pd.DataFrame(race_horses)
        df_races = pd.DataFrame(last_starts)

        # Clean numeric fields
        df_races['start_price'] = df_races['start_price'].replace('[\$,]', '', regex=True).astype(float)
        df_races['place'] = df_races['place'].astype(str).str.extract('(\d+)')[0].astype(float)

        # AI price calculation function
        def compute_ai(horse_name):
            # Get last 5 races for the horse
            races = df_races[df_races['horse_name'] == horse_name].head(5)
            if races.empty:
                return np.nan
            
            # Base AI: average of last race start prices
            avg_price = races['start_price'].mean()
            
            # Place factor: reward better placing (lower place = lower AI)
            avg_place = races['place'].mean()
            place_factor = 1 + (avg_place - 1) / 10  # small adjustment
            
            # Optionally, you could include stakes or mile rate:
            avg_stakes = races['stake'].replace('[\$,]', '', regex=True).astype(float).mean()
            ai_price = avg_price * place_factor * (1 - avg_stakes / 10000)
            
            ai_price = avg_price * place_factor
            return round(max(int(self.min_price_input.value()), ai_price), 1)  # floor at minimum price

        # Apply AI calculation to all horses
        df_horses['AI Price'] = df_horses['horse_name'].apply(compute_ai)

        # Display result
        result = df_horses['AI Price']
        df_horses = pd.DataFrame(result)
        target_stack = int(self.market_shaping_input.value())/100
        raw_stack = (1 / df_horses['AI Price']).sum()
        scale_factor = raw_stack / target_stack
        df_horses['Adjusted AI Price'] = df_horses['AI Price'] * scale_factor
        ai_prices = df_horses['Adjusted AI Price'].round(1)
        
        try:
            updated_horses = []

            # # Predict AI price
            j = 0
            for i, horse in enumerate(self.current_horses):
                if "SCR" in str(horse["tab_odds"]):
                    horse['ai_price'] = horse["tab_odds"]
                    self.db_manager.update_horse_ai_price(horse['id'], horse['ai_price'])
                    updated_horses.append(horse)
                    continue
                    
                horse['ai_price'] = round(ai_prices[j], 1)
                j += 1
                self.db_manager.update_horse_ai_price(horse['id'], horse['ai_price'])
                
                updated_horses.append(horse)
            
            # Update the horse table
            self.current_horses = updated_horses
            self.refresh_horse_table()
            QMessageBox.information(self, "AI Pricing", f"AI prices generated for {len(updated_horses)} horses!")
        
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to get Tab Odd: {str(e)}")
        
    
    def refresh_horse_table(self):
        """Refresh the horse table with current horse data"""
        if not self.current_horses:
            return
        
        # Clear existing table
        self.horse_table.setRowCount(len(self.current_horses))
        
        for row, horse in enumerate(self.current_horses):
            # Horse name
            self.horse_table.setItem(row, 0, QTableWidgetItem(horse['horse_name']))
            
            # Driver
            self.horse_table.setItem(row, 1, QTableWidgetItem(horse.get('driver_name', '')))
            
            # Trainer
            self.horse_table.setItem(row, 2, QTableWidgetItem(horse.get('trainer_name', '')))
            
            # Open Today
            open_today = horse.get('open_today')
            open_today_item = QTableWidgetItem(f"{open_today}" if open_today else "")
            open_today_item.setFlags(open_today_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.horse_table.setItem(row, 3, open_today_item)
            
            # Tab Odd
            tab_odd = horse.get('tab_odds')
            tab_odd_item = QTableWidgetItem(f"{tab_odd}" if tab_odd else "")
            tab_odd_item.setFlags(tab_odd_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.horse_table.setItem(row, 4, tab_odd_item)
            
            # AI Price
            ai_price = horse.get('ai_price')
            ai_price_item = QTableWidgetItem(f"{ai_price}" if ai_price else "")
            ai_price_item.setFlags(ai_price_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.horse_table.setItem(row, 5, ai_price_item)
            
            # Result Price
            result_price = horse.get('result')
            result_price_item = QTableWidgetItem(f"{result_price}" if result_price else "")
            result_price_item.setFlags(result_price_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.horse_table.setItem(row, 6, result_price_item)
            
            # My Price (editable)
            my_price = horse.get('my_price')
            my_price_item = QTableWidgetItem(f"{my_price:.2f}" if my_price else "")
            self.horse_table.setItem(row, 7, my_price_item)
            
            # Bet flag (checkbox)
            bet_checkbox = QCheckBox()
            bet_checkbox.setChecked(horse.get('bet_flag', False))
            bet_checkbox.stateChanged.connect(lambda state, h_id=horse['id']: 
                                            self.update_horse_bet_flag(h_id, state == Qt.CheckState.Checked.value))
            self.horse_table.setCellWidget(row, 8, bet_checkbox)
    
    def save_my_prices(self):
        """Save user's prices to database"""
        if not self.current_race_id:
            QMessageBox.warning(self, "Error", "Please select a meeting from the calendar first")
            return
        
        if len(self.current_horses) == 0:
            QMessageBox.warning(self, "Error", "Please select a race item")
            return

        for row in range(self.horse_table.rowCount()):
            horse_id = self.current_horses[row]['id']
            my_price_text = self.horse_table.item(row, 7).text()
            
            try:
                my_price = float(my_price_text) if my_price_text else None
                if my_price:
                    self.db_manager.update_horse_price(horse_id, my_price)
                    self.current_horses[row]['my_price'] = my_price

            except ValueError:
                continue
        
        QMessageBox.information(self, "Saved", "Your prices have been saved!")
    
    def update_horse_bet_flag(self, horse_id: int, bet_flag: bool):
        """Update bet flag for a horse"""
        self.db_manager.update_horse_bet_flag(horse_id, bet_flag)
    
    def populate_race_items_list(self, horses_data: list):
        """Populate the race items list with scraped race data"""
        # Clear existing items
        self.race_items_list.clear()
        
        if not horses_data:
            return
        
        # Group horses by race number to get unique races
        races = {}

        for horse in horses_data:
            race_number = horse.get('race_number', 'Unknown')
            if race_number not in races:
                races[race_number] = {
                    'race_number': race_number,
                    'race_name': horse.get('race_name', f'Race {race_number}'),
                    'race_time': horse.get('race_time', ''),
                    'distance': horse.get('distance', ''),
                    'horse_count': 0
                }
            races[race_number]['horse_count'] += 1
    
    def load_race_items_from_database(self):
        """Load race items from all horses in the database"""
        try:
            # Get all horses from database (not filtered by race_id)
            all_horses = self.db_manager.get_all_horses()
            meeting_code = meeting_code = self.race_code_label.text()
            if meeting_code == 'Code: Not selected':
                QMessageBox.warning(self, "Error", "Please select a meeting from the calendar first")
                return
            
            if all_horses:
                # Group horses by race_id and race_number
                races = {}
                for horse in all_horses:
                    race_id = horse.get('race_id')
                    race_number = horse.get('race_number', 'Unknown')
                    
                    if race_id.lower() in meeting_code.lower():
                        key = f"{race_id}_{race_number}"
                        if key not in races:
                            races[key] = {
                                'race_id': race_id,
                                'race_number': race_number,
                                'race_name': horse.get('race_name', f'Race {race_number}'),
                                'race_time': horse.get('race_time', ''),
                                'distance': horse.get('distance', ''),
                                'horse_count': 0
                            }
                        races[key]['horse_count'] += 1
                
                # Add races to the list
                for key in sorted(races.keys()):
                    race = races[key]
                    
                    # Create display text
                    race_text = f"Race {race['race_number']}: {race['race_name']}"
                    if race['race_time']:
                        race_text += f" - {race['race_time']}"
                    if race['distance']:
                        race_text += f" ({race['distance']})"
                    
                    # Create list item
                    item = QListWidgetItem(race_text)
                    item.setData(Qt.ItemDataRole.UserRole, race)
                    self.race_items_list.addItem(item)
                
                # Select first race by default
                if self.race_items_list.count() > 0:
                    self.race_items_list.setCurrentRow(0)
                    
        except Exception as e:
            print(f"Error loading race items from database: {str(e)}")
    
    def on_race_item_selected(self, item: QListWidgetItem):
        """Handle race item selection from the race items list"""
        race_data = item.data(Qt.ItemDataRole.UserRole)
        if race_data:
            # Update race details display
            self.race_number_label.setText(f"Race: {race_data['race_number']}")
            self.race_name_label.setText(f"Name: {race_data['race_name']}")
            
            # Load horses for the selected race
            self.load_horses_for_selected_race(race_data['race_number'])
    
    def load_horses_for_selected_race(self, race_number: str):
        """Load horses for the selected race number"""
        race_data = self.race_items_list.currentItem().data(Qt.ItemDataRole.UserRole)
        
        if not race_data:
            return
        
        race_id = race_data.get('race_id')
        if( race_data == None ):
            race_data = self.race_code_label.text()
        
        # Get horses from database for this race
        horses = self.db_manager.get_horses_for_race(race_id)
        
        # Filter horses by race number
        filtered_horses = [horse for horse in horses if horse.get('race_number') == race_number]
        
        if filtered_horses:
            # Update current horses with filtered list
            self.current_horses = filtered_horses
            self.refresh_horse_table()
        else:
            # Clear horse table if no horses found
            self.horse_table.setRowCount(0)
            self.current_horses = []
    
    def add_tab_account(self):
        """Add a new TAB account"""
        account_name = self.account_name_input.text().strip()
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        
        if not all([account_name, username, password]):
            QMessageBox.warning(self, "Error", "Please fill in all fields")
            return
        
        try:
            self.db_manager.add_tab_account(account_name, username, password)
            QMessageBox.information(self, "Success", "TAB account added successfully!")
            
            # Clear inputs
            self.account_name_input.clear()
            self.username_input.clear()
            self.password_input.clear()
            
            # Refresh account list and combo box
            self.load_tab_accounts()
            self.load_active_accounts_combo()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add account: {str(e)}")
    
    def remove_tab_account(self):
        """Remove selected TAB account"""
        current_row = self.account_list.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Error", "Please select an account to remove")
            return
        
        # Get account ID from the first column (hidden)
        account_id = self.account_list.item(current_row, 0).data(Qt.ItemDataRole.UserRole)
        
        reply = QMessageBox.question(self, "Confirm", "Are you sure you want to remove this account?")
        if reply == QMessageBox.StandardButton.Yes:
            # Remove from database
            self.db_manager.remove_tab_account_item(account_id)
            QMessageBox.information(self, "Success", "Account removed successfully!")
            self.load_tab_accounts()
            self.load_active_accounts_combo()
    
    def load_tab_accounts(self):
        """Load TAB accounts into the list"""
        accounts = self.db_manager.get_tab_accounts()
        
        self.account_list.setRowCount(len(accounts))
        for row, account in enumerate(accounts):
            self.account_list.setItem(row, 0, QTableWidgetItem(account['account_name']))
            self.account_list.setItem(row, 1, QTableWidgetItem(account['username']))
            self.account_list.setItem(row, 2, QTableWidgetItem("Active" if account['is_active'] else "Inactive"))
            
            # Store account ID in first item
            self.account_list.item(row, 0).setData(Qt.ItemDataRole.UserRole, account['id'])
    
    def load_active_accounts_combo(self):
        """Load TAB accounts into the active account combo box"""
        accounts = self.db_manager.get_tab_accounts()
        
        # Clear existing items
        self.active_account_combo.clear()
        
        # Add all accounts to combo box (not just active ones)
        for account in accounts:
            status = "Active" if account['is_active'] else "Inactive"
            self.active_account_combo.addItem(f"{account['account_name']} ({account['username']}) - {status}", account['id'])
        
        # If no accounts, add a placeholder
        if self.active_account_combo.count() == 0:
            self.active_account_combo.addItem("No accounts available", None)
    
    def get_selected_account(self):
        """Get the currently selected active account"""
        current_index = self.active_account_combo.currentIndex()
        if current_index >= 0:
            account_id = self.active_account_combo.itemData(current_index)
            if account_id:
                return account_id
        return None
    
    def start_odds_monitoring(self):
        # self.db_manager.add_bet(bet_data)
        bet_data = {}
        
        meeting_code = self.race_code_label.text()
        if meeting_code == 'Code: Not selected':
            QMessageBox.warning(self, "Error", "Please select a meeting")
            return

        current_row = self.race_items_list.currentRow()
        if current_row == 0:
            QMessageBox.warning(self, "Error", "Please select a race Item")
            return
        
        my_price_flag = 0
        for row in range(self.horse_table.rowCount()):
            my_price = self.current_horses[row]['my_price']
            if my_price != None:
                my_price_flag = 1
                bet_data = self.current_horses[row]
        
        if my_price_flag == 0:
            QMessageBox.warning(self, "Error", "Please input my price at lest one")
            return


        """Start monitoring TAB odds"""
        try:
            # Check if an account is selected
            selected_account = self.get_selected_account()
            if not selected_account:
                QMessageBox.warning(self, "Error", "Please select an active account first")
                return
            
            account_name = self.active_account_combo.currentText().split(' ')[0]
            account_pwd = self.db_manager.get_tab_password(selected_account)
            meeting_code = self.race_meeting_label.text().split(': ')[1]
            
            meeting_name = meeting_code
            race_number = bet_data['race_number']
            my_price = bet_data['my_price']
            horse_name = bet_data['horse_name']
            
            with SB(uc=True, headless=False) as sb:
                # 1. Open the TAB homepage
                sb.maximize_window()
                sb.open("https://login.tab.com.au/login")

                # 2. Wait for login form to appear
                sb.wait_for_element_visible("input[data-testid='username-input']", timeout=20)

                # 3. Fill in login details
                sb.type("input[data-testid='username-input']", account_name)
                sb.type("input[data-testid='password-input']", account_pwd)

                # 4. Click the login button
                sb.click("button[data-testid='login-button']")

                # 5. Wait for login
                sb.sleep(5)

                # 7. Handle multi-account modal quickly
                if sb.is_element_visible("div[data-testid='multi-account-modal']"):
                    print("⚡ Multi-account modal detected.")

                    if account_name == "1308755":
                        print("👉 Selecting NSW account")
                        sb.click("h2[data-testid='multi-account-jurisdiction-1308755']")
                    elif account_name == "3100228":
                        print("👉 Selecting QLD account")
                        sb.click("h2[data-testid='multi-account-jurisdiction-3100228']")
                    else:
                        print(f"⚠️ Unknown account: {account_name}")

                    print("✅ Account selected successfully")
                else:
                    print("ℹ️ No multi-account modal appeared.")

                sb.sleep(5)
                # 8. Verify logged in successfully
                # --- STOP if Quick Deposit modal appears ---
                try:
                    if sb.is_text_visible("Quick Deposit"):
                        sb.save_screenshot("modal_detected.png")  # for proof
                        sb.driver.quit()   # closes browser + ends script immediately
                        QMessageBox.information(self, "Quick Deposit modal appeared.", " You could deposit money. but for safety, I will stop the automation now.")
                except Exception:
                    # If modal not visible, continue as normal
                    pass
                
                sb.wait_for_element_visible("a[data-testid='navigation-tile-today-s-harness']", timeout=20)
                sb.click("a[data-testid='navigation-tile-today-s-harness']")
                print("🎯 Clicked 'Today's Harness'")
                
                # 9. Navigate to the Racing section
                sb.wait_for_element_visible('[data-testid="meeting"]', timeout=20)
                soup = BeautifulSoup(sb.get_page_source(), "html.parser")
                meetings = soup.select('[data-testid="meeting"]')

                for idx, meeting in enumerate(meetings):
                    name = meeting.select_one("h3").get_text(strip=True)

                    if name.lower() in meeting_name.lower():
                        race_blocks = soup.select('div._1xxbwka')  # race list blocks
                        if idx < len(race_blocks):
                            races = race_blocks[idx].select('a[data-testid="race"]')
                            for race in races:
                                race_num = race.select_one("h3").get_text(strip=True).replace("R", "")
                                if race_num == str(race_number):
                                    # Click the race link using SeleniumBase
                                    race_selector = f'a[data-testid="race"][href="{race["href"]}"]'
                                    sb.js_click(race_selector)
                                    print('clicked this one race')
                                    break
                        break
                
                sb.sleep(10)
                
                # perform bet on race table
                sb.wait_for_element_visible("div.runner-name", timeout=30)
                sb.wait_for_element_visible("div.animate-odd", timeout=30)
                sb.sleep(1)

                # Get all runner names
                runner_names = sb.find_elements("//div[@class='runner-name']")
                total_odds = sb.find_elements("//div[@class='animate-odd']")
                odds_per_runner = len(total_odds) // len(runner_names)

                found = False
                for i, name_elem in enumerate(runner_names):
                    name = name_elem.text.strip()
                    if name.lower() in horse_name.lower():
                        print(f"✅ Found {name} at index {i+1}")

                        # Pick the first odds for this horse
                        first_index = i * odds_per_runner + 1
                        odd_selector = f"(//div[@class='animate-odd'])[position()={first_index}]"
                        sb.scroll_to(odd_selector)
                        sb.click(odd_selector)
                        print(f"🎯 WIN odds for {name} = {sb.get_text(odd_selector)}")
                        found = True
                        break

                if not found:
                    print(f"⚠️ Horse {horse_name} not found!")
                    
                # Wait until the stake input is visible
                sb.wait_for_element_visible("input[data-test-stake-input]", timeout=10)
                sb.type("input[data-test-stake-input]", my_price)
                print(f"💰 Entered stake {my_price}")
                
                # Wait for the Bet Now button to be clickable
                sb.wait_for_element_clickable("button[data-id='bet-now']", timeout=10)
                sb.click("button[data-id='bet-now']")
                print("🎯 Bet Now button clicked!")
                
                # 3️⃣ Click Submit to confirm bet
                sb.wait_for_element_clickable("button[data-id='submit-bet']", timeout=10)
                sb.click("button[data-id='submit-bet']")
                print(f"✅ Bet placed successfully with stake {my_price}")
                    
            
            # Enable/disable buttons
            self.start_monitoring_btn.setEnabled(False)
            self.stop_monitoring_btn.setEnabled(True)
            
            QMessageBox.information(self, "Success", "You have successfully bet on the race.")
            # Update status
            account_name = self.active_account_combo.currentText()
            self.odds_status_label.setText(f"Status: Monitoring TAB odds for {account_name}...")
            self.odds_status_label.setStyleSheet("color: green;")
            
            print(f"TAB odds monitoring started for account: {account_name}")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to start monitoring: {str(e)}")
    
    def stop_odds_monitoring(self):
        """Stop monitoring TAB odds"""
        try:
            # Enable/disable buttons
            self.start_monitoring_btn.setEnabled(True)
            self.stop_monitoring_btn.setEnabled(False)
            
            # Update status
            self.odds_status_label.setText("Status: Monitoring stopped")
            self.odds_status_label.setStyleSheet("color: red;")
            
            print("TAB odds monitoring stopped")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to stop monitoring: {str(e)}")