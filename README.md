# Match-3 Solver - Real-time Visual Guide

A real-time match-3 puzzle game solver that analyzes the game board and displays the best move to make.

## Features

- **Real-time Grid Detection**: Automatically detects and analyzes the game board from screenshots
- **Color Recognition**: Identifies 5 different piece colors (brown, yellow, green, blue, purple)
- **Smart Move Calculation**: Finds all valid moves and scores them based on potential matches and cascades
- **Visual Overlay**: Displays the best move with a green arrow and circle indicator
- **Live Updates**: Continuously captures and analyzes the game state (updates every second)

## Project Structure

```
match3-solver/
├── src/
│   ├── core/               # Core game logic and configuration
│   │   ├── config.py       # All configuration settings
│   │   └── game_logic.py   # Match-3 game simulation
│   ├── vision/             # Computer vision modules
│   │   └── grid_detector.py # Grid detection and color extraction
│   ├── ui/                 # User interface components
│   │   └── window_selector.py # Window selection GUI
│   └── utils/              # Utility functions
│       └── helpers.py      # Helper functions and decorators
├── tests/                  # Test suite
│   ├── test_game_logic.py
│   └── test_grid_detector.py
├── docs/                   # Documentation
│   ├── ALGORITHM.md        # Algorithm explanation
│   └── API.md              # API reference
├── examples/               # Example data
│   └── sample_screenshots/
├── main.py                 # Entry point
├── requirements.txt        # Production dependencies
├── requirements-dev.txt    # Development dependencies
└── README.md
```

## Installation

```bash
pip install -r requirements.txt
```

For development:
```bash
pip install -r requirements-dev.txt
```

## Usage

1. **Run the solver**:
   ```bash
   python main.py
   ```

2. **Select your game window**: A window selector GUI will appear. Choose the window containing your match-3 game by:
   - Double-clicking on the window in the list, or
   - Selecting it and clicking the "Select" button
   - Click "Cancel" or close the window to exit

3. **View the recommendations**: A compact window titled "Match-3 Solver" will appear showing:
   - Only the game grid (cropped to actual grid area - no extra space!)
   - Colored circles representing each piece
   - A green circle highlighting the piece to move
   - A green arrow showing which direction to swipe
   - Text overlay at bottom showing:
     - Best Move: (row, col) -> direction (Score: X)
     - Total candidates: X
   - Window automatically sized to fit your screen (max 800x600)

4. **Controls**:
   - Press `q` to quit the solver
   - Press `r` to reselect the game window
   - Press `p` or `SPACE` to pause/resume

## How It Works

1. **Screen Capture**: Captures the selected window in real-time
2. **Grid Detection**: Uses computer vision to detect the game grid boundaries and lines
3. **Color Extraction**: Samples colors from each cell and categorizes them into piece types
4. **Move Generation**: Simulates all possible swaps and calculates scores
5. **Cascade Simulation**: Accounts for chain reactions and falling pieces
6. **Visualization**: Draws the best move on a clean grid representation

## Configuration

Edit [config.py](config.py) to customize:
- Grid dimensions (`COLS`, `ROWS`)
- Number of piece types (`PIECES`)
- Piece colors in HSV space (`PIECE_COLORS`)
- Visualization settings (`SHOW_VISUALIZATION`)

## File Structure

- [main.py](main.py) - Real-time capture loop and visualization
- [game.py](game.py) - Match-3 game logic and move scoring
- [grid_filter.py](grid_filter.py) - Grid detection and color recognition
- [window_selector.py](window_selector.py) - GUI for selecting game window
- [config.py](config.py) - Configuration settings
- [utils.py](utils.py) - Utility functions

## Performance

The solver updates approximately once per second by default. You can adjust the update rate by changing the `cv2.waitKey()` parameter in [main.py](main.py:192).

## Troubleshooting

- **Grid not detected**: Ensure the game window is fully visible and the grid is clearly visible
- **Wrong colors**: Adjust the HSV color definitions in [config.py](config.py)
- **Poor performance**: Reduce the capture frequency or optimize grid detection parameters
