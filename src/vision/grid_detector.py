import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any

from src.core.config import COLS, ROWS, SHOW_VISUALIZATION, PIECE_COLORS




def find_grid_bounds(mask):
    """
    Search from center outward to find continuous black regions.
    Uses more aggressive sampling to find precise boundaries.
    """
    height, width = mask.shape
    center_x = width // 2
    center_y = height // 2

    
    # Calculate black pixel counts for each column and row
    col_black_counts = np.array([np.count_nonzero(mask[:, x] == 0) for x in range(width)])
    row_black_counts = np.array([np.count_nonzero(mask[y, :] == 0) for y in range(height)])

    # Find columns with highest black counts (likely grid boundaries)
    col_threshold = int(max(col_black_counts) * 0.75)
    row_threshold = int(max(row_black_counts) * 0.75)
        
    # Find left boundary - find first column from center-left with enough black
    left_bound = center_x
    for x in range(center_x, -1, -1):
        if col_black_counts[x] >= col_threshold:
            left_bound = x
            break
    
    # Find right boundary - find first column from center-right with enough black
    right_bound = center_x
    for x in range(center_x, width):
        if col_black_counts[x] >= col_threshold:
            right_bound = x
            break
    
    # Find top boundary - find first row from center-top with enough black
    top_bound = center_y
    for y in range(center_y, -1, -1):
        if row_black_counts[y] >= row_threshold:
            top_bound = y
            break
    
    # Find bottom boundary - find first row from center-bottom with enough black
    bottom_bound = center_y
    for y in range(center_y, height):
        if row_black_counts[y] >= row_threshold:
            bottom_bound = y
            break
    return (left_bound, top_bound, right_bound, bottom_bound)


def create_background_mask(img, bounds):
    """
    Create a mask to isolate low-saturation background (grid separators) by masking out pieces.
    Uses HSV color space to filter based on saturation levels.

    Args:
        img: BGR image
        bounds: (left, top, right, bottom) tuple defining the grid area

    Returns:
        Binary mask where white pixels are low-saturation background/grid lines
    """
    left, top, right, bottom = bounds

    # Validate bounds
    if left >= right or top >= bottom:
        return None
    
    # Validate bounds are within image
    h, w = img.shape[:2]
    if left < 0 or top < 0 or right > w or bottom > h:
        return None

    # Crop to the grid area
    grid_region = img[top:bottom, left:right]
    
    # Check if grid region is empty
    if grid_region.size == 0:
        return None

    # Convert to HSV
    hsv = cv2.cvtColor(grid_region, cv2.COLOR_BGR2HSV)

    # Extract the saturation channel
    saturation = hsv[:, :, 1]

    # Calculate saturation statistics to determine threshold
    mean_saturation = np.mean(saturation)
    std_saturation = np.std(saturation)

    # Set threshold: background should have lower saturation than pieces
    # Use mean as the dividing line
    saturation_threshold = int(mean_saturation + 0.5 * std_saturation)
    saturation_threshold = max(saturation_threshold, 40)  # Minimum threshold


    # Create mask for low-saturation areas (background/grid lines)
    # Invert the logic: select pixels BELOW the threshold
    background_mask = cv2.inRange(saturation, np.array([0]), np.array([saturation_threshold]))

    # Apply morphological operations to clean up the mask
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    background_mask = cv2.morphologyEx(background_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    background_mask = cv2.morphologyEx(background_mask, cv2.MORPH_OPEN, kernel, iterations=1)

    return background_mask


def detect_grid_lines_from_background(background_mask, bounds, rows=ROWS, cols=COLS):
    """
    Detect grid lines by analyzing the background mask.
    Finds vertical and horizontal lines where background pixels are concentrated.

    Args:
        background_mask: Binary mask where white = background
        bounds: (left, top, right, bottom) tuple
        rows: Expected number of rows
        cols: Expected number of columns

    Returns:
        Tuple of (vertical_lines, horizontal_lines) - lists of x and y coordinates
    """
    height, width = background_mask.shape

    # Count background pixels in each column (for vertical lines)
    col_counts = np.sum(background_mask, axis=0) / 255  # Divide by 255 since white = 255

    # Count background pixels in each row (for horizontal lines)
    row_counts = np.sum(background_mask, axis=1) / 255


    # Find peaks in column counts (vertical grid lines)
    col_threshold = np.percentile(col_counts, 70)  # Top 30% of columns
    vertical_lines = []

    # Simple peak detection: find local maxima above threshold
    for x in range(1, width - 1):
        if col_counts[x] > col_threshold and col_counts[x] >= col_counts[x-1] and col_counts[x] >= col_counts[x+1]:
            vertical_lines.append(x)

    # Find peaks in row counts (horizontal grid lines)
    row_threshold = np.percentile(row_counts, 70)  # Top 30% of rows
    horizontal_lines = []

    for y in range(1, height - 1):
        if row_counts[y] > row_threshold and row_counts[y] >= row_counts[y-1] and row_counts[y] >= row_counts[y+1]:
            horizontal_lines.append(y)


    return vertical_lines, horizontal_lines


def extract_grid_cells_from_lines(img, vertical_lines, horizontal_lines, bounds, rows=ROWS, cols=COLS):
    """
    Extract cell colors using detected grid lines.

    Args:
        img: Original BGR image
        vertical_lines: List of x-coordinates for vertical lines
        horizontal_lines: List of y-coordinates for horizontal lines
        bounds: (left, top, right, bottom) tuple
        rows: Number of rows
        cols: Number of columns

    Returns:
        2D array of cell colors (in HSV)
    """
    left, top, right, bottom = bounds

    # Extract grid region
    grid_img = img[top:bottom, left:right]
    grid_hsv = cv2.cvtColor(grid_img, cv2.COLOR_BGR2HSV)

    # Sort the lines
    vertical_lines = sorted(vertical_lines)
    horizontal_lines = sorted(horizontal_lines)

    # We need cols+1 vertical lines and rows+1 horizontal lines
    # Select evenly distributed lines if we have too many
    if len(vertical_lines) > cols + 1:
        indices = np.linspace(0, len(vertical_lines) - 1, cols + 1, dtype=int)
        vertical_lines = [vertical_lines[i] for i in indices]

    if len(horizontal_lines) > rows + 1:
        indices = np.linspace(0, len(horizontal_lines) - 1, rows + 1, dtype=int)
        horizontal_lines = [horizontal_lines[i] for i in indices]


    # If we don't have enough lines, fall back to uniform grid
    if len(vertical_lines) < 2 or len(horizontal_lines) < 2:
        grid_height, grid_width = grid_img.shape[:2]
        vertical_lines = [int(x) for x in np.linspace(0, grid_width, cols + 1)]
        horizontal_lines = [int(y) for y in np.linspace(0, grid_height, rows + 1)]

    # Extract colors from cells
    color_grid = []

    for row in range(min(rows, len(horizontal_lines) - 1)):
        row_colors = []
        for col in range(min(cols, len(vertical_lines) - 1)):
            # Get cell boundaries
            cell_left = vertical_lines[col]
            cell_right = vertical_lines[col + 1]
            cell_top = horizontal_lines[row]
            cell_bottom = horizontal_lines[row + 1]

            # Extract cell from HSV image using multiple sampling points
            cell_width = cell_right - cell_left
            cell_height = cell_bottom - cell_top

            # Sample from multiple points in the cell for more robust color detection
            center_x = (cell_left + cell_right) // 2
            center_y = (cell_top + cell_bottom) // 2

            # Define sample points: center and 4 cardinal directions (avoiding edges)
            offset_x = cell_width // 4
            offset_y = cell_height // 4

            sample_points = [
                (center_x, center_y),  # Center
                (center_x - offset_x, center_y),  # Left
                (center_x + offset_x, center_y),  # Right
                (center_x, center_y - offset_y),  # Top
                (center_x, center_y + offset_y),  # Bottom
            ]

            # Collect HSV values from sample points - store as arrays
            color_samples = []

            for px, py in sample_points:
                # Ensure point is within grid bounds
                if 0 <= py < grid_hsv.shape[0] and 0 <= px < grid_hsv.shape[1]:
                    h, s, v = grid_hsv[py, px]
                    # Only include highly saturated pixels (actual pieces, not background)
                    if s > 80:  # Minimum saturation threshold
                        color_samples.append([int(h), int(s), int(v)])

            # If we don't have enough samples, try a wider area
            if len(color_samples) < 3:
                # Sample a 3x3 grid in the center of the cell
                step_x = cell_width // 5
                step_y = cell_height // 5
                for dy in [-step_y, 0, step_y]:
                    for dx in [-step_x, 0, step_x]:
                        px = center_x + dx
                        py = center_y + dy
                        if 0 <= py < grid_hsv.shape[0] and 0 <= px < grid_hsv.shape[1]:
                            h, s, v = grid_hsv[py, px]
                            if s > 60:  # Lower threshold for wider search
                                color_samples.append([int(h), int(s), int(v)])

            # Store color samples as array, or fallback to black if no samples found
            if len(color_samples) > 0:
                # Store multiple samples for better color discrimination
                dominant_color = np.array(color_samples)
            else:
                # Fallback to a single black sample
                dominant_color = np.array([[0, 0, 0]])

            row_colors.append(dominant_color)

        color_grid.append(row_colors)

    return color_grid, vertical_lines, horizontal_lines


def categorize_colors(color_grid) -> np.ndarray:
    """
    Categorize detected colors by matching against predefined piece colors.

    Args:
        color_grid: 2D array where each cell contains an array of HSV color samples

    Returns:
        np.ndarray: 2D array of piece categories (integers 0 to len(PIECE_COLORS)-1)
    """
    rows = len(color_grid)
    cols = len(color_grid[0]) if rows > 0 else 0

    # First, collect statistics on all saturated colors across the grid
    all_saturated_hues = []
    for row in range(rows):
        for col in range(cols):
            samples = color_grid[row][col]
            # Only consider samples with saturation > 80
            saturated_samples = samples[samples[:, 1] > 80]
            if len(saturated_samples) > 0:
                all_saturated_hues.extend(saturated_samples[:, 0])

    if len(all_saturated_hues) > 0:
        # Create histogram to find color clusters
        hist, bin_edges = np.histogram(all_saturated_hues, bins=180, range=(0, 180))

        # Find peaks (dominant hues)
        peaks = []
        for i in range(5, 175):
            if hist[i] > np.max(hist) * 0.05:  # At least 5% of max
                if hist[i] > hist[i-1] and hist[i] > hist[i+1]:
                    peaks.append((i, hist[i]))

        peaks.sort(key=lambda x: x[1], reverse=True)

    # Extract color names and hues
    color_names = list(PIECE_COLORS.keys())
    color_hues = [PIECE_COLORS[name]['hue'] for name in color_names]


    # For each cell, find which predefined color it matches best
    category_grid = np.zeros((rows, cols), dtype=int)
    color_names_grid = [['' for _ in range(cols)] for _ in range(rows)]

    for row in range(rows):
        for col in range(cols):
            samples = color_grid[row][col]

            # Only use highly saturated samples for voting
            saturated_samples = samples[samples[:, 1] > 80]

            if len(saturated_samples) == 0:
                # Fallback to all samples if no highly saturated ones
                saturated_samples = samples

            # Vote: each sample votes for the nearest predefined color
            votes = np.zeros(len(color_names), dtype=int)

            for sample in saturated_samples:
                hue = sample[0]
                # Find nearest color with wraparound handling
                distances = []
                for color_hue in color_hues:
                    wrap_dist = min(
                        abs(int(hue) - color_hue),
                        abs(int(hue) - color_hue + 180),
                        abs(int(hue) - color_hue - 180)
                    )
                    distances.append(wrap_dist)

                nearest_category = np.argmin(distances)
                votes[nearest_category] += 1

            # Assign cell to color with most votes
            winning_category = np.argmax(votes)
            category_grid[row, col] = winning_category
            color_names_grid[row][col] = color_names[winning_category]


    return category_grid


def get_distinct_colors():
    """
    Get the predefined piece colors for visualization.

    Returns:
        List of BGR color tuples
    """
    colors = []

    for color_name in PIECE_COLORS.keys():
        hue = PIECE_COLORS[color_name]['hue']
        # Create highly saturated, bright colors
        hsv_pixel = np.array([[[hue, 255, 230]]], dtype=np.uint8)
        bgr_pixel = cv2.cvtColor(hsv_pixel, cv2.COLOR_HSV2BGR)
        bgr_color = (int(bgr_pixel[0, 0, 0]), int(bgr_pixel[0, 0, 1]), int(bgr_pixel[0, 0, 2]))
        colors.append(bgr_color)

    return colors


def visualize_grid_clean(img, bounds, color_grid, vertical_lines, horizontal_lines):
    """
    Create a clean visualization with blank canvas, black grid lines, and colored circles.
    Categorizes colors first, then uses distinct predefined colors for each category.

    Args:
        img: Original BGR image (used for dimensions)
        bounds: (left, top, right, bottom) tuple
        color_grid: 2D array of HSV colors
        vertical_lines: List of x-coordinates for vertical lines (relative to grid region)
        horizontal_lines: List of y-coordinates for horizontal lines (relative to grid region)

    Returns:
        Clean image with grid visualization
    """
    left, top, right, bottom = bounds

    # Categorize colors into piece types
    category_grid = categorize_colors(color_grid)

    # Get distinct colors for each category
    piece_colors = get_distinct_colors()

    # Create blank white canvas with same dimensions as original
    height, width = img.shape[:2]
    result = np.ones((height, width, 3), dtype=np.uint8) * 255

    # Draw vertical lines (black)
    for x in vertical_lines:
        abs_x = left + x
        cv2.line(result, (abs_x, top), (abs_x, bottom), (0, 0, 0), 2)

    # Draw horizontal lines (black)
    for y in horizontal_lines:
        abs_y = top + y
        cv2.line(result, (left, abs_y), (right, abs_y), (0, 0, 0), 2)

    # Draw colored circles in each cell using categorized colors
    rows, cols = category_grid.shape[:2]
    for row in range(rows):
        for col in range(cols):
            if col + 1 < len(vertical_lines) and row + 1 < len(horizontal_lines):
                # Calculate cell center
                cell_x = left + (vertical_lines[col] + vertical_lines[col + 1]) // 2
                cell_y = top + (horizontal_lines[row] + horizontal_lines[row + 1]) // 2

                # Calculate cell dimensions for radius
                cell_width = vertical_lines[col + 1] - vertical_lines[col]
                cell_height = horizontal_lines[row + 1] - horizontal_lines[row]
                radius = int(min(cell_width, cell_height) * 0.35)  # Circle fills 70% of cell

                # Get the piece category and corresponding color
                category = category_grid[row, col]
                bgr_color = piece_colors[category]

                # Draw filled circle with the categorized piece color
                cv2.circle(result, (cell_x, cell_y), radius, bgr_color, -1)

    return result


def get_grid_data_from_image(img: np.ndarray) -> Dict[str, Any]:
    """
    Extract grid data from game screenshot image array.

    Args:
        img: BGR image as numpy array

    Returns:
        dict: Grid data containing:
            - 'success': Boolean indicating if grid was detected successfully
            - 'category_grid': np.ndarray - 2D array of piece categories (integers 0-4)
            - 'color_names': List[str] - List of color names corresponding to category indices
            - 'grid_bounds': Tuple[int, int, int, int] - (left, top, right, bottom)
            - 'img': np.ndarray - Original BGR image
            - 'vertical_lines': List[int] - x-coordinates of vertical grid lines
            - 'horizontal_lines': List[int] - y-coordinates of horizontal grid lines
    """
    if img is None:
        return {'success': False, 'category_grid': None, 'color_names': None, 'grid_bounds': None}

    # Convert to HSV for better color detection
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # Define range for blue color in HSV (for border detection)
    lower_blue = np.array([100, 50, 50])
    upper_blue = np.array([130, 200, 200])

    # Create mask for blue areas (grid borders)
    blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)

    # Apply morphological operations to clean up the mask
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    blue_mask = cv2.morphologyEx(blue_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    blue_mask = cv2.morphologyEx(blue_mask, cv2.MORPH_OPEN, kernel, iterations=1)

    # Invert mask to focus on dark blue (grid) areas instead of white
    inverted_mask = cv2.bitwise_not(blue_mask)

    # Find grid bounds
    bounds = find_grid_bounds(inverted_mask)
    if not bounds:
        return {'success': False, 'category_grid': None, 'color_names': None, 'grid_bounds': None}

    left, top, right, bottom = bounds

    # Create mask to isolate low-saturation background (mask out pieces)
    background_mask = create_background_mask(img, bounds)
    
    # Check if mask creation failed
    if background_mask is None:
        return {'success': False, 'category_grid': None, 'color_names': None, 'grid_bounds': None}

    # Detect grid lines from the background
    vertical_lines, horizontal_lines = detect_grid_lines_from_background(background_mask, bounds)

    # Extract colors from grid cells using detected lines
    color_grid, vertical_lines, horizontal_lines = extract_grid_cells_from_lines(
        img, vertical_lines, horizontal_lines, bounds
    )


    # Categorize colors
    category_grid = categorize_colors(color_grid)

    # Get color names list
    color_names = list(PIECE_COLORS.keys())

    return {
        'success': True,
        'category_grid': category_grid,
        'color_names': color_names,
        'grid_bounds': bounds,
        'img': img,
        'vertical_lines': vertical_lines,
        'horizontal_lines': horizontal_lines,
    }


def get_grid_data(image_path: str) -> Dict[str, Any]:
    """
    Extract grid data from game screenshot file.

    Args:
        image_path: Path to the game screenshot

    Returns:
        dict: Grid data (see get_grid_data_from_image for details)
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Could not read {image_path}")
    return get_grid_data_from_image(img)


def create_grid_template(grid_bounds, vertical_lines, horizontal_lines):
    """
    Create a reusable grid template with just the grid lines.
    
    Args:
        grid_bounds: (left, top, right, bottom) tuple
        vertical_lines: List of x-coordinates for vertical lines
        horizontal_lines: List of y-coordinates for horizontal lines
    
    Returns:
        numpy.ndarray: Template image with grid lines
    """
    left, top, right, bottom = grid_bounds
    width = right - left
    height = bottom - top
    
    # Create clean white canvas
    template = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Draw clean grid lines - thin and subtle
    grid_color = (200, 200, 200)  # Light gray
    line_thickness = 1
    
    # Draw vertical lines
    for x in vertical_lines:
        cv2.line(template, (x, 0), (x, height), grid_color, line_thickness, cv2.LINE_AA)
    
    # Draw horizontal lines
    for y in horizontal_lines:
        cv2.line(template, (0, y), (width, y), grid_color, line_thickness, cv2.LINE_AA)
    
    return template


def draw_pieces_on_template(template, category_grid, vertical_lines, horizontal_lines):
    """
    Draw colored pieces on a grid template.
    
    Args:
        template: Pre-rendered grid template
        category_grid: 2D array of piece categories
        vertical_lines: List of x-coordinates for vertical lines
        horizontal_lines: List of y-coordinates for horizontal lines
    
    Returns:
        numpy.ndarray: Image with pieces drawn
    """
    # Make a copy of the template
    result = template.copy()
    
    # Get distinct colors for each category
    piece_colors = get_distinct_colors()
    
    # Draw clean colored circles
    rows, cols = category_grid.shape[:2]
    for row in range(rows):
        for col in range(cols):
            if col + 1 < len(vertical_lines) and row + 1 < len(horizontal_lines):
                # Calculate cell center
                cell_x = (vertical_lines[col] + vertical_lines[col + 1]) // 2
                cell_y = (horizontal_lines[row] + horizontal_lines[row + 1]) // 2
                
                # Calculate cell dimensions for radius
                cell_width = vertical_lines[col + 1] - vertical_lines[col]
                cell_height = horizontal_lines[row + 1] - horizontal_lines[row]
                radius = int(min(cell_width, cell_height) * 0.38)
                
                # Get the piece category and corresponding color
                category = category_grid[row, col]
                bgr_color = piece_colors[category]
                
                # Draw clean filled circle with anti-aliasing
                cv2.circle(result, (cell_x, cell_y), radius, bgr_color, -1, cv2.LINE_AA)
    
    return result


def create_visualization_from_grid(grid_data, output_path=None):
    """
    Create a clean, minimalistic visualization image from grid data.

    Args:
        grid_data: Dictionary returned from get_grid_data()
        output_path: Optional path to save the visualization image. If None, only returns the image.

    Returns:
        numpy.ndarray: Clean minimalistic visualization
    """
    if not grid_data['success']:
        return None

    category_grid = grid_data['category_grid']
    bounds = grid_data['grid_bounds']
    vertical_lines = grid_data['vertical_lines']
    horizontal_lines = grid_data['horizontal_lines']

    # Create template if not cached in grid_data
    if 'template' not in grid_data:
        template = create_grid_template(bounds, vertical_lines, horizontal_lines)
        grid_data['template'] = template
    else:
        template = grid_data['template']
    
    # Draw pieces on template
    result = draw_pieces_on_template(template, category_grid, vertical_lines, horizontal_lines)

    # Save the visualization if output path is provided
    if output_path is not None:
        cv2.imwrite(output_path, result)

    return result


def create_grid_from_colors(image_path, output_path="grid_mask.png"):
    """
    Legacy function for backward compatibility.
    Detect game grid and create visualization in one step.
    """
    grid_data = get_grid_data(image_path)
    if grid_data['success']:
        create_visualization_from_grid(grid_data, "image_grided.png")
        return grid_data['category_grid'], grid_data['img']
    else:
        return None, None


if __name__ == "__main__":
    # Example usage
    grid_data = get_grid_data("image.png")
    if grid_data['success']:
        create_visualization_from_grid(grid_data)

    print(grid_data['category_grid'])


