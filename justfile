# WeatherBug Justfile
# Install just: brew install just
# Run: just <recipe-name>

# Default recipe - shows available commands
default:
    @just --list

# Set up virtual environment and install dependencies
setup:
    python3 -m venv venv
    ./venv/bin/pip install -r requirements.txt
    @echo "✓ Setup complete! Run 'just run' to start the app."

# Run the menubar app (development mode)
run:
    @echo "Starting WeatherBug (Press Ctrl+C to stop)..."
    ./venv/bin/python weatherbug.py

# Run the API test script
test:
    @echo "Testing NOAA API..."
    ./venv/bin/python weather_test.py

# Build standalone macOS app
build:
    @echo "Building standalone app..."
    ./venv/bin/pip install py2app
    ./venv/bin/python setup.py py2app
    @echo "✓ Built! App is in dist/WeatherBug.app"

# Install the app to /Applications
install: build
    @echo "Installing to /Applications..."
    rm -rf /Applications/WeatherBug.app
    cp -r dist/WeatherBug.app /Applications/
    @echo "✓ Installed! Launch from Applications or run 'just launch'"

# Launch the installed app
launch:
    @echo "Launching WeatherBug..."
    open /Applications/WeatherBug.app

# Clean build artifacts
clean:
    rm -rf build dist
    rm -rf *.egg-info
    find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete
    @echo "✓ Cleaned build artifacts"

# Reset config (for testing first-run experience)
reset-config:
    rm -rf ~/.config/weatherbug
    @echo "✓ Config removed. Next run will show welcome dialog."

# Full clean (including venv)
clean-all: clean
    rm -rf venv
    @echo "✓ Removed everything. Run 'just setup' to start fresh."

# Update dependencies
update:
    ./venv/bin/pip install --upgrade -r requirements.txt
    @echo "✓ Dependencies updated"

# Show app logs (for debugging)
logs:
    @echo "Showing Console logs for WeatherBug..."
    log show --predicate 'process == "WeatherBug"' --last 5m --info
