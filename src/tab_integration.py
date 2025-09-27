"""
TAB Integration for account management and automated betting
"""

import time
import json
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime

class TABIntegration:
    """Handles TAB account integration and automated betting"""
    
    def __init__(self):
        self.driver = None
        self.is_logged_in = False
        self.current_account = None
        self.betting_enabled = False
        self.monitoring_active = False
        
        # Betting settings
        self.default_stake = 10.0
        self.bet_delay = 5
        self.manual_confirm = True
        
        # Rate limiting
        self.last_bet_time = 0
        self.min_bet_interval = 2.0  # Minimum 2 seconds between bets
    
    def setup_driver(self):
        """Setup Chrome WebDriver with appropriate options"""
        if self.driver:
            return
        
        chrome_options = Options()
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Run headless for production (comment out for debugging)
        # chrome_options.add_argument("--headless")
        
        try:
            self.driver = webdriver.Chrome(
                service=webdriver.chrome.service.Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        except Exception as e:
            print(f"Error setting up Chrome driver: {str(e)}")
            raise
    
    def login(self, username: str, password: str) -> bool:
        """
        Login to TAB account
        
        Args:
            username: TAB username
            password: TAB password
        
        Returns:
            True if login successful, False otherwise
        """
        try:
            if not self.driver:
                self.setup_driver()
            
            # Navigate to TAB login page
            self.driver.get("https://www.tab.com.au/login")
            
            # Wait for login form
            wait = WebDriverWait(self.driver, 10)
            
            # Find and fill username field
            username_field = wait.until(
                EC.presence_of_element_located((By.NAME, "username"))
            )
            username_field.clear()
            username_field.send_keys(username)
            
            # Find and fill password field
            password_field = self.driver.find_element(By.NAME, "password")
            password_field.clear()
            password_field.send_keys(password)
            
            # Click login button
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            # Wait for login to complete (check for dashboard or error)
            try:
                # Look for successful login indicators
                wait.until(
                    EC.any_of(
                        EC.presence_of_element_located((By.CLASS_NAME, "account-balance")),
                        EC.presence_of_element_located((By.CLASS_NAME, "user-menu")),
                        EC.url_contains("dashboard")
                    )
                )
                
                self.is_logged_in = True
                self.current_account = username
                return True
                
            except TimeoutException:
                # Check for error messages
                error_elements = self.driver.find_elements(By.CLASS_NAME, "error")
                if error_elements:
                    error_text = error_elements[0].text
                    print(f"Login error: {error_text}")
                
                self.is_logged_in = False
                return False
                
        except Exception as e:
            print(f"Login error: {str(e)}")
            self.is_logged_in = False
            return False
    
    def logout(self):
        """Logout from TAB account"""
        try:
            if self.driver and self.is_logged_in:
                # Find and click logout button
                logout_button = self.driver.find_element(By.XPATH, "//a[contains(text(), 'Logout')]")
                logout_button.click()
                
                self.is_logged_in = False
                self.current_account = None
                
        except Exception as e:
            print(f"Logout error: {str(e)}")
    
    def get_account_balance(self) -> Optional[float]:
        """Get current account balance"""
        if not self.is_logged_in:
            return None
        
        try:
            # Look for balance element
            balance_element = self.driver.find_element(By.CLASS_NAME, "account-balance")
            balance_text = balance_element.text
            
            # Extract numeric value
            import re
            balance_match = re.search(r'[\d,]+\.?\d*', balance_text.replace('$', '').replace(',', ''))
            if balance_match:
                return float(balance_match.group())
            
        except Exception as e:
            print(f"Error getting balance: {str(e)}")
        
        return None
    
    def place_bet(self, race_id: str, horse_name: str, bet_type: str, stake: float, odds: float) -> Dict:
        """
        Place a bet on TAB
        
        Args:
            race_id: TAB race ID
            horse_name: Name of horse to bet on
            bet_type: Type of bet (WIN, PLACE, etc.)
            stake: Stake amount
            odds: Odds to bet at
        
        Returns:
            Dictionary with bet result information
        """
        if not self.is_logged_in:
            return {'success': False, 'error': 'Not logged in'}
        
        if not self.betting_enabled:
            return {'success': False, 'error': 'Betting not enabled'}
        
        # Rate limiting
        current_time = time.time()
        if current_time - self.last_bet_time < self.min_bet_interval:
            time.sleep(self.min_bet_interval - (current_time - self.last_bet_time))
        
        try:
            # Navigate to race page
            race_url = f"https://www.tab.com.au/racing/{race_id}"
            self.driver.get(race_url)
            
            # Wait for race page to load
            wait = WebDriverWait(self.driver, 10)
            
            # Find horse in race
            horse_element = self._find_horse_element(horse_name)
            if not horse_element:
                return {'success': False, 'error': f'Horse {horse_name} not found'}
            
            # Click on horse to select
            horse_element.click()
            
            # Select bet type
            bet_type_button = self.driver.find_element(
                By.XPATH, f"//button[contains(text(), '{bet_type}')]"
            )
            bet_type_button.click()
            
            # Enter stake amount
            stake_field = self.driver.find_element(By.NAME, "stake")
            stake_field.clear()
            stake_field.send_keys(str(stake))
            
            # Check if odds are acceptable
            current_odds = self._get_current_odds(horse_name)
            if current_odds and current_odds < odds:
                return {
                    'success': False, 
                    'error': f'Odds dropped to {current_odds}, below required {odds}'
                }
            
            # Place bet
            if self.manual_confirm:
                # Just prepare bet, don't submit
                return {
                    'success': True, 
                    'message': f'Bet prepared for {horse_name} at {odds}',
                    'requires_confirmation': True
                }
            else:
                # Submit bet automatically
                place_bet_button = self.driver.find_element(
                    By.XPATH, "//button[contains(text(), 'Place Bet')]"
                )
                place_bet_button.click()
                
                # Wait for confirmation
                confirmation = wait.until(
                    EC.presence_of_element_located((By.CLASS_NAME, "bet-confirmation"))
                )
                
                self.last_bet_time = time.time()
                
                return {
                    'success': True,
                    'message': f'Bet placed successfully on {horse_name}',
                    'stake': stake,
                    'odds': current_odds or odds
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _find_horse_element(self, horse_name: str):
        """Find horse element on race page"""
        try:
            # Look for horse by name in various possible selectors
            selectors = [
                f"//div[contains(@class, 'horse') and contains(text(), '{horse_name}')]",
                f"//span[contains(text(), '{horse_name}')]",
                f"//td[contains(text(), '{horse_name}')]"
            ]
            
            for selector in selectors:
                try:
                    element = self.driver.find_element(By.XPATH, selector)
                    return element
                except NoSuchElementException:
                    continue
            
            return None
            
        except Exception as e:
            print(f"Error finding horse element: {str(e)}")
            return None
    
    def _get_current_odds(self, horse_name: str) -> Optional[float]:
        """Get current odds for a horse"""
        try:
            # Find odds element for the horse
            odds_element = self.driver.find_element(
                By.XPATH, f"//div[contains(text(), '{horse_name}')]/following-sibling::div[contains(@class, 'odds')]"
            )
            
            odds_text = odds_element.text
            import re
            odds_match = re.search(r'(\d+\.?\d*)', odds_text)
            if odds_match:
                return float(odds_match.group(1))
            
        except Exception as e:
            print(f"Error getting current odds: {str(e)}")
        
        return None
    
    def monitor_odds(self, race_id: str, horses_to_monitor: List[Dict]) -> List[Dict]:
        """
        Monitor odds for specified horses and place bets when conditions are met
        
        Args:
            race_id: TAB race ID
            horses_to_monitor: List of horses with betting conditions
        
        Returns:
            List of bet results
        """
        if not self.is_logged_in:
            return []
        
        bet_results = []
        
        try:
            # Navigate to race page
            race_url = f"https://www.tab.com.au/racing/{race_id}"
            self.driver.get(race_url)
            
            # Wait for race page to load
            wait = WebDriverWait(self.driver, 10)
            
            for horse in horses_to_monitor:
                horse_name = horse['horse_name']
                target_odds = horse['target_odds']
                stake = horse.get('stake', self.default_stake)
                bet_type = horse.get('bet_type', 'WIN')
                
                # Get current odds
                current_odds = self._get_current_odds(horse_name)
                
                if current_odds and current_odds >= target_odds:
                    # Place bet
                    bet_result = self.place_bet(
                        race_id, horse_name, bet_type, stake, target_odds
                    )
                    bet_result['horse_name'] = horse_name
                    bet_result['current_odds'] = current_odds
                    bet_result['target_odds'] = target_odds
                    
                    bet_results.append(bet_result)
                    
                    # Remove from monitoring list if bet placed successfully
                    if bet_result['success']:
                        horses_to_monitor.remove(horse)
            
        except Exception as e:
            print(f"Error monitoring odds: {str(e)}")
        
        return bet_results
    
    def get_race_odds(self, race_id: str) -> Dict[str, float]:
        """
        Get current odds for all horses in a race
        
        Args:
            race_id: TAB race ID
        
        Returns:
            Dictionary mapping horse names to odds
        """
        odds_dict = {}
        
        if not self.is_logged_in:
            return odds_dict
        
        try:
            # Navigate to race page
            race_url = f"https://www.tab.com.au/racing/{race_id}"
            self.driver.get(race_url)
            
            # Wait for race page to load
            wait = WebDriverWait(self.driver, 10)
            
            # Find all horse odds elements
            horse_elements = self.driver.find_elements(By.CLASS_NAME, "horse-row")
            
            for element in horse_elements:
                try:
                    horse_name = element.find_element(By.CLASS_NAME, "horse-name").text
                    odds_element = element.find_element(By.CLASS_NAME, "odds")
                    odds_text = odds_element.text
                    
                    import re
                    odds_match = re.search(r'(\d+\.?\d*)', odds_text)
                    if odds_match:
                        odds_dict[horse_name] = float(odds_match.group(1))
                        
                except Exception as e:
                    continue
            
        except Exception as e:
            print(f"Error getting race odds: {str(e)}")
        
        return odds_dict
    
    def set_betting_settings(self, stake: float = None, delay: int = None, manual_confirm: bool = None):
        """Update betting settings"""
        if stake is not None:
            self.default_stake = stake
        if delay is not None:
            self.bet_delay = delay
        if manual_confirm is not None:
            self.manual_confirm = manual_confirm
    
    def enable_betting(self, enabled: bool = True):
        """Enable or disable automated betting"""
        self.betting_enabled = enabled
    
    def start_monitoring(self):
        """Start odds monitoring"""
        self.monitoring_active = True
    
    def stop_monitoring(self):
        """Stop odds monitoring"""
        self.monitoring_active = False
    
    def close(self):
        """Close the browser and cleanup"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            self.is_logged_in = False
            self.current_account = None
