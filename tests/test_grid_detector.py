"""Tests for grid detector module."""

import pytest
import numpy as np
import cv2
from src.vision.grid_detector import (
    categorize_colors,
    get_distinct_colors,
)


def test_get_distinct_colors():
    """Test that distinct colors are generated for each piece type."""
    colors = get_distinct_colors()
    
    # Should have 5 colors (one per piece type)
    assert len(colors) == 5
    
    # Each color should be a BGR tuple
    for color in colors:
        assert isinstance(color, tuple)
        assert len(color) == 3
        # Values should be in valid BGR range
        assert all(0 <= c <= 255 for c in color)


def test_categorize_colors_simple():
    """Test color categorization with simple color grid."""
    # Create a simple 2x2 grid with mock HSV samples
    # Each cell contains array of HSV samples
    
    # Brown (hue ~10)
    brown_sample = np.array([[10, 200, 200]])
    # Yellow (hue ~25)
    yellow_sample = np.array([[25, 200, 200]])
    
    color_grid = [
        [brown_sample, yellow_sample],
        [yellow_sample, brown_sample]
    ]
    
    category_grid = categorize_colors(color_grid)
    
    # Should return 2x2 grid
    assert category_grid.shape == (2, 2)
    
    # All values should be valid category indices (0-4)
    assert np.all((category_grid >= 0) & (category_grid < 5))
    
    # Should categorize similar colors to same category
    assert category_grid[0, 0] == category_grid[1, 1]  # Both brown
    assert category_grid[0, 1] == category_grid[1, 0]  # Both yellow


def test_categorize_colors_low_saturation():
    """Test that low saturation samples are handled."""
    # Create samples with very low saturation (background/empty)
    low_sat_sample = np.array([[50, 10, 100]])  # Low saturation
    
    color_grid = [[low_sat_sample]]
    
    category_grid = categorize_colors(color_grid)
    
    # Should still assign a category
    assert category_grid.shape == (1, 1)
    assert 0 <= category_grid[0, 0] < 5
