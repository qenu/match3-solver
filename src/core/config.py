"""Configuration settings for the Match-3 Solver.

This module contains all configurable parameters for the solver including:
- Grid dimensions and piece colors
- Display and UI settings
- Computer vision detection thresholds

All magic numbers should be defined here for easy customization.
"""

COLS, ROWS = 7, 9
PIECES = 5 # Number of different piece colors
SHOW_VISUALIZATION = True  # Set to False to skip creating visualization image

# Define the actual game piece colors in HSV
# Note: HSV hue in OpenCV is 0-179 (half of 0-360 degrees)
# Based on actual detection: purple=117+, green=30+
PIECE_COLORS = {
    'brown': {'hue': 10, 'name': 'Brown'},     # Brown/Orange is around 10-20
    'yellow': {'hue': 25, 'name': 'Yellow'},   # Yellow is around 20-25
    'green': {'hue': 35, 'name': 'Green'},     # Green detected at 30+
    'blue': {'hue': 95, 'name': 'Blue'},       # Blue (cyan-ish) is around 90-100
    'purple': {'hue': 120, 'name': 'Purple'},  # Purple detected at 117+
}

# Display and UI settings
UPDATE_INTERVAL_MS = 1000  # Milliseconds between screen captures/updates
RETRY_INTERVAL_MS = 100  # Milliseconds between retries when grid detection fails (fast retry)
ARROW_COLOR_BGR = (0, 255, 0)  # Green arrow color in BGR format
ARROW_THICKNESS = 4  # Thickness of the arrow indicator
VERBOSE_OUTPUT = True  # Set to False to reduce console output
MAX_DETECTION_FAILURES = 10  # Max consecutive grid detection failures before prompting user
WINDOW_MAX_WIDTH = 1200  # Maximum width of the solver window in pixels
WINDOW_MAX_HEIGHT = 900  # Maximum height of the solver window in pixels
INFO_PANEL_HEIGHT = 80  # Height of the info panel below the grid in pixels
INFO_PANEL_BG_COLOR = (40, 40, 40)  # Dark gray background for info panel
INFO_PANEL_TEXT_COLOR = (255, 255, 255)  # White text color

# Grid Detection Thresholds
GRID_BOUNDARY_THRESHOLD = 0.75  # Threshold for detecting grid boundaries (75% of max black pixels)
GRID_LINE_PERCENTILE = 70  # Percentile for detecting grid lines (top 30%)
SATURATION_MIN_THRESHOLD = 40  # Minimum saturation threshold for background detection
SATURATION_STD_MULTIPLIER = 0.5  # Multiplier for standard deviation in saturation threshold
HIGH_SATURATION_THRESHOLD = 80  # Minimum saturation for valid piece color samples
LOW_SATURATION_THRESHOLD = 60  # Lower saturation threshold for wider search
MIN_COLOR_PEAK_RATIO = 0.05  # Minimum ratio of max histogram for color peaks (5%)
CELL_CIRCLE_SIZE = 0.35  # Circle size as fraction of cell (70% diameter)
CELL_ARROW_LENGTH = 0.8  # Arrow length as fraction of cell
CELL_CIRCLE_HIGHLIGHT = 0.45  # Highlight circle size as fraction of cell
