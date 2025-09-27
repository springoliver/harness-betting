"""
Race Calendar Widget for displaying and navigating Australian harness racing meetings
"""

from datetime import datetime, timedelta, date
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QCalendarWidget, 
    QListWidget, QListWidgetItem, QLabel, QPushButton,
    QGroupBox, QGridLayout, QSplitter
)
from PyQt6.QtCore import Qt, pyqtSignal, QDate
from PyQt6.QtGui import QFont
from .database import DatabaseManager

class RaceCalendarWidget(QWidget):
    """Widget for displaying race calendar and navigation"""
    
    race_selected = pyqtSignal(int, dict)  # race_id, race_data
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        self.current_date = datetime.now().date()
        self.races_by_date = {}
        
        self.setup_ui()
        self.setup_connections()
        self.load_races_for_date(self.current_date)
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Australian Harness Racing Calendar")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title.setMaximumHeight(25)
        title.setContentsMargins(0, 2, 0, 2)
        layout.addWidget(title)
        
        # Create splitter for calendar and race list
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)
        
        # Left panel - Calendar
        calendar_widget = QWidget()
        calendar_layout = QVBoxLayout(calendar_widget)
        
        # Calendar
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setMaximumDate(QDate.currentDate().addDays(30))  # Show next 30 days
        self.calendar.setMinimumDate(QDate.currentDate().addDays(-7))  # Show last 7 days
        calendar_layout.addWidget(self.calendar)
        
        # Date navigation buttons
        nav_layout = QHBoxLayout()
        
        self.prev_day_btn = QPushButton("← Previous Day")
        self.next_day_btn = QPushButton("Next Day →")
        self.today_btn = QPushButton("Today")
        
        nav_layout.addWidget(self.prev_day_btn)
        nav_layout.addWidget(self.today_btn)
        nav_layout.addWidget(self.next_day_btn)
        nav_layout.addStretch()
        
        calendar_layout.addLayout(nav_layout)
        calendar_layout.addStretch()
        
        splitter.addWidget(calendar_widget)
        
        # Right panel - Race list
        race_widget = QWidget()
        race_layout = QVBoxLayout(race_widget)
        
        # Selected date info
        self.date_label = QLabel("Selected Date: Today")
        self.date_label.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        self.date_label.setMaximumHeight(20)
        self.date_label.setContentsMargins(0, 2, 0, 2)
        race_layout.addWidget(self.date_label)
        
        # Race list
        self.race_list = QListWidget()
        self.race_list.setAlternatingRowColors(True)
        race_layout.addWidget(self.race_list)
        
        # Race details
        details_group = QGroupBox("Race Details")
        details_group.setMaximumHeight(80)
        details_layout = QGridLayout(details_group)
        
        self.race_track_label = QLabel("Track: Not selected")
        self.race_type_label = QLabel("Race: Not selected")
        self.race_time_label = QLabel("Name: Not selected")
        
        details_layout.addWidget(self.race_track_label, 0, 0)
        details_layout.addWidget(self.race_type_label, 0, 1)
        details_layout.addWidget(self.race_time_label, 1, 0)
        
        race_layout.addWidget(details_group)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.scrape_meeting_btn = QPushButton("Scrape Meeting")
        self.scrape_meeting_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; font-weight: bold; }")
        self.scrape_meeting_btn.clicked.connect(self.scrape_all_meeting)
        
        self.refresh_races_btn = QPushButton("Refresh Races")
        self.refresh_races_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; }")
        self.refresh_races_btn.clicked.connect(self.refresh_current_date)
        
        button_layout.addWidget(self.scrape_meeting_btn)
        button_layout.addWidget(self.refresh_races_btn)
        button_layout.addStretch()
        
        race_layout.addLayout(button_layout)
        
        splitter.addWidget(race_widget)
        splitter.setSizes([300, 500])
    
    def setup_connections(self):
        """Setup signal connections"""
        self.calendar.selectionChanged.connect(self.on_date_selected)
        self.race_list.itemClicked.connect(self.on_race_selected)
        
        self.prev_day_btn.clicked.connect(self.go_to_previous_day)
        self.next_day_btn.clicked.connect(self.go_to_next_day)
        self.today_btn.clicked.connect(self.go_to_today)
        
        # Button connections removed - races load automatically
    
    def on_date_selected(self):
        """Handle date selection from calendar"""
        qdate = self.calendar.selectedDate()
        selected_date = date(qdate.year(), qdate.month(), qdate.day())
        self.current_date = selected_date
        self.update_date_label()
        self.load_races_for_date(selected_date)
    
    def on_race_selected(self, item: QListWidgetItem):
        """Handle race selection from list"""
        race_data = item.data(Qt.ItemDataRole.UserRole)
        if race_data:
            self.update_race_details(race_data)
            self.race_selected.emit(race_data['id'], race_data)
    
    def go_to_previous_day(self):
        """Go to previous day"""
        current_date = self.calendar.selectedDate()
        previous_date = current_date.addDays(-1)
        self.calendar.setSelectedDate(previous_date)
    
    def go_to_next_day(self):
        """Go to next day"""
        current_date = self.calendar.selectedDate()
        next_date = current_date.addDays(1)
        self.calendar.setSelectedDate(next_date)
    
    def go_to_today(self):
        """Go to today's date"""
        self.calendar.setSelectedDate(QDate.currentDate())
    
    # Removed load_races_for_selected_date and refresh_current_date methods
    # Races now load automatically on date selection
    
    def load_races_for_date(self, date: datetime.date):
        """Load races for a specific date"""
        date_str = date.strftime('%Y-%m-%d')
        
        # Get races from database first
        races = self.db_manager.get_races_by_date(date_str)
        
        # Store races for this date
        self.races_by_date[date_str] = races
        
        # Update race list
        self.race_list.clear()
        
        if not races:
            item = QListWidgetItem("No races found for this date")
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.race_list.addItem(item)
        else:
            # Group races by track
            tracks = {}
            for race in races:
                track = race['track_name']
                if track not in tracks:
                    tracks[track] = []
                tracks[track].append(race)
            
            # Add races to list
            for track_name in sorted(tracks.keys()):
                # Add track header
                track_item = QListWidgetItem(f"🏁 {track_name}")
                track_item.setFlags(track_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                track_item.setBackground(Qt.GlobalColor.lightGray)
                self.race_list.addItem(track_item)
                
                # Add races for this track
                for race in sorted(tracks[track_name], key=lambda x: x['race_type']):
                    race_text = f"  Meeting:   {race['race_type']}"
                    if race.get('race_time'):
                        race_text += f":   {race['race_time']}"
                 
                    
                    item = QListWidgetItem(race_text)
                    item.setData(Qt.ItemDataRole.UserRole, race)
                    self.race_list.addItem(item)
        
        # Update date label
        self.update_date_label()
    
    def scrape_all_meeting(self):
        """Scrape meeting data for the currently selected date using Selenium"""
        try:
            from PyQt6.QtWidgets import QMessageBox
            
            # Get the selected date
            qdate = self.calendar.selectedDate()
            selected_date = date(qdate.year(), qdate.month(), qdate.day())
            date_str = selected_date.strftime('%Y-%m-%d')
            
            # Update button state
            self.scrape_meeting_btn.setText("Scraping...")
            self.scrape_meeting_btn.setEnabled(False)
            
            # Clear existing races for this date from database
            self.db_manager.clear_races_for_date()
            
            # Use Selenium to scrape meeting data
            from .form_scraper import FormScraper
            scraper = FormScraper()
            
            print(f"Starting scraping for {date_str}...")
            meetings = scraper.scrape_meeting_all()
            
            if meetings:
                # Convert meetings to individual races and save to database
                races_added = 0
                for meeting in meetings:
                 
                    race_data = {
                        'race_date': meeting[1],
                        'track_name': meeting[0],
                        'race_type': meeting[2],
                        'race_time': meeting[3],
                        'meeting_code': meeting[4],
                    }
                    self.db_manager.add_race(race_data)
                    races_added += 1
                
                # Reload races in the UI
                self.load_races_for_date(selected_date)
                
                QMessageBox.information(self, "Scraping Complete", 
                                      f"Successfully scraped {races_added}")
            else:
                QMessageBox.warning(self, "No Data", 
                                  f"No meeting data found for {selected_date.strftime('%A, %B %d, %Y')}")
            
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Scraping Error", f"Failed to scrape meeting data: {str(e)}")
            print(f"Scraping error: {str(e)}")
        finally:
            # Reset button state
            self.scrape_meeting_btn.setText("Scrape Meeting")
            self.scrape_meeting_btn.setEnabled(True)
    
    def refresh_current_date(self):
        """Refresh races for the currently selected date"""
        try:
            from PyQt6.QtWidgets import QMessageBox
            
            # Get the selected date
            qdate = self.calendar.selectedDate()
            selected_date = date(qdate.year(), qdate.month(), qdate.day())
            
            # Update button state
            self.refresh_races_btn.setText("Refreshing...")
            self.refresh_races_btn.setEnabled(False)
            
            # Reload races for the selected date
            self.load_races_for_date(selected_date)
            
            QMessageBox.information(self, "Refresh Complete", 
                                  f"Races refreshed for {selected_date.strftime('%A, %B %d, %Y')}")
            
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Refresh Error", f"Failed to refresh races: {str(e)}")
        finally:
            # Reset button state
            self.refresh_races_btn.setText("Refresh Races")
            self.refresh_races_btn.setEnabled(True)
    
    def update_date_label(self):
        """Update the date label"""
        date_str = self.current_date.strftime('%A, %B %d, %Y')
        self.date_label.setText(f"Selected Date: {date_str}")
    
    def update_race_details(self, race_data: dict):
        """Update race details display"""
        self.race_track_label.setText(f"Meeting: {race_data['track_name']}")
        self.race_type_label.setText(f"Race Type: {race_data['race_type']}")
        self.race_time_label.setText(f"Race Time: {race_data['race_time']}")
    