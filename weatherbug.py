#!/usr/bin/env python3
"""
WeatherBug - A macOS menubar weather app using NOAA API
"""

import rumps
import requests
import threading
from typing import Optional, Tuple
from datetime import datetime, timezone
import json
import os
from pathlib import Path

# Configuration
ZIPCODE = "90201"
UPDATE_INTERVAL = 900  # Update every 15 minutes (in seconds)
CONFIG_DIR = Path.home() / ".config" / "weatherbug"
CONFIG_FILE = CONFIG_DIR / "config.json"

class WeatherBugApp(rumps.App):
    def __init__(self):
        super(WeatherBugApp, self).__init__("Weather", template=None)

        # Load saved zipcode or use default
        self.zipcode = self.load_config()

        self.location_name = "Unknown"
        self.latitude = None
        self.longitude = None
        self.last_update = None
        self.weather_data = None
        self.sunrise_sunset_data = None
        self.menu = [
            rumps.MenuItem("Fetching weather..."),
            None,  # Separator
            rumps.MenuItem("Refresh Now", callback=self.refresh_weather),
            rumps.MenuItem("Change Location", callback=self.change_location),
            None,  # Separator
            rumps.MenuItem("Quit", callback=rumps.quit_application)
        ]

        # Start initial weather fetch
        self.fetch_weather_async()

        # Set up auto-refresh timer
        self.timer = rumps.Timer(self.auto_refresh, UPDATE_INTERVAL)
        self.timer.start()

    def load_config(self) -> str:
        """Load zipcode from config file, or prompt user on first run."""
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                    zipcode = config.get('zipcode', ZIPCODE)
                    print(f"Loaded zipcode from config: {zipcode}")
                    return zipcode
        except Exception as e:
            print(f"Error loading config: {e}")

        # First run - prompt for zipcode
        print("First run - prompting for zipcode")
        window = rumps.Window(
            title="Welcome to WeatherBug!",
            message="Enter your 5-digit US zipcode:",
            default_text=ZIPCODE,
            ok="Save",
            cancel="Use Default",
            dimensions=(200, 20)
        )

        response = window.run()
        if response.clicked:
            zipcode = response.text.strip()
            if zipcode and len(zipcode) == 5 and zipcode.isdigit():
                self.save_config(zipcode)
                return zipcode

        # User cancelled or invalid input - use default
        self.save_config(ZIPCODE)
        return ZIPCODE

    def save_config(self, zipcode: str):
        """Save zipcode to config file."""
        try:
            # Create config directory if it doesn't exist
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)

            # Save config
            config = {'zipcode': zipcode}
            with open(CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=2)

            print(f"Saved zipcode to config: {zipcode}")
        except Exception as e:
            print(f"Error saving config: {e}")

    def zipcode_to_coordinates(self, zipcode: str) -> Optional[Tuple[float, float, str]]:
        """Convert a US zipcode to coordinates using Nominatim."""
        url = 'https://nominatim.openstreetmap.org/search'
        params = {
            'postalcode': zipcode,
            'country': 'US',
            'format': 'json',
            'limit': 1
        }
        headers = {
            'User-Agent': 'WeatherBug MenuBar App'
        }

        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data and len(data) > 0:
                result = data[0]
                lat = float(result['lat'])
                lon = float(result['lon'])

                display_name = result.get('display_name', '')
                parts = display_name.split(', ')
                if len(parts) >= 3:
                    city = parts[0]
                    state = parts[-3] if len(parts) >= 3 else parts[-2]
                    location_name = f"{city}, {state}"
                else:
                    location_name = zipcode
                
                return lat, lon, location_name
            return None
        except Exception as e:
            print(f"Geocoding error: {e}")
            return None

    def get_noaa_grid_point(self, lat: float, lon: float) -> Optional[dict]:
        """Get NOAA grid point information."""
        url = f'https://api.weather.gov/points/{lat},{lon}'
        headers = {
            'User-Agent': 'WeatherBug MenuBar App',
            'Accept': 'application/json'
        }

        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Grid point error: {e}")
            return None

    def get_observation_stations(self, grid_data: dict) -> Optional[list]:
        """Get observation stations for a grid point."""
        try:
            stations_url = grid_data['properties']['observationStations']
            headers = {
                'User-Agent': 'WeatherBug MenuBar App',
                'Accept': 'application/json'
            }

            response = requests.get(stations_url, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data['features']
        except Exception as e:
            print(f"Stations error: {e}")
            return None

    def get_latest_observation(self, station_url: str) -> Optional[dict]:
        """Get the latest observation from a weather station."""
        latest_url = f"{station_url}/observations/latest"
        headers = {
            'User-Agent': 'WeatherBug MenuBar App',
            'Accept': 'application/json'
        }

        try:
            response = requests.get(latest_url, headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

    def celsius_to_fahrenheit(self, celsius: float) -> float:
        """Convert Celsius to Fahrenheit."""
        return (celsius * 9/5) + 32
    
    def get_sunrise_sunset(self, lat: float, lon: float) -> Optional[dict]:
        """Get sunrise and sunset times from sunrise-sunset.org API."""
        url = 'https://api.sunrise-sunset.org/json'
        params = {
            'lat': lat,
            'lng': lon,
            'formatted': 0,  # Get ISO 8601 format
            'date': 'today'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') == 'OK':
                return data['results']
            return None
        except Exception as e:
            print(f"Sunrise/sunset error: {e}")
            return None

    def fetch_weather(self):
        """Fetch weather data from NOAA."""
        try:
            # Get coordinates from zipcode
            geo_result = self.zipcode_to_coordinates(self.zipcode)
            if not geo_result:
                self.update_menu_with_error("Invalid zipcode")
                return

            self.latitude, self.longitude, self.location_name = geo_result

            # Get sunrise/sunset data
            self.sunrise_sunset_data = self.get_sunrise_sunset(self.latitude, self.longitude)

            # Get grid point
            grid_data = self.get_noaa_grid_point(self.latitude, self.longitude)
            if not grid_data:
                self.update_menu_with_error("NOAA API error")
                return

            # Get observation stations
            stations = self.get_observation_stations(grid_data)
            if not stations:
                self.update_menu_with_error("No stations found")
                return

            # Try to get latest observation from stations
            observation_data = None
            for station in stations[:5]:
                station_url = station['id']
                observation_data = self.get_latest_observation(station_url)
                if observation_data and observation_data.get('properties', {}).get('temperature', {}).get('value'):
                    break

            if observation_data:
                self.weather_data = observation_data
                self.last_update = datetime.now()
                self.update_menu_with_weather()
            else:
                self.update_menu_with_error("No recent data")

        except Exception as e:
            print(f"Error fetching weather: {e}")
            self.update_menu_with_error("Fetch failed")

    def fetch_weather_async(self):
        """Fetch weather data in a background thread."""
        thread = threading.Thread(target=self.fetch_weather)
        thread.daemon = True
        thread.start()

    def update_menu_with_weather(self):
        """Update the menu with current weather data."""
        if not self.weather_data:
            return

        try:
            properties = self.weather_data['properties']

            # Get temperature
            temp_c = properties['temperature']['value']
            if temp_c is None:
                self.title = "N/A"
                return

            temp_f = self.celsius_to_fahrenheit(temp_c)

            # Update menubar title with temperature
            self.title = f"{temp_f:.0f}°"

            # Get additional info
            humidity = properties['relativeHumidity']['value']
            description = properties.get('textDescription', 'N/A')
            wind_speed = properties.get('windSpeed', {}).get('value')
            wind_direction = properties.get('windDirection', {}).get('value')
            station = properties.get('station', '')
            station_id = station.split('/')[-1] if station else 'Unknown'

            # Dummy callback to make menu items appear white (enabled)
            def noop(sender):
                pass

            # Update menu items
            menu_items = [
                rumps.MenuItem(f"📍 {self.location_name}", callback=noop),
                rumps.MenuItem(f"🌡️  {temp_f:.1f}°F ({temp_c:.1f}°C)", callback=noop),
                rumps.MenuItem(f"☁️  {description}", callback=noop),
            ]

            if humidity is not None:
                menu_items.append(rumps.MenuItem(f"💧 {humidity:.0f}% humidity", callback=noop))

            if wind_speed is not None and wind_direction is not None:
                wind_mph = wind_speed * 2.237 if wind_speed else 0
                menu_items.append(rumps.MenuItem(f"💨 {wind_mph:.1f} mph from {wind_direction}°", callback=noop))
            
            # Add sunrise/sunset if available
            if self.sunrise_sunset_data:
                try:
                    sunrise_utc = datetime.fromisoformat(self.sunrise_sunset_data['sunrise'].replace('Z', '+00:00'))
                    sunset_utc = datetime.fromisoformat(self.sunrise_sunset_data['sunset'].replace('Z', '+00:00'))
                    
                    # Convert to local time
                    sunrise_local = sunrise_utc.astimezone()
                    sunset_local = sunset_utc.astimezone()
                    
                    menu_items.append(rumps.MenuItem(f"🌅 Sunrise: {sunrise_local.strftime('%I:%M %p')}", callback=noop))
                    menu_items.append(rumps.MenuItem(f"🌇 Sunset: {sunset_local.strftime('%I:%M %p')}", callback=noop))
                except Exception as e:
                    print(f"Error formatting sunrise/sunset: {e}")

            menu_items.append(None)  # Separator
            menu_items.append(rumps.MenuItem(f"📡 Station: {station_id}", callback=noop))

            if self.last_update:
                update_time = self.last_update.strftime("%I:%M %p")
                menu_items.append(rumps.MenuItem(f"🕐 Updated: {update_time}", callback=noop))

            menu_items.append(None)  # Separator
            menu_items.append(rumps.MenuItem("Refresh Now", callback=self.refresh_weather))
            menu_items.append(rumps.MenuItem("Change Location", callback=self.change_location))
            menu_items.append(None)  # Separator
            menu_items.append(rumps.MenuItem("Quit", callback=rumps.quit_application))

            self.menu.clear()
            for item in menu_items:
                self.menu.add(item)

        except Exception as e:
            print(f"Error updating menu: {e}")
            self.update_menu_with_error("Display error")

    def update_menu_with_error(self, error_msg: str):
        """Update the menu to show an error."""
        self.title = "⚠️"
        self.menu.clear()
        self.menu.add(rumps.MenuItem(f"Error: {error_msg}"))
        self.menu.add(None)
        self.menu.add(rumps.MenuItem("Refresh Now", callback=self.refresh_weather))
        self.menu.add(rumps.MenuItem("Change Location", callback=self.change_location))
        self.menu.add(None)
        self.menu.add(rumps.MenuItem("Quit", callback=rumps.quit_application))

    def auto_refresh(self, sender):
        """Auto-refresh callback for timer."""
        self.fetch_weather_async()

    def refresh_weather(self, sender):
        """Manual refresh callback."""
        self.title = "⏳"
        self.fetch_weather_async()

    def change_location(self, sender):
        """Change location callback."""
        window = rumps.Window(
            title="Change Location",
            message="Enter your 5-digit US zipcode:",
            default_text=self.zipcode,
            ok="Update",
            cancel="Cancel",
            dimensions=(200, 20)
        )

        response = window.run()
        if response.clicked:
            new_zipcode = response.text.strip()
            if new_zipcode and len(new_zipcode) == 5 and new_zipcode.isdigit():
                self.zipcode = new_zipcode
                self.title = "⏳"
                self.fetch_weather_async()
            else:
                rumps.alert("Invalid Zipcode", "Please enter a valid 5-digit US zipcode.")

if __name__ == "__main__":
    app = WeatherBugApp()
    app.run()
