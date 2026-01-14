# API Documentation

## Core Modules

### `src.core.game_logic`
Game simulation and move scoring functions.

#### `get_match_candidates(grid: NDArray) -> List[Dict]`
Find all valid moves and their scores.

**Args:**
- `grid`: 2D numpy array of piece categories (0-4)

**Returns:**
- List of move dictionaries with keys:
  - `tile`: (row, col) tuple
  - `move`: direction string ("down", "right")
  - `score`: expected score

### `src.vision.grid_detector`
Computer vision functions for grid detection.

#### `get_grid_data_from_image(img: np.ndarray) -> Dict`
Extract grid data from screenshot.

**Args:**
- `img`: BGR image as numpy array

**Returns:**
- Dictionary with:
  - `success`: bool
  - `category_grid`: 2D array of piece categories
  - `grid_bounds`: (left, top, right, bottom) tuple
  - `vertical_lines`: x-coordinates of grid lines
  - `horizontal_lines`: y-coordinates of grid lines

### `src.ui.window_selector`
Window selection GUI.

#### `select_window() -> Tuple[int, str]`
Display window selector and return selected window.

**Returns:**
- `(hwnd, window_title)` tuple

## Configuration

See [src/core/config.py](../src/core/config.py) for all configurable parameters.

Key settings:
- `COLS`, `ROWS`: Grid dimensions
- `PIECE_COLORS`: HSV color definitions
- `UPDATE_INTERVAL_MS`: Capture frequency
- `WINDOW_MAX_WIDTH`, `WINDOW_MAX_HEIGHT`: Display limits
