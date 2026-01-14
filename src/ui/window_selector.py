import tkinter as tk
from tkinter import ttk, messagebox
import win32gui  # type: ignore
import win32process  # type: ignore
import psutil


def get_program_name(hwnd):
    """Get the program/process name for a window"""
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        process = psutil.Process(pid)
        return process.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
        return "Unknown"


def get_all_windows():
    """Get all visible windows with their hwnd, program name, and titles"""
    windows = []
    
    def enum_windows_callback(hwnd, lParam):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title.strip():  # Only include windows with titles
                program_name = get_program_name(hwnd)
                windows.append((hwnd, program_name, title))
        return True
    
    win32gui.EnumWindows(enum_windows_callback, 0)
    return windows


class WindowSelector:
    def __init__(self, callback=None):
        self.selected_hwnd = None
        self.selected_title = None
        self.callback = callback
        self.root = None
        self.all_windows = []
        self.search_var = None
        
    def show(self):
        """Display the modern window selector GUI"""
        self.root = tk.Tk()
        self.root.title("🎯 Match-3 Solver - Select Game Window")
        self.root.geometry("750x600")
        self.root.resizable(True, True)
        self.root.minsize(600, 400)
        
        # Modern color scheme
        bg_color = "#f5f6fa"
        accent_color = "#4834d4"
        header_bg = "#ffffff"
        
        self.root.configure(bg=bg_color)
        
        # Get all windows
        windows = get_all_windows()
        self.all_windows = windows
        self.windows = windows  # Filtered list
        
        # Header Frame
        header_frame = tk.Frame(self.root, bg=header_bg, relief=tk.FLAT)
        header_frame.pack(fill=tk.X, padx=0, pady=0)
        
        # Title with icon
        title_label = tk.Label(
            header_frame, 
            text="🎮 Select Game Window",
            font=("Segoe UI", 16, "bold"),
            bg=header_bg,
            fg="#2c3e50"
        )
        title_label.pack(pady=15)
        
        # Subtitle
        subtitle_label = tk.Label(
            header_frame,
            text="Choose the window containing your Match-3 game",
            font=("Segoe UI", 9),
            bg=header_bg,
            fg="#7f8c8d"
        )
        subtitle_label.pack(padx=20, pady=5)
        
        # Add bottom spacing
        tk.Frame(header_frame, bg=header_bg, height=10).pack()
        
        # Search Frame
        search_frame = tk.Frame(self.root, bg=bg_color)
        search_frame.pack(fill=tk.X, padx=20, pady=15)
        
        search_label = tk.Label(
            search_frame,
            text="🔍 Search:",
            font=("Segoe UI", 10),
            bg=bg_color,
            fg="#2c3e50"
        )
        search_label.pack(side=tk.LEFT, padx=(0, 10))
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._on_search)
        
        search_entry = ttk.Entry(
            search_frame,
            textvariable=self.search_var,
            font=("Segoe UI", 10),
            width=50
        )
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        search_entry.focus()
        
        # Clear search button
        clear_btn = tk.Button(
            search_frame,
            text="✕",
            command=self._clear_search,
            font=("Segoe UI", 10),
            bg="#e74c3c",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=10
        )
        clear_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # Treeview Frame
        tree_frame = tk.Frame(self.root, bg=bg_color)
        tree_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        # Create scrollbars
        vsb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        
        hsb = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Style for Treeview
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Custom.Treeview",
            background="white",
            foreground="#2c3e50",
            fieldbackground="white",
            borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Custom.Treeview.Heading",
            background=accent_color,
            foreground="white",
            borderwidth=0,
            font=("Segoe UI", 10, "bold")
        )
        style.map("Custom.Treeview", background=[("selected", accent_color)])
        
        # Create Treeview
        self.tree = ttk.Treeview(
            tree_frame,
            columns=("process", "name"),
            height=15,
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
            style="Custom.Treeview",
            selectmode="browse"
        )
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)
        
        # Define column headings and widths
        self.tree.column("#0", width=0, stretch=tk.NO)
        self.tree.column("process", anchor=tk.W, width=180)
        self.tree.column("name", anchor=tk.W, width=450)
        
        self.tree.heading("#0", text="", anchor=tk.W)
        self.tree.heading("process", text="📦 Process", anchor=tk.W)
        self.tree.heading("name", text="🪟 Window Title", anchor=tk.W)
        
        # Populate tree
        self._populate_tree(windows)
        
        # Bind events
        self.tree.bind("<Double-Button-1>", lambda e: self._on_select())
        self.tree.bind("<Return>", lambda e: self._on_select())
        
        # Info label
        info_frame = tk.Frame(self.root, bg=bg_color)
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        
        info_label = tk.Label(
            info_frame,
            text=f"📊 Found {len(windows)} windows • Double-click or press Enter to select",
            font=("Segoe UI", 9),
            bg=bg_color,
            fg="#7f8c8d"
        )
        info_label.pack(side=tk.LEFT)
        
        # Button frame with modern styling
        button_frame = tk.Frame(self.root, bg=bg_color)
        button_frame.pack(pady=15, fill=tk.X, padx=20)
        
        # Select button (modern style)
        select_btn = tk.Button(
            button_frame,
            text="✓ Select Window",
            command=self._on_select,
            font=("Segoe UI", 11, "bold"),
            bg=accent_color,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=30,
            pady=10
        )
        select_btn.pack(side=tk.RIGHT, padx=5)
        
        # Refresh button
        refresh_btn = tk.Button(
            button_frame,
            text="🔄 Refresh",
            command=self._refresh_windows,
            font=("Segoe UI", 10),
            bg="#95a5a6",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=20,
            pady=10
        )
        refresh_btn.pack(side=tk.RIGHT, padx=5)
        
        # Cancel button
        cancel_btn = tk.Button(
            button_frame,
            text="✕ Cancel",
            command=self._on_cancel,
            font=("Segoe UI", 10),
            bg="#95a5a6",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=20,
            pady=10
        )
        cancel_btn.pack(side=tk.RIGHT, padx=5)
        
        # Keyboard shortcuts
        self.root.bind("<Escape>", lambda e: self._on_cancel())
        
        # Center window on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (self.root.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (self.root.winfo_height() // 2)
        self.root.geometry(f"+{x}+{y}")
        
        self.root.mainloop()
        
        # Destroy window after mainloop exits
        try:
            self.root.destroy()
        except:
            pass
        
        return self.selected_hwnd, self.selected_title
    
    def _populate_tree(self, windows):
        """Populate tree with window data"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Insert data with alternating row colors
        for i, (hwnd, program_name, title) in enumerate(windows):
            tags = ("evenrow",) if i % 2 == 0 else ("oddrow",)
            self.tree.insert("", tk.END, values=(program_name, title), tags=tags)
        
        # Configure row colors
        self.tree.tag_configure("evenrow", background="#ffffff")
        self.tree.tag_configure("oddrow", background="#f8f9fa")
    
    def _on_search(self, *args):
        """Filter windows based on search text"""
        search_text = self.search_var.get().lower()
        
        if not search_text:
            filtered_windows = self.all_windows
        else:
            filtered_windows = [
                (hwnd, prog, title) 
                for hwnd, prog, title in self.all_windows
                if search_text in prog.lower() or search_text in title.lower()
            ]
        
        self.windows = filtered_windows
        self._populate_tree(filtered_windows)
    
    def _clear_search(self):
        """Clear search field"""
        self.search_var.set("")
    
    def _refresh_windows(self):
        """Refresh the list of windows"""
        self.all_windows = get_all_windows()
        self.windows = self.all_windows
        self._clear_search()
        self._populate_tree(self.all_windows)
    
    def _on_select(self):
        """Handle select button click"""
        selection = self.tree.selection()
        if selection:
            # Get the index of the selected item
            item = selection[0]
            index = self.tree.index(item)
            self.selected_hwnd, _, self.selected_title = self.windows[index]

            # Bring the selected window to the foreground
            try:
                win32gui.SetForegroundWindow(self.selected_hwnd)
            except Exception as e:
                print(f"⚠️  Warning: Could not bring window to foreground: {e}")

            if self.callback:
                self.callback(self.selected_hwnd, self.selected_title)
            
            # Exit mainloop immediately
            self.root.quit()
        else:
            # Show modern error message
            messagebox.showwarning(
                "No Selection",
                "Please select a window from the list before clicking Select.",
                parent=self.root
            )
    
    def _destroy_window(self):
        """Safely destroy the window"""
        try:
            self.root.quit()
            self.root.destroy()
        except:
            pass
    
    def _on_cancel(self):
        """Handle cancel button click"""
        self.root.quit() 


def select_window():
    """Convenience function to show window selector and return selected hwnd and title"""
    selector = WindowSelector()
    return selector.show()
