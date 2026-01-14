import mss
import win32gui # type: ignore
import ctypes
import cv2
import time
import numpy as np
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import threading

from src.ui.window_selector import select_window
from src.vision.grid_detector import (get_grid_data_from_image, create_visualization_from_grid, 
                                       create_grid_template, draw_pieces_on_template)
from src.core.game_logic import get_match_candidates
from src.core.config import (UPDATE_INTERVAL_MS, RETRY_INTERVAL_MS, ARROW_COLOR_BGR, ARROW_THICKNESS,
                    MAX_DETECTION_FAILURES, WINDOW_MAX_WIDTH, WINDOW_MAX_HEIGHT,
                    INFO_PANEL_HEIGHT, INFO_PANEL_BG_COLOR, INFO_PANEL_TEXT_COLOR)

def show_window_selector():
    ctypes.windll.user32.SetProcessDPIAware()

    hwnd, window_title = select_window()
    if not hwnd:
        raise Exception("No window selected!")
        
    print(f"Selected window: {window_title}")
    return win32gui.GetWindowRect(hwnd)


def crop_to_grid(img, bounds):
    """Crop image to just the grid area.

    Args:
        img: The full visualization image.
        bounds: (left, top, right, bottom) tuple of grid boundaries.

    Returns:
        Cropped image containing only the grid.
    """
    left, top, right, bottom = bounds
    return img[top:bottom, left:right].copy()


def draw_move_indicator(img, grid_data, best_move):
    """
    Draw a clean arrow and highlight indicating the best move on the grid.

    Args:
        img: The cropped grid image (numpy array).
        grid_data: Dictionary from get_grid_data().
        best_move: Dictionary with 'tile' (row, col), 'move' direction, 'score'.

    Returns:
        Image with clean arrow and circle drawn on the grid.
    """
    if not best_move:
        return img

    vertical_lines = grid_data['vertical_lines']
    horizontal_lines = grid_data['horizontal_lines']

    tile_row, tile_col = best_move['tile']
    direction = best_move['move']

    # Calculate cell center
    cell_x = (vertical_lines[tile_col] + vertical_lines[tile_col + 1]) // 2
    cell_y = (horizontal_lines[tile_row] + horizontal_lines[tile_row + 1]) // 2

    # Calculate arrow endpoint based on direction
    cell_width = vertical_lines[tile_col + 1] - vertical_lines[tile_col]
    cell_height = horizontal_lines[tile_row + 1] - horizontal_lines[tile_row]

    arrow_length = int(min(cell_width, cell_height) * 0.75)

    end_x, end_y = cell_x, cell_y
    if direction == "right":
        end_x = cell_x + arrow_length
    elif direction == "down":
        end_y = cell_y + arrow_length
    elif direction == "left":
        end_x = cell_x - arrow_length
    elif direction == "up":
        end_y = cell_y - arrow_length

    # Draw clean circle around the tile
    radius = int(min(cell_width, cell_height) * 0.48)
    circle_color = (0, 180, 0)  # Clean green
    cv2.circle(img, (cell_x, cell_y), radius, circle_color, 3, cv2.LINE_AA)

    # Draw clean arrow
    arrow_color = (0, 180, 0)  # Clean green
    cv2.arrowedLine(img, (cell_x, cell_y), (end_x, end_y), 
                    arrow_color, 3, tipLength=0.3, line_type=cv2.LINE_AA)

    return img


class SolverWindow:
    """Tkinter window with grid image and real text footer."""
    
    def __init__(self, window_rect, static_grid_data):
        self.root = tk.Tk()
        self.root.title("Match-3 Solver • AI Assistant")
        self.root.configure(bg='white')
        
        # Store processing data
        self.window_rect = window_rect
        self.static_grid_data = static_grid_data
        self.previous_category_grid = None
        self.failed_detections = 0
        
        # Grid display (image canvas)
        self.canvas = tk.Canvas(self.root, bg='white', highlightthickness=0)
        self.canvas.pack(padx=0, pady=0)
        
        # Separator
        separator = ttk.Separator(self.root, orient='horizontal')
        separator.pack(fill='x')
        
        # Footer frame with real text
        footer = tk.Frame(self.root, bg='#f5f5f5', padx=20, pady=15)
        footer.pack(fill='x')
        
        # Text labels with system fonts
        self.line1_label = tk.Label(
            footer, 
            text="Starting solver...", 
            font=('Segoe UI', 10),
            bg='#f5f5f5',
            fg='#3c3c3c',
            anchor='w'
        )
        self.line1_label.pack(anchor='w')
        
        self.line2_label = tk.Label(
            footer,
            text="",
            font=('Segoe UI', 10),
            bg='#f5f5f5',
            fg='#3c3c3c',
            anchor='w'
        )
        self.line2_label.pack(anchor='w', pady=(5, 0))
        
        self.current_photo = None
        self.running = True
        self.canvas_image_id = None
        
        # Cache for preventing unnecessary updates
        self.last_text1 = ""
        self.last_text2 = ""
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Start processing loop using after()
        self.root.after(300, self.process_frame)
        
    
    def process_frame(self):
        """Process one frame - called periodically by after()"""
        if not self.running:
            return
        
        try:
            left, top, right, bottom = self.window_rect
            
            with mss.mss() as sct:
                monitor = {
                    "top": top,
                    "left": left,
                    "width": right - left,
                    "height": bottom - top
                }
                screenshot = sct.grab(monitor)
            
            # Convert mss screenshot to numpy array
            img = np.array(screenshot)
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            
            # Extract grid data
            grid_data = get_grid_data_from_image(img)
            
            if grid_data['success']:
                self.failed_detections = 0
                category_grid = grid_data['category_grid']
                
                # Get all possible moves
                start_time = time.time()
                candidates = get_match_candidates(category_grid)
                elapsed = time.time() - start_time
                
                # Use static template and only redraw pieces
                viz_img = draw_pieces_on_template(
                    self.static_grid_data['template'],
                    category_grid,
                    self.static_grid_data['vertical_lines'],
                    self.static_grid_data['horizontal_lines']
                )
                
                best_move = None
                if candidates:
                    best_move = max(candidates, key=lambda x: x['score'])
                    print(f"Best Move: {best_move['tile']} -> {best_move['move']} (Score: {best_move['score']}) | Total candidates: {len(candidates)} | {elapsed:.3f}s")
                    viz_img = draw_move_indicator(viz_img, self.static_grid_data, best_move)
                else:
                    print(f"No valid moves found! | {elapsed:.3f}s")
                
                # Resize for display
                viz_img = resize_image_for_display(viz_img)
                
                # Update display
                self.update_display(viz_img, best_move, len(candidates) if candidates else 0)
            else:
                self.failed_detections += 1
                if self.failed_detections >= MAX_DETECTION_FAILURES:
                    print("Too many detection failures.")
                    self.running = False
                    return
        
        except Exception as e:
            print(f"Error processing frame: {e}")
        
        # Schedule next frame (300ms = ~3 FPS)
        if self.running:
            self.root.after(300, self.process_frame)
    
    def update_display(self, cv_image, best_move, total_candidates):
        """Update grid image and footer text."""
        if not self.running:
            return
            
        try:
            # Convert OpenCV BGR to RGB
            rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            # Update canvas size only if changed
            img_width, img_height = pil_image.size
            if self.canvas.winfo_width() != img_width or self.canvas.winfo_height() != img_height:
                self.canvas.config(width=img_width, height=img_height)
            
            # Convert to PhotoImage and display
            self.current_photo = ImageTk.PhotoImage(pil_image)
            
            # Update existing image instead of deleting and recreating
            if self.canvas_image_id is None:
                self.canvas_image_id = self.canvas.create_image(0, 0, image=self.current_photo, anchor='nw')
            else:
                self.canvas.itemconfig(self.canvas_image_id, image=self.current_photo)
            
            # Update text labels only if changed
            if best_move:
                row, col = best_move['tile']
                direction_text = best_move['move'].upper()
                text1 = f"Best Move: Row {row}, Col {col} → {direction_text}  |  Score: {best_move['score']}"
                text2 = f"Total Valid Moves: {total_candidates}"
                
                if text1 != self.last_text1:
                    self.line1_label.config(text=text1)
                    self.last_text1 = text1
                
                if text2 != self.last_text2:
                    self.line2_label.config(text=text2)
                    self.last_text2 = text2
        except tk.TclError:
            self.running = False
    
    def on_close(self):
        """Handle window close event."""
        self.running = False
        self.root.quit()
        self.root.destroy()
    
    def is_running(self):
        """Check if window is still open."""
        return self.running


def resize_image_for_display(img):
    """Resize image to fit within max window dimensions while maintaining aspect ratio.

    Args:
        img: The image to resize (numpy array).

    Returns:
        Resized image that fits within WINDOW_MAX_WIDTH x WINDOW_MAX_HEIGHT.
    """
    height, width = img.shape[:2]

    # Calculate scaling factor to fit within max dimensions
    scale_w = WINDOW_MAX_WIDTH / width if width > WINDOW_MAX_WIDTH else 1
    scale_h = WINDOW_MAX_HEIGHT / height if height > WINDOW_MAX_HEIGHT else 1
    scale = min(scale_w, scale_h)

    # Only resize if image is larger than max dimensions
    if scale < 1:
        new_width = int(width * scale)
        new_height = int(height * scale)
        return cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)

    return img


def main():
    print("╔══════════════════════════════════════╗")
    print("║   Match-3 Solver - AI Assistant     ║")
    print("╚══════════════════════════════════════╝")
    print("\n🎮 Controls:")
    print("  • Close window to quit")
    print("\n")

    # Select window first, before creating GUI
    rect = show_window_selector()
    if not rect:
        print("No window selected. Exiting...")
        return
    left, top, right, bottom = rect
    window_rect = (left, top, right, bottom)
    
    failed_detections = 0
    
    # Initial capture to set up the static grid template
    print("Initializing grid template...")
    with mss.mss() as sct:
        monitor = {
            "top": top,
            "left": left,
            "width": right - left,
            "height": bottom - top
        }
        screenshot = sct.grab(monitor)
    
    img = np.array(screenshot)
    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    initial_grid_data = get_grid_data_from_image(img)
    
    if not initial_grid_data['success']:
        print("Failed to detect grid. Please ensure the game window is visible.")
        return
    
    # Create static template once
    template = create_grid_template(
        initial_grid_data['grid_bounds'],
        initial_grid_data['vertical_lines'],
        initial_grid_data['horizontal_lines']
    )
    
    # Store grid structure for reuse
    static_grid_data = {
        'vertical_lines': initial_grid_data['vertical_lines'],
        'horizontal_lines': initial_grid_data['horizontal_lines'],
        'grid_bounds': initial_grid_data['grid_bounds'],
        'template': template
    }
    
    print("Grid template initialized. Starting solver...\n")
    
    # Create Tkinter window with processing data
    solver_window = SolverWindow(window_rect, static_grid_data)
    
    # Start Tkinter event loop (this keeps window responsive)
    solver_window.root.mainloop()
    
    print("Application closed.")


if __name__ == "__main__":
    main()