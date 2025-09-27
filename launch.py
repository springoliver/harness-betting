#!/usr/bin/env python3
"""
Launcher script for Harness AI Punter
This script sets up sample data and launches the application
"""

import sys
import os
from datetime import date, timedelta

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def main():
    """Main launcher function"""
    print("Harness AI Punter - Launcher")
    print("=" * 40)
    
    try:
        
        # Import and run the main application
        from main import main as run_app
        run_app()
        
    except Exception as e:
        print(f"Error launching application: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
