"""Match-3 game logic and move scoring engine.

This module implements the core game mechanics for a match-3 puzzle game:
- Tile matching and elimination
- Grid collapse simulation
- Move validation and scoring
- Cascade detection

The solver simulates swaps, detects matches, and calculates scores to find
the best possible move.
"""

from typing import List, Tuple, Dict, Set, Any
import copy
import numpy as np
from numpy.typing import NDArray

from src.core.config import COLS, ROWS, PIECES
from src.vision.grid_detector import get_grid_data


def row_range_clamped(index_row: int) -> int:
    """Clamp row index to valid grid bounds.

    Args:
        index_row: The row index to clamp.

    Returns:
        Row index clamped to [0, ROWS-1].
    """
    return min(max(0, index_row), ROWS - 1)


def col_range_clamped(index_col: int) -> int:
    """Clamp column index to valid grid bounds.

    Args:
        index_col: The column index to clamp.

    Returns:
        Column index clamped to [0, COLS-1].
    """
    return min(max(0, index_col), COLS - 1)


def get_gridcopy(
    grid: NDArray[np.int_],
    tile_coord: Tuple[int, int],
    target_coord: Tuple[int, int]
) -> NDArray[np.int_]:
    """Create a copy of the grid with two tiles swapped.

    Args:
        grid: The game grid as a 2D numpy array.
        tile_coord: (row, col) of the first tile.
        target_coord: (row, col) of the second tile.

    Returns:
        New grid with the two tiles swapped.
    """
    cache_grid = copy.deepcopy(grid)
    index_row, index_col = tile_coord
    target_row, target_col = target_coord

    cache_grid[index_row][index_col], cache_grid[target_row][target_col] = (
        cache_grid[target_row][target_col],
        cache_grid[index_row][index_col]
    )
    return cache_grid


def consecutive_match(line: List[int], target_tile: int) -> bool:
    """Check if a line contains 3 or more consecutive matching tiles.

    Args:
        line: List of tile values.
        target_tile: The tile value to match.

    Returns:
        True if 3+ consecutive matches found, False otherwise.
    """
    consecutive = 0
    for tile in line:
        if tile == target_tile:
            consecutive += 1
            if consecutive >= 3:
                return True
        else:
            consecutive = 0
    return False


def match_check(grid: NDArray[np.int_], row: int, col: int) -> bool:
    """Check if a tile at (row, col) is part of a match.

    Checks both horizontal and vertical lines through the tile.

    Args:
        grid: The game grid.
        row: Row index of the tile.
        col: Column index of the tile.

    Returns:
        True if the tile is part of a 3+ match, False otherwise.
    """
    target_tile = grid[row][col]
    grid_col = [grid[r][col] for r in range(ROWS)]
    return (consecutive_match(grid[row], target_tile) or
            consecutive_match(grid_col, target_tile))


def tile_marked_for_elimination(grid: NDArray[np.int_]) -> Set[Tuple[int, int]]:
    """Find all tiles that should be eliminated due to matches.

    Scans the entire grid for horizontal and vertical matches of 3+ tiles.

    Args:
        grid: The game grid.

    Returns:
        Set of (row, col) tuples for tiles to eliminate.
    """
    tile_eliminated: Set[Tuple[int, int]] = set()

    # Check horizontal matches (rows)
    for row in range(ROWS):
        tile_candidates: List[Tuple[int, int]] = []
        tile_cache = PIECES  # Reset for each row
        for col in range(COLS):
            current_tile = grid[row][col]
            if current_tile != tile_cache:
                # Save previous match if it exists (exclude empty tiles)
                if len(tile_candidates) >= 3 and tile_cache != PIECES:
                    tile_eliminated.update(tile_candidates)
                # Start new sequence
                tile_candidates = [(row, col)]
                tile_cache = current_tile
            else:
                tile_candidates.append((row, col))
        # Check at end of row (exclude empty tiles)
        if len(tile_candidates) >= 3 and tile_cache != PIECES:
            tile_eliminated.update(tile_candidates)

    # Check vertical matches (columns)
    for col in range(COLS):
        tile_candidates = []
        tile_cache = PIECES  # Reset for each column
        for row in range(ROWS):
            current_tile = grid[row][col]
            if current_tile != tile_cache:
                # Save previous match if it exists (exclude empty tiles)
                if len(tile_candidates) >= 3 and tile_cache != PIECES:
                    tile_eliminated.update(tile_candidates)
                # Start new sequence
                tile_candidates = [(row, col)]
                tile_cache = current_tile
            else:
                tile_candidates.append((row, col))
        # Check at end of column (exclude empty tiles)
        if len(tile_candidates) >= 3 and tile_cache != PIECES:
            tile_eliminated.update(tile_candidates)

    return tile_eliminated


def eliminate_tiles(
    grid: NDArray[np.int_],
    tile_eliminated: Set[Tuple[int, int]]
) -> NDArray[np.int_]:
    """Remove matched tiles from the grid (set to empty).

    Args:
        grid: The game grid.
        tile_eliminated: Set of (row, col) coordinates to eliminate.

    Returns:
        Grid with eliminated tiles set to PIECES (empty).
    """
    for coord in tile_eliminated:
        index_row, index_col = coord
        grid[index_row][index_col] = PIECES
    return grid


def collapse_grid(grid: NDArray[np.int_]) -> NDArray[np.int_]:
    """Simulate gravity: make tiles fall down to fill empty spaces.

    Args:
        grid: The game grid.

    Returns:
        Grid after tiles have fallen. Empty spaces will be at the top.
    """
    transposed_grid = np.transpose(grid)
    for index_col, col in enumerate(transposed_grid):
        # Filter out empty tiles
        filtered_col = [tile for tile in col if tile != PIECES]
        missing_tiles = ROWS - len(filtered_col)
        # Empty tiles go at the top, pieces fall down
        new_col = [PIECES] * missing_tiles + filtered_col
        transposed_grid[index_col] = new_col
    return np.transpose(transposed_grid)


def score_grid(grid: NDArray[np.int_]) -> int:
    """Calculate total score from cascading matches.

    Repeatedly eliminates matches and collapses the grid until no more
    matches exist. The total number of tiles eliminated is the score.

    Args:
        grid: The game grid.

    Returns:
        Total number of tiles eliminated across all cascades.
    """
    total_score = 0
    while True:
        tile_eliminated = tile_marked_for_elimination(grid)
        if not tile_eliminated:
            break
        total_score += len(tile_eliminated)
        grid = eliminate_tiles(grid, tile_eliminated)
        grid = collapse_grid(grid)

    return total_score


def swap_score(
    direction: str,
    tile: int,
    index_row: int,
    index_col: int,
    grid: NDArray[np.int_]
) -> int:
    """Calculate the score for swapping a tile in a given direction.

    Args:
        direction: Direction to swap ("up", "down", "left", or "right").
        tile: The tile value at the starting position.
        index_row: Row index of the tile to swap.
        index_col: Column index of the tile to swap.
        grid: The game grid.

    Returns:
        Score from the swap (0 if no match created).
    """
    target_col, target_row = index_col, index_row

    if direction == "down":
        target_row = row_range_clamped(index_row + 1)
    elif direction == "right":
        target_col = col_range_clamped(index_col + 1)

    target_tile = grid[target_row][target_col]

    # No point swapping identical tiles
    if tile == target_tile:
        return 0

    tile_coord = (index_row, index_col)
    target_coord = (target_row, target_col)

    grid = get_gridcopy(grid, tile_coord, target_coord)

    # Check if swap creates a match
    if match_check(grid, index_row, index_col) or match_check(grid, target_row, target_col):
        return score_grid(grid)

    return 0


def get_match_candidates(grid: NDArray[np.int_]) -> List[Dict[str, Any]]:
    """Find all valid moves and their scores.

    Only checks "down" and "right" directions to avoid duplicate swaps
    (swapping A right is the same as swapping B left).

    Args:
        grid: The game grid.

    Returns:
        List of dicts with keys:
            - 'tile': (row, col) tuple of tile to move
            - 'move': direction string ("down" or "right")
            - 'score': expected score from the move
    """
    candidates = []
    for index_row, row in enumerate(grid):
        for index_col, tile in enumerate(row):
            # Only check "down" and "right" to avoid duplicate swaps
            # (swapping A right = swapping B left, swapping A down = swapping B up)
            for direction in ["down", "right"]:
                score = swap_score(direction, tile, index_row, index_col, grid)
                if score > 0:
                    candidates.append({
                        "tile": (index_row, index_col),
                        "move": direction,
                        "score": score
                    })
    return candidates


if __name__ == "__main__":
    grid_data = get_grid_data("image.png")
    candidates = get_match_candidates(grid_data['category_grid'])
    print(sorted(candidates, key=lambda x: x['score'], reverse=True))
