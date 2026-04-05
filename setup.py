"""
Setup script for creating a standalone macOS app bundle.
"""
from setuptools import setup

APP = ['weatherbug.py']
DATA_FILES = []
OPTIONS = {
    'argv_emulation': False,
    'iconfile': None,
    'plist': {
        'CFBundleName': 'WeatherBug',
        'CFBundleDisplayName': 'WeatherBug',
        'CFBundleGetInfoString': "Weather in your menubar",
        'CFBundleIdentifier': "com.weatherbug.app",
        'CFBundleVersion': "1.0.0",
        'CFBundleShortVersionString': "1.0.0",
        'NSHumanReadableCopyright': "MIT License",
        'LSUIElement': True,  # This makes it a menubar-only app (no Dock icon)
    },
    'packages': ['rumps', 'requests', 'certifi'],
}

setup(
    name='WeatherBug',
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
