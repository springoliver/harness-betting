"""
Form Scraper for collecting horse racing data from harness.org.au and Racing Queensland
"""

import httpx
from bs4 import BeautifulSoup
from typing import Dict, List, Optional
from datetime import datetime, date
from .database import DatabaseManager
from seleniumbase import SB


class FormScraper:
    """Scrapes form data from harness racing websites"""
        
    def __init__(self, db_manager: DatabaseManager = None):
        self.db_manager = db_manager
        self.current_date = datetime.now().date()
     
    def scrape_meeting_all(self):
        
        meetings_data = []

        URL = "https://www.harness.org.au/racing/fields/"

        response = httpx.get(URL, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")

        table = soup.find("table", class_="meetingList")
        if not table:
            raise ValueError("Meeting table not found!")

        current_date = None

        # Iterate over each row
        for row in table.find_all("tr"):
            # If it's a date row
            header = row.find("h4", class_="colorh4")
            if header:
                current_date = header.get_text(strip=True)
                continue

            # If it's a meeting row
            cols = row.find_all("a", class_="rcpLnk")
            if len(cols) == 3 and current_date:
                meeting_name = cols[0].get_text(strip=True)
                state = cols[1].get_text(strip=True)
                session = cols[2].get_text(strip=True)
                href = cols[0]["href"].split('?')[1]
                meetings_data.append([meeting_name, current_date, state, session, href])
        
        return meetings_data
 
        
    def scrape_horses_field(self, meeting_code: str) -> List[Dict]:
        self.db_manager.clear_horses(meeting_code.split('=')[1])
        
        mc_code = meeting_code.split('=')[1]
        url = f"https://www.harness.org.au/racing/fields/race-fields/?mc={mc_code}"
       
        # ✅ Fast HTTP request (no browser)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/120.0.0.0 Safari/537.36"
        }
        response = httpx.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")

        # Find all "forPrint" divs which contain race info
        for_print_divs = soup.find_all("div", class_="forPrint")

        races = []

        for race_div in for_print_divs:
            # 1️⃣ Basic race info
            race_header = race_div.find("table", class_="raceMoreInfo")
            if race_header:
                race_number = race_header.find("td", class_="raceNumber").get_text(strip=True)
                race_time = race_header.find("td", class_="raceTime").get_text(strip=True)
                race_title = race_header.find("td", class_="raceTitle").get_text(strip=True)
                distance = race_header.find("td", class_="distance").get_text(strip=True)

                race = {
                    'race_number': race_number,
                    'race_time': race_time,
                    'race_name': race_title,
                    'distance': distance
                }
                races.append(race)

            # 2️⃣ Horses table
            race_table = race_div.find("table", class_="raceFieldTable")
            if race_table:
                for tr in race_table.find_all("tr")[1:]:  # skip header
                    tds = tr.find_all("td")
                    if len(tds) < 5:
                        continue  # skip empty rows or owner rows

                    # Horse name (normal vs scratched)
                    name_cell = tr.find("td", class_="horse_name nowrap")
                    if not name_cell:
                        name_cell = tr.find("td", class_="horse_name nowrap scratched")
                    a_tag = name_cell.find("a", class_="horse_name_link")
                    href = a_tag["href"]  # relative href
                    horse_url = "https://www.harness.org.au" + href
                    horse_name = name_cell.get_text(strip=True) if name_cell else ""

                    horse = {
                        "meeting_code": mc_code,
                        "race_number": race_number,
                        "race_time": race_time,
                        "race_name": race_title,
                        "distance": distance,
                        "horse_url": horse_url,
                        "horse_number": tr.find("td", class_="horse_number").get_text(strip=True),
                        "horse_name": horse_name,
                        "trainer_name": tr.find("td", class_="trainer").get_text(strip=True),
                        "driver_name": tr.find("td", class_="driver-short").get_text(strip=True),
                        "barrier": 0,
                    }

                    self.db_manager.add_horse(horse)
                    # races.append(horse)
        
        return races
    
    def get_tab_odd(self, meeting_name: str, race_number: str) -> List[Dict]:
        """Parse individual races from the HTML (not grouped by meeting)"""

        tad_odds = []
        open_today = []
        
        # Start session
        with SB(uc=True, headless=False) as sb:
            sb.maximize_window()
            sb.open(f"https://www.tab.com.au/racing/{self.current_date}/COWRA/CR/H/5")
            sb.wait_for_element_visible('[data-testid="meeting"]', timeout=20)
            soup = BeautifulSoup(sb.get_page_source(), "html.parser")

        # all meetings in order
        meetings = soup.select('[data-testid="meeting"]')

        final_url = None
        fixed_odds_coming = None
        fixed_odds_icon = None
        tab_odds_state = 0

        for idx, meeting in enumerate(meetings):
            name = meeting.select_one("h3").get_text(strip=True)
            if name.lower() in meeting_name.lower():

                # Find the Nth race block by counting siblings after the meetings section
                race_blocks = soup.select('div._1xxbwka')  # these divs wrap race lists
                if idx < len(race_blocks):
                    races = race_blocks[idx].select('a[data-testid="race"]')
                    for race in races:
                        race_num = race.select_one("h3").get_text(strip=True).replace("R", "")
                        fixed_odds_icon = race.select_one('span[data-testid="icon-fixed-odds"]')
                        fixed_odds_coming = race.select_one('span[data-testid="icon-fixed-odds-coming"]')

                        if race_num == str(race_number):
                            href = race["href"]
                            final_url = "https://www.tab.com.au" + href
                            break
                break
        
        if fixed_odds_icon == None and fixed_odds_coming == None:
            tab_odds_state = 0
        elif fixed_odds_icon != None:
            tab_odds_state = 1
        elif fixed_odds_coming != None:
            tab_odds_state = 2
        
        with SB(uc=True, headless=False) as sb:
            sb.maximize_window()
            sb.open(final_url)
            
            # Wait for runner names and odds to load
            sb.wait_for_element_visible("div.runner-name")
            sb.wait_for_element_visible("div.animate-odd")
            
            if sb.is_element_visible('button[data-id="fixed-odds-flucs-button"]'):
                sb.click('button[data-id="fixed-odds-flucs-button"]')
                rows = sb.find_elements("span[data-test-fluc-open-price-today]")
                for row in rows:
                    if row.text.strip() == '':
                        continue
                    open_today.append(row.text.strip())
                    
            # Get all runner name elements
            runner_names = sb.find_elements("//div[@class='runner-name']")
            
            # Detect number of odds per runner from the first row
            total_odds = sb.find_elements("//div[@class='animate-odd']")
            odds_per_runner = len(total_odds) // len(runner_names)
            
            # Loop through each runner
            for i, name_elem in enumerate(runner_names):
                horse_name = name_elem.text.strip()
                
                # Pick the *first odd* (index 0 in this runner’s block)
                first_index = i * odds_per_runner + 1
                first_odd_selector = f"(//div[@class='animate-odd'])[position()={first_index}]"
                horse_odd = sb.get_text(first_odd_selector).strip()
                
                tad_odds.append([horse_name, horse_odd])
            
        return [tad_odds, open_today, tab_odds_state]
    
    def generate_prices(self, current_horses: str) -> List[Dict]:
        """Parse analysis horses from the one race"""

        ai_prices = []
        for horse in current_horses:

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/140.0.0.0 Safari/537.36"
            }

            # Use httpx to fetch the page
            with httpx.Client(follow_redirects=True, headers=headers, timeout=30) as client:
                r = client.get(horse['horse_url'])
                r.raise_for_status()
                html = r.text

            soup = BeautifulSoup(html, "html.parser")

            # Find the performance table
            table = soup.find("table", class_="horsePerformance")

            data = []
            if table:
                rows = table.find_all("tr")[1:11]  # skip the header row
                for row in rows:
                    price = row.find("td", class_="startPrice").get_text(strip=True)
                    if price:

                        record = {
                            "horse_name": horse['horse_name'],
                            "date": row.find("td", class_="date").get_text(strip=True),
                            "track": row.find("td", class_="track").get_text(strip=True),
                            "place": row.find("td", class_="place").get_text(strip=True),
                            "handicap": row.find("td", class_="handicap").get_text(strip=True),
                            "margin": row.find("td", class_="beaten").get_text(strip=True),
                            "mile_rate": row.find("td", class_="winnerMileRate").get_text(strip=True),
                            "driver": row.find("td", class_="driver").get_text(strip=True),
                            "trainer": row.find("td", class_="trainer").get_text(strip=True),
                            "stake": row.find("td", class_="stake").get_text(strip=True),
                            "distance": row.find("td", class_="distance").get_text(strip=True),
                            "race_name": row.find("td", class_="raceName").get_text(strip=True),
                            "start_price": row.find("td", class_="startPrice").get_text(strip=True),
                            "stewards": row.find("td", class_="stewards").get_text(strip=True),
                        }

                        data.append(record)
                    if len(data) >= 5:
                        break
                
                ai_prices.extend(data)
        
        return ai_prices
    
    def get_horse_data(self, current_horses: str) -> List[Dict]:
        """get race horses from the one race"""

        horse_datas = []
        for horse in current_horses:
             
            response = httpx.get(horse['horse_url'])
            soup = BeautifulSoup(response.text, "html.parser")

            # General Info
            def get_value(label):
                cell = soup.find("td", string=label)
                return cell.find_next("td").text.strip() if cell else None

            horse_data = {
                "Foal Date": get_value("Foal Date"),
                "Colour": get_value("Colour"),
                "Sex": get_value("Sex"),
                "Sire": get_value("Sire"),
                "Dam": get_value("Dam"),
                "Broodmare Sire": get_value("Broodmare Sire"),
                "Owner(s)": get_value("Owner(s)"),
                "Breeder(s)": get_value("Breeder(s)"),
                "Trainer": get_value("Trainer"),
                "Gait": get_value("Gait"),
                "Class": get_value("Class"),
                "HWOE": get_value("HWOE"),
            }

            # Performance sections
            def parse_section(header):
                section = soup.find("h4", string=header)
                if not section:
                    return {}
                table = section.find_next("table")
                summary = table.find("td", string="Summary:").find_next("td").text.strip()
                stakes = table.find("td", string="Stakes:").find_next("td").text.strip()
                best_mile = table.find("td", string="Best Winning Mile Rate:").find_next("td").text.strip()
                return {"Summary": summary, "Stakes": stakes, "Best Mile": best_mile}

            horse_data["Lifetime"] = parse_section("Lifetime")
            horse_data["This Season"] = parse_section("This Season")
            horse_data["Last Season"] = parse_section("Last Season")
            horse_data["horse_name"] = horse['horse_name']
            
            horse_datas.append(horse_data)

        return horse_datas