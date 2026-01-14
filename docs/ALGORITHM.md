# Match-3 Solver Algorithm

## Overview

The solver uses a simulation-based approach to evaluate all possible moves and find the best one.

## Core Algorithm

### 1. Grid Detection
- Uses computer vision (OpenCV) to detect grid boundaries from screenshot
- Samples HSV color values from each cell
- Categorizes colors into 5 predefined piece types based on hue matching

### 2. Move Generation
- For each tile on the grid, considers swaps in two directions: "right" and "down"
- This avoids duplicate moves (swapping A right = swapping B left)

### 3. Move Evaluation
For each potential swap:
1. **Simulate the swap** - Create a copy of the grid with tiles swapped
2. **Check for matches** - Look for 3+ consecutive tiles horizontally or vertically
3. **Calculate cascade score**:
   - Eliminate matched tiles
   - Apply gravity (tiles fall down)
   - Repeat until no more matches
   - Score = total tiles eliminated

### 4. Best Move Selection
- Sort all valid moves by score
- Display the highest-scoring move with visual indicators

## Time Complexity
- Grid detection: O(w × h) where w,h are image dimensions
- Move generation: O(rows × cols × 2) = O(n) for n tiles
- Each move evaluation: O(n × cascades) worst case
- Total: O(n²) for typical boards with few cascades

## Color Matching
Uses HSV color space for robust color detection:
- **Hue**: Primary color discriminator (0-179 in OpenCV)
- **Saturation**: Filters out background (grid lines, empty spaces)
- **Multi-point sampling**: Reduces noise by sampling multiple points per cell
