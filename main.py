#!/usr/bin/env python3
"""
Harness Race Betting - AI Driven System
Main application entry point
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from src.main_window import MainWindow
from src.database import DatabaseManager

def main():
    """Main application entry point"""
    # High DPI scaling is enabled by default in PyQt6
    # No need to set deprecated attributes
    
    app = QApplication(sys.argv)
    app.setApplicationName("Harness AI Punter")
    app.setApplicationVersion("1.0.0")
    
    # Initialize database
    db_manager = DatabaseManager()
    db_manager.initialize_database()
    
    # Create and show main window
    window = MainWindow(db_manager)
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
