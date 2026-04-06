# WeatherBug 🌡️

A beautiful macOS menubar app that displays current temperature and weather conditions using NOAA's free weather API.

![WeatherBug in action](images/example.png)

## Features

- ✨ **Live menubar temperature** - Current temp displayed right in your menubar
- 🔄 **Auto-refresh** - Updates every 15 minutes automatically
- 📍 **Easy location change** - Switch locations without restarting
- ☁️ **Detailed weather info** - Humidity, conditions, wind speed, sunrise/sunset
- 🔓 **No API key required** - Uses free NOAA and sunrise-sunset.org APIs
- 🎯 **US locations only** - NOAA covers United States weather stations

---
## Quick Start

### Prerequisites

Install [just](https://github.com/casey/just) (a command runner):
```bash
brew install just
```

### Installation

```bash
# Clone or download this repo
cd weatherbug

# One-time setup
just setup

# Run the app in development mode
just run

# OR build and install standalone app (recommended)
just install
```

On first launch, you'll be prompted to enter your 5-digit US zipcode. That's it!

---

## Available Commands

The Justfile provides these convenient commands:

| Command | Description |
|---------|-------------|
| `just setup` | Create venv and install dependencies |
| `just run` | Run the app in development mode |
| `just test` | Test the NOAA API connection |
| `just build` | Build standalone .app bundle |
| `just install` | Build and install to /Applications |
| `just launch` | Launch the installed app |
| `just clean` | Remove build artifacts |
| `just reset-config` | Reset saved zipcode (test first-run) |
| `just update` | Update Python dependencies |
| `just` | Show all available commands |

---

## Configuration

**First Run:**
Enter your 5-digit US zipcode when prompted. It's automatically saved to `~/.config/weatherbug/config.json`

**Changing Location:**
Click the temperature → "Change Location" → Enter new zipcode

**Advanced:**
Edit the default fallback zipcode in `weatherbug.py` line 14

---

## How It Works

1. **Geocoding** - Converts your zipcode to GPS coordinates using OpenStreetMap's Nominatim API
2. **NOAA Grid** - Finds the nearest NOAA forecast grid point for your location
3. **Weather Stations** - Locates up to 5 nearby observation stations
4. **Live Data** - Fetches latest temperature and conditions every 15 minutes
5. **Sunrise/Sunset** - Calculates sunrise and sunset times based on your coordinates

All APIs are free and require no authentication! 🎉

---

## Launch on Startup

After installing with `just install`:

1. Open **System Settings → General → Login Items**
2. Click **+** under "Open at Login"
3. Select **WeatherBug.app** from Applications
4. Weather updates automatically every time you log in!

---

## Requirements

- **macOS 10.14+** (for rumps menubar support)
- **Python 3.8+**
- **US Location** (NOAA only covers the United States)
- **Internet connection** (for weather API calls)

---

## Development

### Manual Setup (without just)

<details>
<summary>Click to expand manual instructions</summary>

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run in development
python weatherbug.py

# Build standalone app
pip install py2app
python setup.py py2app
mv dist/WeatherBug.app /Applications/

# Deactivate venv when done
deactivate
```

</details>

---

## License

MIT License - feel free to use and modify!

---

## Credits

- Weather data: [NOAA National Weather Service](https://www.weather.gov/)
- Sunrise/Sunset: [Sunrise-Sunset.org API](https://sunrise-sunset.org/api)
- Geocoding: [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/)
- Menubar framework: [rumps](https://github.com/jaredks/rumps)
