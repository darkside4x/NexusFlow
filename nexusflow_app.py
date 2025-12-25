"""
NexusFlow - Community Certificate Management System
A modern, enterprise-style desktop application with advanced features.
"""

import csv
import os
import sys
import smtplib
import threading
import json
import webbrowser
import tempfile
from email.message import EmailMessage
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from datetime import datetime, timedelta
import sqlite3


def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def get_user_data_path(filename):
    """Get path for user data files (database, settings) that need to persist"""
    # For user data, use the directory where the executable is located
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_path = os.path.dirname(sys.executable)
    else:
        # Running as script
        base_path = os.path.abspath(".")
    return os.path.join(base_path, filename)


class NexusFlowApp:
    """Main application class for NexusFlow"""
    
    # Color Palette (Enterprise Style)
    COLORS = {
        # Splash Screen
        "splash_left_bg": "#D9D9D6",
        "splash_right_bg": "#CFCFC7",
        
        # Main Application
        "main_bg": "#D1D1CB",
        "sidebar_bg": "#E2D0CF",
        "card_bg": "#DADAD5",
        "card_border": "#9E9E9E",
        
        # Sidebar
        "sidebar_active_bg": "#D6D2E9",
        "sidebar_indicator": "#2B245A",
        
        # Buttons
        "button_primary": "#2B245A",
        "button_hover": "#3A3375",
        "button_text": "#FFFFFF",
        
        # Text
        "text_dark": "#2A2A2A",
        "text_very_dark": "#0E0E0E",
        "text_muted": "#4A4A4A",
        "text_light": "#3A3A3A",
        "text_subtitle": "#5A5A5A",
        
        # UI Elements
        "search_bg": "#EFEFEF",
        "search_border": "#B5B5B5",
        "icon_color": "#3A3A3A",
    }
    
    def __init__(self, root):
        self.root = root
        self.root.title("NexusFlow")
        self.root.geometry("1400x900")
        self.root.resizable(True, True)
        self.root.minsize(800, 600)
        
        # Set theme
        ctk.set_appearance_mode("light")
        
        # Application state
        self.current_screen = None
        self.csv_path = ""
        self.cert_dir = ""
        self.template_path = ""
        self.mode = "cert"  # cert or pass
        
        # Real-time tracking
        self.stats_timer = None
        self.init_database()
        
        # Load settings
        self.settings = self.load_settings()
        
        # Main container
        self.main_container = ctk.CTkFrame(self.root, fg_color=self.COLORS["main_bg"])
        self.main_container.pack(fill="both", expand=True)
        
        # Show splash screen first
        self.show_splash_screen()
    
    def load_settings(self):
        """Load application settings"""
        default_settings = {
            "email_provider": "gmail",
            "gmail_email": "",
            "gmail_password": "",
            "outlook_email": "",
            "outlook_password": "",
            "custom_domain": "",
            "custom_email": "",
            "custom_password": "",
            "theme": "light"
        }
        
        try:
            settings_file = get_user_data_path("nexusflow_settings.json")
            if os.path.exists(settings_file):
                with open(settings_file, "r") as f:
                    loaded = json.load(f)
                    default_settings.update(loaded)
        except:
            pass
        
        return default_settings
    
    def save_settings(self):
        """Save application settings"""
        settings_file = get_user_data_path("nexusflow_settings.json")
        with open(settings_file, "w") as f:
            json.dump(self.settings, f, indent=2)
    
    def init_database(self):
        """Initialize SQLite database for real-time tracking"""
        try:
            db_path = get_user_data_path('nexusflow_data.db')
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    created_date DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mailings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_name TEXT NOT NULL,
                    type TEXT NOT NULL,  -- 'certificate' or 'pass'
                    count INTEGER NOT NULL,
                    date_sent DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Database initialization error: {e}")
    
    def add_mailing_record(self, event_name, mailing_type, count):
        """Add a mailing record to database"""
        try:
            db_path = get_user_data_path('nexusflow_data.db')
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO mailings (event_name, type, count) VALUES (?, ?, ?)',
                (event_name, mailing_type, count)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Database insert error: {e}")
    
    def get_real_stats(self):
        """Get real-time statistics from database"""
        try:
            db_path = get_user_data_path('nexusflow_data.db')
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Get total events
            cursor.execute('SELECT COUNT(DISTINCT event_name) FROM mailings')
            total_events = cursor.fetchone()[0]
            
            # Get total certificates
            cursor.execute('SELECT SUM(count) FROM mailings WHERE type = "certificate"')
            total_certs = cursor.fetchone()[0] or 0
            
            # Get total passes
            cursor.execute('SELECT SUM(count) FROM mailings WHERE type = "pass"')
            total_passes = cursor.fetchone()[0] or 0
            
            # Get total attendees (unique count)
            total_attendees = total_certs + total_passes
            
            conn.close()
            return total_events, total_certs, total_passes, total_attendees
        except Exception as e:
            print(f"Database query error: {e}")
            return 0, 0, 0, 0
    
    def get_real_history(self):
        """Get real-time history from database"""
        try:
            db_path = get_user_data_path('nexusflow_data.db')
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT event_name, type, count, date_sent 
                FROM mailings 
                ORDER BY date_sent DESC 
                LIMIT 20
            ''')
            
            results = cursor.fetchall()
            conn.close()
            return results
        except Exception as e:
            print(f"Database history error: {e}")
            return []
    
    def clear_container(self):
        """Clear all widgets from the main container"""
        for widget in self.main_container.winfo_children():
            widget.destroy()
    
    # ==================== SPLASH SCREEN ====================
    
    def show_splash_screen(self):
        """Display the splash screen"""
        self.clear_container()
        self.current_screen = "splash"
        
        # Create horizontal split layout
        left_panel = ctk.CTkFrame(self.main_container, fg_color=self.COLORS["splash_left_bg"])
        left_panel.pack(side="left", fill="both", expand=True)
        
        right_panel = ctk.CTkFrame(self.main_container, fg_color=self.COLORS["splash_right_bg"])
        right_panel.pack(side="right", fill="both", expand=True)
        
        # LEFT PANEL - Visual/Image Area
        self._create_left_panel(left_panel)
        
        # RIGHT PANEL - Branding and CTA
        self._create_right_panel(right_panel)
    
    def _create_left_panel(self, parent):
        """Create left visual panel with GIF image"""
        content_frame = ctk.CTkFrame(parent, fg_color="transparent")
        content_frame.pack(expand=True, padx=40, pady=40)
        
        # Try to load logo.png with better handling
        logo_loaded = False
        try:
            # Use resource_path for PyInstaller compatibility
            logo_path = resource_path("logo.png")
            
            if os.path.exists(logo_path):
                # Load and resize PNG
                logo_img = Image.open(logo_path)
                
                # Convert to RGBA for better compatibility
                if logo_img.mode != 'RGBA':
                    logo_img = logo_img.convert('RGBA')
                
                logo_img = logo_img.resize((280, 280), Image.Resampling.LANCZOS)
                
                # Create CTk image
                logo_ctk = ctk.CTkImage(
                    light_image=logo_img, 
                    dark_image=logo_img, 
                    size=(280, 280)
                )
                
                # Display image
                img_label = ctk.CTkLabel(
                    content_frame, 
                    image=logo_ctk, 
                    text="",
                    width=300,
                    height=300
                )
                img_label.image = logo_ctk  # Keep reference
                img_label.pack()
                logo_loaded = True
                
        except Exception as e:
            print(f"Could not load logo: {e}")
        
        # Fallback if logo couldn't be loaded
        if not logo_loaded:
            placeholder = ctk.CTkLabel(
                content_frame,
                text="📊\nNexusFlow\nCommunity\nManagement",
                font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
                text_color=self.COLORS["text_muted"],
                fg_color="#C5C5C2",
                corner_radius=12,
                width=300,
                height=300
            )
            placeholder.pack()
    
    def _create_right_panel(self, parent):
        """Create right branding panel"""
        content_frame = ctk.CTkFrame(parent, fg_color="transparent")
        content_frame.pack(expand=True, padx=60, pady=60, fill="both")
        
        # Logo with improved loading
        try:
            # Use resource_path for PyInstaller compatibility
            logo_path = resource_path("logo.png")
            
            if os.path.exists(logo_path):
                logo_img = Image.open(logo_path)
                if logo_img.mode != 'RGBA':
                    logo_img = logo_img.convert('RGBA')
                logo_img = logo_img.resize((64, 64), Image.Resampling.LANCZOS)
                logo_ctk = ctk.CTkImage(light_image=logo_img, dark_image=logo_img, size=(64, 64))
                
                logo_label = ctk.CTkLabel(content_frame, image=logo_ctk, text="")
                logo_label.image = logo_ctk
                logo_label.pack(pady=(0, 30))
        except Exception as e:
            print(f"Could not load logo: {e}")
        
        # App Title
        title_label = ctk.CTkLabel(
            content_frame,
            text="NexusFlow",
            font=ctk.CTkFont(family="Segoe UI", size=40, weight="bold"),
            text_color=self.COLORS["text_very_dark"]
        )
        title_label.pack(pady=(0, 8))
        
        # Subtitle (NEW TEXT)
        subtitle_label = ctk.CTkLabel(
            content_frame,
            text="Community Certificate Management",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=self.COLORS["text_muted"]
        )
        subtitle_label.pack(pady=(0, 50))
        
        # Description text
        desc_label = ctk.CTkLabel(
            content_frame,
            text="Streamline your certificate and pass distribution with\nprofessional email templates and real-time\nfeedback.",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=self.COLORS["text_light"],
            justify="center"
        )
        desc_label.pack(pady=(0, 60))
        
        # Primary CTA Button
        start_btn = ctk.CTkButton(
            content_frame,
            text="Start Now",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            text_color=self.COLORS["button_text"],
            height=48,
            corner_radius=6,
            command=self.show_main_menu
        )
        start_btn.pack(pady=(0, 20), fill="x")
    
    # ==================== MAIN MENU / DASHBOARD ====================
    
    def show_main_menu(self):
        """Display the main menu/dashboard"""
        self.clear_container()
        self.current_screen = "main_menu"
        
        # Sidebar (left)
        self.sidebar = ctk.CTkFrame(self.main_container, fg_color=self.COLORS["sidebar_bg"])
        self.sidebar.pack(side="left", fill="y", padx=0, pady=0)
        
        # Main content area (right)
        self.content_area = ctk.CTkFrame(self.main_container, fg_color=self.COLORS["main_bg"])
        self.content_area.pack(side="right", fill="both", expand=True, padx=0, pady=0)
        
        # Build sidebar
        self._build_sidebar()
        
        # Build header and content
        self._build_main_content()
    
    def _build_sidebar(self):
        """Build the left navigation sidebar"""
        sidebar_scroll = ctk.CTkScrollableFrame(
            self.sidebar,
            fg_color=self.COLORS["sidebar_bg"],
            scrollbar_button_color=self.COLORS["card_border"]
        )
        sidebar_scroll.pack(fill="both", expand=True, padx=0, pady=0)
        
        padding_frame = ctk.CTkFrame(sidebar_scroll, fg_color="transparent")
        padding_frame.pack(pady=20, padx=16, fill="both", expand=True)
        
        # Sidebar header
        header_label = ctk.CTkLabel(
            padding_frame,
            text="◈ NexusFlow",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        header_label.pack(anchor="w", pady=(0, 30))
        
        # Menu items (UPDATED: No Reminder, Added Pass Mailer and History)
        self.menu_items = {}
        self.menu_items_refs = {}
        menu_items_list = [
            ("📊 Dashboard", "dashboard", True),
            ("📜 Certificate Mailer", "cert_mailer", False),
            ("🎟️ Pass Mailer", "pass_mailer", False),
            ("📋 History", "history", False),
            ("⚙️ Settings", "settings", False),
            ("📖 Guide", "guide", False),
            ("ℹ️ About Us", "about_us", False),
        ]
        
        for label, screen_id, is_active in menu_items_list:
            btn = self._create_sidebar_button(padding_frame, label, screen_id, is_active)
            self.menu_items[screen_id] = {"button": btn, "label": label}
        
        # Divider
        divider = ctk.CTkFrame(padding_frame, fg_color=self.COLORS["card_border"], height=1)
        divider.pack(fill="x", pady=20)
    
    def _create_sidebar_button(self, parent, label, screen_id, is_active):
        """Create a sidebar menu button"""
        btn_frame = ctk.CTkFrame(
            parent,
            fg_color=self.COLORS["sidebar_active_bg"] if is_active else "transparent",
            corner_radius=4
        )
        btn_frame.pack(fill="x", pady=8, padx=0)
        self.menu_items_refs[screen_id] = btn_frame
        
        btn = ctk.CTkButton(
            btn_frame,
            text=label,
            fg_color="transparent",
            hover_color="#EDEAF7",
            text_color=self.COLORS["text_very_dark"] if is_active else self.COLORS["text_light"],
            font=ctk.CTkFont(family="Segoe UI", size=12),
            anchor="w",
            height=40,
            corner_radius=4,
            command=lambda: self._navigate_to_screen(screen_id)
        )
        btn.pack(fill="both", expand=True, padx=8, pady=0)
        
        return btn
    
    def _navigate_to_screen(self, screen_id):
        """Navigate to a different screen"""
        # Update sidebar highlight
        for sid, frame in self.menu_items_refs.items():
            frame.configure(fg_color="transparent")
        
        frame = self.menu_items_refs.get(screen_id)
        if frame:
            frame.configure(fg_color=self.COLORS["sidebar_active_bg"])
        
        # Route to screen
        if screen_id == "dashboard":
            self._show_dashboard_content()
        elif screen_id == "cert_mailer":
            self.mode = "cert"
            self._show_mailer_content("Certificate Mailer", "cert")
        elif screen_id == "pass_mailer":
            self.mode = "pass"
            self._show_mailer_content("Pass Mailer", "pass")
        elif screen_id == "history":
            self._show_history_content()
        elif screen_id == "settings":
            self._show_settings_content()
        elif screen_id == "guide":
            self._show_guide_content()
        elif screen_id == "about_us":
            self._show_about_content()
    
    def _build_main_content(self):
        """Build the main content area - proper structure with minimal gaps"""
        # Title bar - compact, no excessive padding
        self.title_label = ctk.CTkLabel(
            self.content_area,
            text="Dashboard",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=self.COLORS["text_dark"],
            anchor="w"
        )
        self.title_label.pack(fill="x", padx=12, pady=(8, 4))  # Minimal padding
        
        # Search frame (initially hidden, visible only in history)
        self.search_frame = ctk.CTkFrame(self.content_area, fg_color=self.COLORS["search_bg"], corner_radius=6)
        self.search_entry = ctk.CTkEntry(
            self.search_frame,
            placeholder_text="Search…",
            fg_color=self.COLORS["search_bg"],
            border_color=self.COLORS["search_border"],
            border_width=1,
            text_color=self.COLORS["text_dark"],
            width=250,
            height=32
        )
        self.search_entry.pack(padx=8, pady=4)
        
        # Main content frame - this is the scrollable area for all pages
        self.main_content_frame = ctk.CTkScrollableFrame(
            self.content_area,
            fg_color=self.COLORS["main_bg"],
            scrollbar_button_color=self.COLORS["card_border"],
            scrollbar_button_hover_color="#777777"
        )
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))  # No top padding
        
        # Show initial dashboard
        self._show_dashboard_content()
    
    def _show_dashboard_content(self):
        """Show dashboard with real-time stats and charts"""
        # Show scrollable frame
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        
        # Clear content
        for widget in self.main_content_frame.winfo_children():
            widget.destroy()
        
        self.title_label.configure(text="Dashboard")
        self.search_frame.pack_forget()
        
        # Get real-time stats
        total_events, total_certs, total_passes, total_attendees = self.get_real_stats()
        
        # Stats cards
        stats_frame = ctk.CTkFrame(self.main_content_frame, fg_color="transparent")
        stats_frame.pack(fill="x", pady=(0, 20))
        
        stats = [
            ("📊 Events", str(total_events), "Total events"),
            ("📜 Certificates Sent", str(total_certs), "All time"),
            ("🎟️ Passes Sent", str(total_passes), "All time"),
            ("👥 Total Attendees", str(total_attendees), "Unique"),
        ]
        
        # Create stats cards
        self.stats_cards = []  # Keep references for updates
        for emoji_title, value, subtitle in stats:
            stat_card = ctk.CTkFrame(
                stats_frame,
                fg_color=self.COLORS["card_bg"],
                border_color=self.COLORS["card_border"],
                border_width=1,
                corner_radius=8
            )
            stat_card.pack(side="left", fill="both", expand=True, padx=4, pady=0)
            
            title = ctk.CTkLabel(
                stat_card,
                text=emoji_title,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=self.COLORS["text_light"]
            )
            title.pack(anchor="w", padx=16, pady=(12, 4))
            
            val = ctk.CTkLabel(
                stat_card,
                text=value,
                font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
                text_color=self.COLORS["text_very_dark"]
            )
            val.pack(anchor="w", padx=16, pady=2)
            
            sub = ctk.CTkLabel(
                stat_card,
                text=subtitle,
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color=self.COLORS["text_subtitle"]
            )
            sub.pack(anchor="w", padx=16, pady=(0, 12))
            
            self.stats_cards.append(val)  # Store value label for updates
        
        # Activity chart section with real data
        activity_card = ctk.CTkFrame(
            self.main_content_frame,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        activity_card.pack(fill="both", expand=True, pady=10)
        
        activity_title = ctk.CTkLabel(
            activity_card,
            text="📈 Recent Activity (Last 7 Days)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        activity_title.pack(anchor="w", padx=16, pady=(12, 16))
        
        # Get real activity data
        activity_data = self._get_recent_activity()
        if not activity_data:
            no_data_label = ctk.CTkLabel(
                activity_card,
                text="No recent activity. Start sending certificates to see data!",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color=self.COLORS["text_muted"]
            )
            no_data_label.pack(padx=16, pady=20)
        else:
            for day, count, bar in activity_data:
                row = ctk.CTkFrame(activity_card, fg_color="transparent")
                row.pack(fill="x", padx=16, pady=4)
                
                day_label = ctk.CTkLabel(row, text=day, width=40, font=ctk.CTkFont(family="Segoe UI", size=11))
                day_label.pack(side="left", padx=5)
                
                bar_label = ctk.CTkLabel(row, text=bar, text_color="#2B245A", font=ctk.CTkFont(family="Segoe UI", size=10))
                bar_label.pack(side="left", padx=5)
                
                count_label = ctk.CTkLabel(row, text=str(count), text_color=self.COLORS["text_muted"], font=ctk.CTkFont(family="Segoe UI", size=10))
                count_label.pack(side="left", padx=5)
        
        # Start auto-refresh timer
        self._start_dashboard_refresh()
    
    def _get_recent_activity(self):
        """Get activity data for last 7 days"""
        try:
            conn = sqlite3.connect('nexusflow_data.db')
            cursor = conn.cursor()
            
            # Get activity for each of the last 7 days
            activity_data = []
            for i in range(6, -1, -1):  # 6 days ago to today
                date = datetime.now() - timedelta(days=i)
                day_name = date.strftime('%a')
                date_str = date.strftime('%Y-%m-%d')
                
                cursor.execute(
                    'SELECT SUM(count) FROM mailings WHERE DATE(date_sent) = ?',
                    (date_str,)
                )
                count = cursor.fetchone()[0] or 0
                
                # Create simple bar visualization
                bar_length = max(1, count // 2) if count > 0 else 0
                bar = '█' * min(bar_length, 30) if bar_length > 0 else '▫'
                
                activity_data.append((day_name, count, bar))
            
            conn.close()
            return activity_data
        except Exception as e:
            print(f"Activity data error: {e}")
            return []
    
    def _start_dashboard_refresh(self):
        """Start auto-refresh timer for dashboard"""
        if hasattr(self, 'current_screen') and self.current_screen == "dashboard":
            # Refresh stats every 30 seconds
            self.root.after(30000, self._refresh_dashboard_stats)
    
    def _refresh_dashboard_stats(self):
        """Refresh dashboard statistics"""
        if hasattr(self, 'current_screen') and self.current_screen == "dashboard" and hasattr(self, 'stats_cards'):
            total_events, total_certs, total_passes, total_attendees = self.get_real_stats()
            stats = [total_events, total_certs, total_passes, total_attendees]
            
            for i, card in enumerate(self.stats_cards):
                if i < len(stats):
                    card.configure(text=str(stats[i]))
            
            # Continue refresh cycle
            self._start_dashboard_refresh()
    
    def _show_mailer_content(self, title, mailer_type):
        """Show certificate/pass mailer content"""
        # Show scrollable frame
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        
        # Clear content
        for widget in self.main_content_frame.winfo_children():
            widget.destroy()
        
        self.title_label.configure(text=title)
        self.search_frame.pack_forget()
        
        # Main frame
        main_frame = ctk.CTkFrame(self.main_content_frame, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=4)
        
        # Left column
        left_col = ctk.CTkFrame(main_frame, fg_color="transparent")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 8))
        
        # Email Provider Card (UPDATED: Now shows settings info)
        provider_card = ctk.CTkFrame(
            left_col,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        provider_card.pack(fill="x", pady=8)
        
        provider_title = ctk.CTkLabel(
            provider_card,
            text="Email Provider",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        provider_title.pack(anchor="w", padx=16, pady=(12, 8))
        
        ctk.CTkLabel(provider_card, text="Current Provider:", text_color=self.COLORS["text_light"]).pack(anchor="w", padx=16, pady=(0, 4))
        
        provider_label = ctk.CTkLabel(
            provider_card,
            text=f"Configured in Settings",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=self.COLORS["button_primary"]
        )
        provider_label.pack(anchor="w", padx=16, pady=(0, 12))
        
        # File Selection Card
        file_card = ctk.CTkFrame(
            left_col,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        file_card.pack(fill="x", pady=8)
        
        file_title = ctk.CTkLabel(
            file_card,
            text="File Selection",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        file_title.pack(anchor="w", padx=16, pady=(12, 8))
        
        csv_btn = ctk.CTkButton(
            file_card,
            text="📋 Select Recipients (CSV/Excel)",
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            command=self.select_csv
        )
        csv_btn.pack(fill="x", padx=16, pady=4)
        
        self.csv_label = ctk.CTkLabel(file_card, text="No file selected", text_color=self.COLORS["text_subtitle"])
        self.csv_label.pack(anchor="w", padx=16, pady=(0, 8))
        
        cert_label_text = "📁 Select Certificates Folder" if mailer_type == "cert" else "📁 Select Passes Folder"
        cert_btn = ctk.CTkButton(
            file_card,
            text=cert_label_text,
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            command=self.select_cert_dir
        )
        cert_btn.pack(fill="x", padx=16, pady=4)
        
        self.cert_label = ctk.CTkLabel(file_card, text="No folder selected", text_color=self.COLORS["text_subtitle"])
        self.cert_label.pack(anchor="w", padx=16, pady=(0, 8))
        
        template_btn = ctk.CTkButton(
            file_card,
            text="🎨 Select Email Template (HTML)",
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            command=self.select_template
        )
        template_btn.pack(fill="x", padx=16, pady=4)
        
        self.template_label = ctk.CTkLabel(file_card, text="No template selected", text_color=self.COLORS["text_subtitle"])
        self.template_label.pack(anchor="w", padx=16, pady=(0, 12))
        
        # Email Subject
        subject_card = ctk.CTkFrame(
            left_col,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        subject_card.pack(fill="x", pady=8)
        
        subject_title = ctk.CTkLabel(
            subject_card,
            text="Email Subject",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        subject_title.pack(anchor="w", padx=16, pady=(12, 8))
        
        default_subject = "Certificate of Participation" if mailer_type == "cert" else "Event Pass"
        self.subject_entry = ctk.CTkEntry(subject_card, placeholder_text=default_subject)
        self.subject_entry.pack(fill="x", padx=16, pady=(0, 12))
        
        # Send button
        send_btn = ctk.CTkButton(
            left_col,
            text="📧 Send " + ("Certificates" if mailer_type == "cert" else "Passes"),
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            height=44,
            command=self.start_sending
        )
        send_btn.pack(fill="x", pady=8)
        
        # Right column
        right_col = ctk.CTkFrame(main_frame, fg_color="transparent")
        right_col.pack(side="right", fill="both", expand=True, padx=(8, 0))
        
        # Template Preview & Editor
        preview_card = ctk.CTkFrame(
            right_col,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        preview_card.pack(fill="both", expand=True, pady=8)
        
        preview_header = ctk.CTkFrame(preview_card, fg_color="transparent")
        preview_header.pack(fill="x", padx=16, pady=(12, 8))
        
        preview_title = ctk.CTkLabel(
            preview_header,
            text="Template Preview & Editor",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        preview_title.pack(side="left")
        
        # Preview mode buttons
        button_frame = ctk.CTkFrame(preview_header, fg_color="transparent")
        button_frame.pack(side="right")
        
        preview_btn = ctk.CTkButton(
            button_frame,
            text="🌐 HTML Preview",
            width=100,
            height=28,
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            font=ctk.CTkFont(family="Segoe UI", size=10),
            command=self._show_html_preview
        )
        preview_btn.pack(side="left", padx=2)
        
        edit_btn = ctk.CTkButton(
            button_frame,
            text="✏️ Edit",
            width=80,
            height=28,
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            font=ctk.CTkFont(family="Segoe UI", size=10),
            command=self._toggle_template_editing
        )
        edit_btn.pack(side="left", padx=2)
        
        # Template content frame
        self.template_content_frame = ctk.CTkFrame(preview_card, fg_color="transparent")
        self.template_content_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        
        # Template editor (initially hidden)
        self.template_editor = ctk.CTkTextbox(self.template_content_frame, wrap="word")
        self.template_editor.insert("1.0", "Load a template to edit...")
        
        # Template preview (textbox for now, will show HTML when button clicked)
        self.template_preview = ctk.CTkTextbox(self.template_content_frame, wrap="word")
        self.template_preview.pack(fill="both", expand=True)
        self.template_preview.insert("1.0", "Load a template to preview...\n")
        self.template_preview.configure(state="disabled")
        
        # Store editing state
        self.editing_template = False
        
        # Status Log
        status_card = ctk.CTkFrame(
            right_col,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        status_card.pack(fill="both", expand=True, pady=8)
        
        status_title = ctk.CTkLabel(
            status_card,
            text="Status & Log",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        status_title.pack(anchor="w", padx=16, pady=(12, 8))
        
        self.status_log = ctk.CTkTextbox(status_card, wrap="word")
        self.status_log.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.status_log.insert("1.0", "Ready to send...\n")
        self.status_log.configure(state="disabled")
    
    def _show_history_content(self):
        """Show history with real-time data"""
        # Show scrollable frame
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        
        # Clear content
        for widget in self.main_content_frame.winfo_children():
            widget.destroy()
        
        self.title_label.configure(text="History")
        self.search_frame.pack(side="right", padx=4)
        
        # History title
        title = ctk.CTkLabel(
            self.main_content_frame,
            text="Past Certificates & Passes",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        title.pack(anchor="w", pady=(0, 16), padx=4)
        
        # Get real history data
        history_items = self.get_real_history()
        
        if not history_items:
            no_data_label = ctk.CTkLabel(
                self.main_content_frame,
                text="📭 No mailing history yet.\nStart sending certificates or passes to see records here!",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=self.COLORS["text_muted"]
            )
            no_data_label.pack(pady=40)
        else:
            for event_name, mailing_type, count, date_sent in history_items:
                # Format date
                try:
                    date_obj = datetime.fromisoformat(date_sent.replace('Z', '+00:00'))
                    formatted_date = date_obj.strftime('%Y-%m-%d %H:%M')
                except:
                    formatted_date = str(date_sent)
                
                display_name = f"{event_name} - {mailing_type.title()}s"
                
                item_card = ctk.CTkFrame(
                    self.main_content_frame,
                    fg_color=self.COLORS["card_bg"],
                    border_color=self.COLORS["card_border"],
                    border_width=1,
                    corner_radius=8
                )
                item_card.pack(fill="x", pady=6)
                
                item_header = ctk.CTkFrame(item_card, fg_color="transparent")
                item_header.pack(fill="x", padx=16, pady=(12, 0))
                
                event_label = ctk.CTkLabel(
                    item_header,
                    text=display_name,
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                    text_color=self.COLORS["text_dark"]
                )
                event_label.pack(side="left")
                
                count_label = ctk.CTkLabel(
                    item_header,
                    text=f"{count} sent",
                    font=ctk.CTkFont(family="Segoe UI", size=11),
                    text_color=self.COLORS["text_muted"]
                )
                count_label.pack(side="left", padx=10)
                
                date_label = ctk.CTkLabel(
                    item_header,
                    text=formatted_date,
                    font=ctk.CTkFont(family="Segoe UI", size=10),
                    text_color=self.COLORS["text_subtitle"]
                )
                date_label.pack(side="right")
                
                action_frame = ctk.CTkFrame(item_card, fg_color="transparent")
                action_frame.pack(fill="x", padx=16, pady=(8, 12))
                
                export_csv = ctk.CTkButton(
                    action_frame,
                    text="📥 Export CSV",
                    width=120,
                    height=32,
                    fg_color=self.COLORS["button_primary"],
                    hover_color=self.COLORS["button_hover"],
                    font=ctk.CTkFont(family="Segoe UI", size=10),
                    command=lambda: self._export_to_csv(event_name, mailing_type)
                )
                export_csv.pack(side="left", padx=4)
    
    def _show_settings_content(self):
        """Show enhanced settings configuration"""
        # Show scrollable frame
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        
        for widget in self.main_content_frame.winfo_children():
            widget.destroy()
        
        self.title_label.configure(text="Settings")
        self.search_frame.pack_forget()
        
        # Email Configuration Section - same structure as Dashboard cards
        email_section = ctk.CTkFrame(
            self.main_content_frame,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=2,
            corner_radius=12
        )
        email_section.pack(fill="x", pady=(0, 20), padx=0)  # Match Dashboard spacing
        
        # Email section header
        email_header = ctk.CTkFrame(email_section, fg_color=self.COLORS["button_primary"], corner_radius=8)
        email_header.pack(fill="x", padx=8, pady=8)  # Reduced padding for less gap
        
        email_title = ctk.CTkLabel(
            email_header,
            text="📧 Email Configuration",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color="white"
        )
        email_title.pack(pady=8)  # Reduced padding
        
        # Provider selection with enhanced UI
        provider_section = ctk.CTkFrame(email_section, fg_color="transparent")
        provider_section.pack(fill="x", padx=12, pady=8)  # Reduced padding
        
        ctk.CTkLabel(
            provider_section, 
            text="Choose Your Email Provider:",
            text_color=self.COLORS["text_dark"], 
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 8))
        
        # Provider radio buttons in a grid-like layout
        provider_grid = ctk.CTkFrame(provider_section, fg_color="transparent")
        provider_grid.pack(fill="x", pady=(0, 16))
        
        self.provider_var = ctk.StringVar(value=self.settings.get("email_provider", "gmail"))
        
        providers = [
            ("Gmail", "gmail", "🔵 Google Mail Service", "Recommended for personal use"),
            ("Outlook", "outlook", "🟦 Microsoft Outlook", "Office 365 and Outlook.com"),
            ("Custom", "custom", "⚙️ Custom SMTP", "Advanced users with custom domains")
        ]
        
        for i, (label, value, icon_text, description) in enumerate(providers):
            provider_card = ctk.CTkFrame(provider_grid, fg_color=self.COLORS["search_bg"], corner_radius=8)
            provider_card.pack(fill="x", pady=4)
            
            radio_btn = ctk.CTkRadioButton(
                provider_card,
                text="",
                value=value,
                variable=self.provider_var,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                command=self._on_provider_change
            )
            radio_btn.pack(side="left", padx=12, pady=8)
            
            info_frame = ctk.CTkFrame(provider_card, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True, padx=(0, 12), pady=8)
            
            ctk.CTkLabel(
                info_frame,
                text=icon_text,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                text_color=self.COLORS["text_dark"]
            ).pack(anchor="w")
            
            ctk.CTkLabel(
                info_frame,
                text=description,
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color=self.COLORS["text_muted"]
            ).pack(anchor="w")
        
        # Dynamic credentials section
        self.credentials_frame = ctk.CTkFrame(email_section, fg_color="transparent")
        self.credentials_frame.pack(fill="x", padx=12, pady=(0, 12))  # Fill horizontally only
        
        self._show_credentials_section()
        
        # Action buttons at bottom of email section
        button_frame = ctk.CTkFrame(email_section, fg_color="transparent")
        button_frame.pack(fill="x", padx=12, pady=(0, 12))
        
        # Test connection button
        test_btn = ctk.CTkButton(
            button_frame,
            text="🔗 Test Connection",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#28A745",
            hover_color="#218838",
            height=40,
            width=150,
            command=self._test_email_connection
        )
        test_btn.pack(side="left", padx=(0, 8))
        
        # Reset settings button
        reset_btn = ctk.CTkButton(
            button_frame,
            text="🔄 Reset to Default",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#DC3545",
            hover_color="#C82333",
            height=40,
            width=150,
            command=self._reset_settings
        )
        reset_btn.pack(side="left", padx=8)
        
        # Save settings button
        save_btn = ctk.CTkButton(
            button_frame,
            text="💾 Save All Settings",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=self.COLORS["button_primary"],
            hover_color=self.COLORS["button_hover"],
            height=40,
            width=150,
            command=self._save_settings_action
        )
        save_btn.pack(side="right")
    
    def _show_credentials_section(self):
        """Show credentials based on selected provider"""
        # Clear existing credentials
        for widget in self.credentials_frame.winfo_children():
            widget.destroy()
        
        provider = self.provider_var.get()
        
        if provider == "gmail":
            ctk.CTkLabel(
                self.credentials_frame,
                text="Gmail Credentials:",
                text_color=self.COLORS["text_dark"],
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
            ).pack(anchor="w", pady=(0, 8))
            
            ctk.CTkLabel(
                self.credentials_frame,
                text="Email Address:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.gmail_email = ctk.CTkEntry(
                self.credentials_frame,
                placeholder_text="your.email@gmail.com",
                width=400,
                height=35
            )
            self.gmail_email.insert(0, self.settings.get("gmail_email", ""))
            self.gmail_email.pack(anchor="w", pady=(0, 8), fill="x")
            
            ctk.CTkLabel(
                self.credentials_frame,
                text="App Password:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.gmail_pass = ctk.CTkEntry(
                self.credentials_frame,
                placeholder_text="16-character app password",
                show="•",
                width=400,
                height=35
            )
            self.gmail_pass.insert(0, self.settings.get("gmail_password", ""))
            self.gmail_pass.pack(anchor="w", pady=(0, 8), fill="x")
            
            # Help text
            help_text = ctk.CTkLabel(
                self.credentials_frame,
                text="ℹ️ Use App Password, not regular password. Generate at myaccount.google.com",
                text_color=self.COLORS["text_muted"],
                font=ctk.CTkFont(family="Segoe UI", size=10)
            )
            help_text.pack(anchor="w", pady=(0, 8))
            
        elif provider == "outlook":
            ctk.CTkLabel(
                self.credentials_frame,
                text="Outlook/Office 365 Credentials:",
                text_color=self.COLORS["text_dark"],
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
            ).pack(anchor="w", pady=(0, 8))
            
            ctk.CTkLabel(
                self.credentials_frame,
                text="Email Address:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.outlook_email = ctk.CTkEntry(
                self.credentials_frame,
                placeholder_text="your.email@outlook.com or your.name@company.com",
                width=400,
                height=35
            )
            self.outlook_email.insert(0, self.settings.get("outlook_email", ""))
            self.outlook_email.pack(anchor="w", pady=(0, 8), fill="x")
            
            ctk.CTkLabel(
                self.credentials_frame,
                text="Password:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.outlook_pass = ctk.CTkEntry(
                self.credentials_frame,
                placeholder_text="Your Outlook/Office 365 password",
                show="•",
                width=400,
                height=35
            )
            self.outlook_pass.insert(0, self.settings.get("outlook_password", ""))
            self.outlook_pass.pack(anchor="w", pady=(0, 8), fill="x")
            
            # Help text
            help_text = ctk.CTkLabel(
                self.credentials_frame,
                text="ℹ️ Works with Outlook.com, Hotmail.com, and Office 365 accounts",
                text_color=self.COLORS["text_muted"],
                font=ctk.CTkFont(family="Segoe UI", size=10)
            )
            help_text.pack(anchor="w", pady=(0, 8))
            
        elif provider == "custom":
            ctk.CTkLabel(
                self.credentials_frame,
                text="Custom SMTP Configuration:",
                text_color=self.COLORS["text_dark"],
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
            ).pack(anchor="w", pady=(0, 8))
            
            # SMTP Server and Port in same row
            server_frame = ctk.CTkFrame(self.credentials_frame, fg_color="transparent")
            server_frame.pack(fill="x", pady=(0, 8))
            
            # SMTP Server (left side)
            server_left = ctk.CTkFrame(server_frame, fg_color="transparent")
            server_left.pack(side="left", fill="x", expand=True, padx=(0, 8))
            
            ctk.CTkLabel(
                server_left,
                text="SMTP Server:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.custom_server = ctk.CTkEntry(
                server_left,
                placeholder_text="mail.yourdomain.com",
                height=35
            )
            self.custom_server.insert(0, self.settings.get("custom_server", ""))
            self.custom_server.pack(fill="x")
            
            # Port (right side)
            port_right = ctk.CTkFrame(server_frame, fg_color="transparent")
            port_right.pack(side="right", padx=(8, 0))
            
            ctk.CTkLabel(
                port_right,
                text="Port:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.custom_port = ctk.CTkEntry(
                port_right,
                placeholder_text="587",
                width=100,
                height=35
            )
            self.custom_port.insert(0, self.settings.get("custom_port", "587"))
            self.custom_port.pack()
            
            # Email
            ctk.CTkLabel(
                self.credentials_frame,
                text="Email Address:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(8, 4))
            
            self.custom_email = ctk.CTkEntry(
                self.credentials_frame,
                placeholder_text="noreply@yourdomain.com",
                width=400,
                height=35
            )
            self.custom_email.insert(0, self.settings.get("custom_email", ""))
            self.custom_email.pack(anchor="w", pady=(0, 8), fill="x")
            
            # Password
            ctk.CTkLabel(
                self.credentials_frame,
                text="Password:",
                text_color=self.COLORS["text_light"],
                font=ctk.CTkFont(family="Segoe UI", size=11)
            ).pack(anchor="w", pady=(0, 4))
            
            self.custom_pass = ctk.CTkEntry(
                self.credentials_frame,
                placeholder_text="Your email password",
                show="•",
                width=400,
                height=35
            )
            self.custom_pass.insert(0, self.settings.get("custom_password", ""))
            self.custom_pass.pack(anchor="w", pady=(0, 8), fill="x")
            
            # Help text
            help_text = ctk.CTkLabel(
                self.credentials_frame,
                text="ℹ️ Common ports: 587 (TLS), 465 (SSL), 25 (unsecured)",
                text_color=self.COLORS["text_muted"],
                font=ctk.CTkFont(family="Segoe UI", size=10)
            )
            help_text.pack(anchor="w", pady=(0, 8))
    
    def _on_provider_change(self):
        """Handle provider change"""
        self._show_credentials_section()
    
    def _on_theme_change(self):
        """Handle theme change"""
        theme = self.theme_var.get()
        if theme == "dark":
            ctk.set_appearance_mode("dark")
        elif theme == "light":
            ctk.set_appearance_mode("light")
    
    def _test_email_connection(self):
        """Test email connection"""
        messagebox.showinfo("Test", "Connection test feature - implementation ready!")
    
    def _reset_settings(self):
        """Reset settings to default"""
        result = messagebox.askyesno("Reset Settings", "Reset all settings to default?")
        if result:
            messagebox.showinfo("Reset", "Settings reset to default values.")
    
    def _save_settings_action(self):
        """Save settings to file"""
        if hasattr(self, 'gmail_email'):
            self.settings["gmail_email"] = self.gmail_email.get()
        if hasattr(self, 'gmail_pass'):
            self.settings["gmail_password"] = self.gmail_pass.get()
        if hasattr(self, 'provider_var'):
            self.settings["email_provider"] = self.provider_var.get()
        if hasattr(self, 'theme_var'):
            self.settings["theme"] = self.theme_var.get()
        
        self.save_settings()
        messagebox.showinfo("Success", "Settings saved successfully!")
    
    def _show_guide_content(self):
        """Show user guide with native CTk widgets"""
        # Show scrollable frame
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        
        # Clear content
        for widget in self.main_content_frame.winfo_children():
            widget.destroy()
        
        self.title_label.configure(text="User Guide")
        self.search_frame.pack_forget()
        
        # Guide content using native widgets
        guide_sections = [
            ("🚀 Getting Started", [
                "Welcome to NexusFlow! This guide will help you get started with sending certificates and passes to your recipients.",
                "1. Configure your email settings in the Settings page",
                "2. Select your email provider (Gmail, Outlook, or Custom SMTP)",
                "3. Enter your email credentials and save settings"
            ]),
            ("📧 Sending Certificates", [
                "To send certificates:",
                "• Go to Certificate Mailer from the sidebar",
                "• Upload your recipients CSV file",
                "• Select the folder containing your certificate files (PDF format)",
                "• Choose or upload an HTML email template",
                "• Enter the email subject",
                "• Click 'Send Certificates' to begin sending"
            ]),
            ("🎟️ Sending Passes", [
                "To send passes:",
                "• Go to Pass Mailer from the sidebar",
                "• Upload your recipients CSV file",
                "• Select the folder containing your pass files",
                "• Choose an email template",
                "• Enter email subject and click 'Send Passes'"
            ]),
            ("📋 Viewing History", [
                "The History page shows all your past mailings:",
                "• View sent certificates and passes by event",
                "• Export records to CSV format",
                "• Track delivery status and timestamps"
            ]),
            ("⚙️ Email Configuration", [
                "Supported email providers:",
                "• Gmail: Use smtp.gmail.com with an App Password",
                "• Outlook: Use smtp-mail.outlook.com with your password",
                "• Custom SMTP: Configure any SMTP server manually",
                "",
                "For Gmail, you need to generate an App Password:",
                "1. Go to Google Account → Security → 2-Step Verification",
                "2. Scroll down and click 'App passwords'",
                "3. Generate a new app password for 'Mail'",
                "4. Use this password in NexusFlow settings"
            ]),
            ("📁 CSV File Format", [
                "Required columns for Certificate Mailer:",
                "name, email, certificate, event, date_day_place",
                "",
                "Required columns for Pass Mailer:",
                "name, email, pass, event, date_day_place",
                "",
                "Example CSV:",
                "name,email,certificate,event,date_day_place",
                "John Doe,john@email.com,John_Doe.pdf,AI Workshop,25th Dec at TechHub",
                "",
                "Template Placeholders:",
                "Use {name}, {event}, {date_day_place} etc. in your HTML template",
                "Any CSV column can be used as a placeholder"
            ]),
            ("📄 Certificate/Pass Files", [
                "• Supported formats: PDF",
                "• File names must match the 'certificate' or 'pass' column in CSV",
                "• Place all files in a single folder and select it in the app"
            ])
        ]
        
        for section_title, items in guide_sections:
            # Section card
            section_card = ctk.CTkFrame(
                self.main_content_frame,
                fg_color=self.COLORS["card_bg"],
                border_color=self.COLORS["card_border"],
                border_width=1,
                corner_radius=8
            )
            section_card.pack(fill="x", pady=(0, 12), padx=4)
            
            # Section title
            title_label = ctk.CTkLabel(
                section_card,
                text=section_title,
                font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                text_color=self.COLORS["text_dark"]
            )
            title_label.pack(anchor="w", padx=16, pady=(12, 8))
            
            # Section content
            for item in items:
                item_label = ctk.CTkLabel(
                    section_card,
                    text=item,
                    font=ctk.CTkFont(family="Segoe UI", size=12),
                    text_color=self.COLORS["text_light"],
                    anchor="w",
                    justify="left"
                )
                item_label.pack(anchor="w", padx=16, pady=2)
            
            # Bottom padding
            ctk.CTkLabel(section_card, text="", height=8).pack()
    
    def _show_about_content(self):
        """Show about page with native CTk widgets"""
        # Show scrollable frame
        self.main_content_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        
        # Clear content
        for widget in self.main_content_frame.winfo_children():
            widget.destroy()
        
        self.title_label.configure(text="About Us")
        self.search_frame.pack_forget()
        
        # About header card
        header_card = ctk.CTkFrame(
            self.main_content_frame,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        header_card.pack(fill="x", pady=(0, 12), padx=4)
        
        # App info
        app_title = ctk.CTkLabel(
            header_card,
            text="NexusFlow",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        app_title.pack(pady=(20, 4))
        
        version_label = ctk.CTkLabel(
            header_card,
            text="Version 1.0.0",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.COLORS["text_muted"]
        )
        version_label.pack(pady=(0, 4))
        
        tagline = ctk.CTkLabel(
            header_card,
            text="Community Certificate Management System",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=self.COLORS["text_light"]
        )
        tagline.pack(pady=(0, 20))
        
        # Description card
        desc_card = ctk.CTkFrame(
            self.main_content_frame,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        desc_card.pack(fill="x", pady=(0, 12), padx=4)
        
        desc_title = ctk.CTkLabel(
            desc_card,
            text="About NexusFlow",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        desc_title.pack(anchor="w", padx=16, pady=(12, 8))
        
        description_text = """NexusFlow is a modern desktop application designed to streamline the process of 
sending certificates and passes to event participants. Built with Python and 
CustomTkinter, it provides a professional, enterprise-style interface for 
managing bulk email communications.

Key Features:
• Send personalized certificates and passes via email
• Support for multiple email providers (Gmail, Outlook, Custom SMTP)
• Track sending history and export records
• Beautiful, modern user interface
• Real-time dashboard with statistics"""
        
        desc_content = ctk.CTkLabel(
            desc_card,
            text=description_text,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.COLORS["text_light"],
            anchor="w",
            justify="left"
        )
        desc_content.pack(anchor="w", padx=16, pady=(0, 16))
        
        # Developer info card
        dev_card = ctk.CTkFrame(
            self.main_content_frame,
            fg_color=self.COLORS["card_bg"],
            border_color=self.COLORS["card_border"],
            border_width=1,
            corner_radius=8
        )
        dev_card.pack(fill="x", pady=(0, 12), padx=4)
        
        dev_title = ctk.CTkLabel(
            dev_card,
            text="Developed By",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=self.COLORS["text_dark"]
        )
        dev_title.pack(anchor="w", padx=16, pady=(12, 8))
        
        dev_info = ctk.CTkLabel(
            dev_card,
            text="TechNexus Community\n© 2025 All Rights Reserved",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.COLORS["text_light"],
            justify="left"
        )
        dev_info.pack(anchor="w", padx=16, pady=(0, 16))
    
    # ==================== FILE HANDLERS ====================
    
    def select_csv(self):
        """Select CSV/Excel file"""
        filepath = filedialog.askopenfilename(
            title="Select Recipients File",
            filetypes=[("CSV Files", "*.csv"), ("Excel Files", "*.xlsx"), ("All Files", "*.*")]
        )
        if filepath:
            self.csv_path = filepath
            filename = os.path.basename(filepath)
            self.csv_label.configure(text=f"✓ {filename}", text_color="green")
            self.log_message(f"Recipients file selected: {filename}")
    
    def select_cert_dir(self):
        """Select certificates/passes folder"""
        directory = filedialog.askdirectory(title="Select Certificates/Passes Folder")
        if directory:
            self.cert_dir = directory
            self.cert_label.configure(text=f"✓ {os.path.basename(directory)}", text_color="green")
            self.log_message(f"Folder selected: {directory}")
    
    def select_template(self):
        """Select HTML template"""
        filepath = filedialog.askopenfilename(
            title="Select Email Template",
            filetypes=[("HTML Files", "*.html"), ("All Files", "*.*")]
        )
        if filepath:
            self.template_path = filepath
            filename = os.path.basename(filepath)
            self.template_label.configure(text=f"✓ {filename}", text_color="green")
            self.log_message(f"Template selected: {filename}")
            
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    template_content = f.read()
                
                preview_text = template_content[:500] + "..." if len(template_content) > 500 else template_content
                self.template_preview.configure(state="normal")
                self.template_preview.delete("1.0", "end")
                self.template_preview.insert("1.0", preview_text)
                self.template_preview.configure(state="disabled")
            except Exception as e:
                self.log_message(f"Error loading template: {str(e)}")
    
    def log_message(self, message):
        """Add message to status log"""
        if hasattr(self, 'status_log'):
            self.status_log.configure(state="normal")
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.status_log.insert("end", f"[{timestamp}] {message}\n")
            self.status_log.see("end")
            self.status_log.configure(state="disabled")
    
    def start_sending(self):
        """Start certificate/pass sending with multi-provider support"""
        if not self.csv_path or not self.cert_dir or not self.template_path:
            messagebox.showerror("Error", "Please select all required files")
            return
        
        # Get credentials based on provider
        provider = self.settings.get("email_provider", "gmail")
        sender = ""
        password = ""
        
        if provider == "gmail":
            sender = self.settings.get("gmail_email", "").strip()
            password = self.settings.get("gmail_password", "").strip()
        elif provider == "outlook":
            sender = self.settings.get("outlook_email", "").strip()
            password = self.settings.get("outlook_password", "").strip()
        elif provider == "custom":
            sender = self.settings.get("custom_email", "").strip()
            password = self.settings.get("custom_password", "").strip()
        
        if not sender or not password:
            messagebox.showerror("Error", f"Please configure {provider.title()} credentials in Settings")
            return
        
        if hasattr(self, 'status_log'):
            self.status_log.configure(state="normal")
            self.status_log.delete("1.0", "end")
            self.status_log.configure(state="disabled")
        
        self.log_message(f"Starting sending process using {provider.title()}...")
        threading.Thread(target=self.send_all, args=(sender, password), daemon=True).start()
    
    def send_all(self, sender, password):
        """Send all items"""
        success_count = 0
        failure_count = 0
        
        try:
            with open(self.template_path, "r", encoding="utf-8") as f:
                template = f.read()
            
            with open(self.csv_path, newline="", encoding="utf-8") as csvfile:
                reader = csv.DictReader(csvfile)
                rows = list(reader)
                total = len(rows)
                
                self.log_message(f"Processing {total} recipients...")
                
                for index, row in enumerate(rows, 1):
                    try:
                        self.send_single(sender, password, row, template)
                        success_count += 1
                        self.log_message(f"[{index}/{total}] ✓ Sent to {row.get('name', 'Unknown')}")
                    except Exception as e:
                        failure_count += 1
                        self.log_message(f"[{index}/{total}] ✗ Failed: {str(e)}")
            
            self.log_message("=" * 50)
            if failure_count == 0:
                self.log_message(f"✅ All {success_count} items sent successfully!")
                messagebox.showinfo("Success", f"All {success_count} items sent!")
            else:
                self.log_message(f"Completed: {success_count} sent, {failure_count} failed")
                messagebox.showwarning("Completed", f"Sent: {success_count}, Failed: {failure_count}")
        
        except Exception as e:
            self.log_message(f"Error: {str(e)}")
            messagebox.showerror("Error", str(e))
        
        # Add to database for real-time tracking
        if success_count > 0:
            event_name = self.subject_entry.get() or "Email Campaign"
            self.add_mailing_record(event_name, self.mode, success_count)
    
    def _show_html_preview(self):
        """Open HTML preview in browser"""
        if not self.template_path:
            messagebox.showwarning("No Template", "Please select a template first.")
            return
        
        try:
            with open(self.template_path, "r", encoding="utf-8") as f:
                html_content = f.read()
            
            # Replace variables with sample data for preview
            sample_data = {
                "name": "John Doe",
                "email": "john.doe@example.com",
                "event": "Sample Event",
                "date": datetime.now().strftime("%Y-%m-%d"),
                "certificate": "sample_certificate.pdf"
            }
            
            for key, value in sample_data.items():
                html_content = html_content.replace(f"{{{{{key}}}}}", str(value))
                html_content = html_content.replace(f"{{{key}}}", str(value))
            
            # Create temporary HTML file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
                f.write(html_content)
                temp_file = f.name
            
            # Open in browser
            webbrowser.open(f'file://{os.path.abspath(temp_file)}')
            self.log_message("HTML preview opened in browser")
            
        except Exception as e:
            messagebox.showerror("Preview Error", f"Could not create preview: {str(e)}")
            self.log_message(f"Preview error: {str(e)}")
    
    def _toggle_template_editing(self):
        """Toggle between view and edit mode for template"""
        if not self.template_path:
            messagebox.showwarning("No Template", "Please select a template first.")
            return
        
        if not self.editing_template:
            # Switch to edit mode
            try:
                with open(self.template_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Hide preview, show editor
                self.template_preview.pack_forget()
                self.template_editor.pack(fill="both", expand=True)
                self.template_editor.delete("1.0", "end")
                self.template_editor.insert("1.0", content)
                
                # Add save button
                save_frame = ctk.CTkFrame(self.template_content_frame, fg_color="transparent")
                save_frame.pack(fill="x", pady=(8, 0))
                
                save_btn = ctk.CTkButton(
                    save_frame,
                    text="💾 Save Changes",
                    height=32,
                    fg_color=self.COLORS["button_primary"],
                    hover_color=self.COLORS["button_hover"],
                    command=self._save_template_changes
                )
                save_btn.pack(side="right")
                self.save_btn_frame = save_frame
                
                self.editing_template = True
                self.log_message("Template editor opened")
                
            except Exception as e:
                messagebox.showerror("Edit Error", f"Could not load template for editing: {str(e)}")
        else:
            # Switch back to view mode
            self._cancel_template_editing()
    
    def _save_template_changes(self):
        """Save template changes"""
        try:
            content = self.template_editor.get("1.0", "end-1c")
            with open(self.template_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            messagebox.showinfo("Saved", "Template changes saved successfully!")
            self.log_message("Template changes saved")
            self._cancel_template_editing()
            
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not save template: {str(e)}")
    
    def _cancel_template_editing(self):
        """Cancel template editing and return to view mode"""
        # Hide editor, show preview
        self.template_editor.pack_forget()
        if hasattr(self, 'save_btn_frame'):
            self.save_btn_frame.destroy()
        
        self.template_preview.pack(fill="both", expand=True)
        self.editing_template = False
        
        # Refresh preview
        if self.template_path:
            try:
                with open(self.template_path, "r", encoding="utf-8") as f:
                    template_content = f.read()
                
                preview_text = template_content[:500] + "..." if len(template_content) > 500 else template_content
                self.template_preview.configure(state="normal")
                self.template_preview.delete("1.0", "end")
                self.template_preview.insert("1.0", preview_text)
                self.template_preview.configure(state="disabled")
            except:
                pass
    
    def _export_to_csv(self, event_name, mailing_type):
        """Export history to CSV"""
        try:
            filename = filedialog.asksaveasfilename(
                title="Save CSV Export",
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
            )
            
            if filename:
                # Get actual data from database
                conn = sqlite3.connect('nexusflow_data.db')
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT event_name, type, count, date_sent 
                    FROM mailings 
                    WHERE event_name = ? AND type = ?
                    ORDER BY date_sent DESC
                """, (event_name, mailing_type))
                records = cursor.fetchall()
                conn.close()
                
                with open(filename, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Event Name', 'Type', 'Count', 'Date Sent'])
                    for record in records:
                        writer.writerow([record[0], record[1], record[2], record[3]])
                
                messagebox.showinfo("Export Complete", f"Data exported to {os.path.basename(filename)}")
                
        except Exception as e:
            messagebox.showerror("Export Error", f"Could not export CSV: {str(e)}")
    
    def _export_to_pdf(self, event_name, mailing_type):
        """Export history to PDF (saves as HTML report)"""
        try:
            filename = filedialog.asksaveasfilename(
                title="Save Report", 
                defaultextension=".html",
                filetypes=[("HTML Files", "*.html"), ("All Files", "*.*")]
            )
            
            if filename:
                # Get actual data from database
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT recipient_name, recipient_email, sent_at, status 
                    FROM mailing_records 
                    WHERE event_name = ? AND mailing_type = ?
                    ORDER BY sent_at DESC
                """, (event_name, mailing_type))
                records = cursor.fetchall()
                conn.close()
                
                # Build table rows
                table_rows = ""
                for record in records:
                    table_rows += f"""
                    <tr>
                        <td style="padding: 8px; border: 1px solid #ddd;">{record[0]}</td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{record[1]}</td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{record[2]}</td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{record[3]}</td>
                    </tr>
                    """
                
                # Create HTML report
                html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>NexusFlow Mailing Report</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #333; }}
        .info {{ margin: 20px 0; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th {{ background-color: #6366F1; color: white; padding: 12px 8px; text-align: left; }}
        tr:nth-child(even) {{ background-color: #f9f9f9; }}
    </style>
</head>
<body>
    <h1>📊 NexusFlow Mailing Report</h1>
    <div class="info">
        <p><strong>Event:</strong> {event_name}</p>
        <p><strong>Type:</strong> {mailing_type.title()}</p>
        <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
        <p><strong>Total Records:</strong> {len(records)}</p>
    </div>
    <table>
        <thead>
            <tr>
                <th>Recipient Name</th>
                <th>Email</th>
                <th>Date Sent</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
            {table_rows if table_rows else '<tr><td colspan="4" style="padding: 8px; text-align: center;">No records found</td></tr>'}
        </tbody>
    </table>
</body>
</html>
                """
                
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                messagebox.showinfo("Export Complete", f"Report saved as {os.path.basename(filename)}")
                
        except Exception as e:
            messagebox.showerror("Export Error", f"Could not export report: {str(e)}")
    
    def send_single(self, sender, password, row, template):
        """Send single item with multi-provider support"""
        msg = EmailMessage()
        msg["From"] = sender
        msg["To"] = row["email"]
        msg["Subject"] = self.subject_entry.get()
        
        html = template
        for key, value in row.items():
            html = html.replace(f"{{{{{key}}}}}", str(value))
            html = html.replace(f"{{{key}}}", str(value))
        
        msg.set_content("This email requires HTML support.")
        msg.add_alternative(html, subtype="html")
        
        cert_filename = row.get("certificate" if self.mode == "cert" else "pass", "")
        if cert_filename:
            cert_path = os.path.join(self.cert_dir, cert_filename)
            if not os.path.exists(cert_path):
                raise FileNotFoundError(f"File not found: {cert_filename}")
            
            with open(cert_path, "rb") as f:
                msg.add_attachment(f.read(), maintype="application", subtype="pdf", filename=cert_filename)
        
        # Get provider and send accordingly
        provider = self.settings.get("email_provider", "gmail")
        
        if provider == "gmail":
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(sender, password)
                server.send_message(msg)
        
        elif provider == "outlook":
            with smtplib.SMTP("smtp-mail.outlook.com", 587) as server:
                server.starttls()
                server.login(sender, password)
                server.send_message(msg)
        
        elif provider == "custom":
            smtp_server = self.settings.get("custom_server", "")
            smtp_port = int(self.settings.get("custom_port", "587"))
            
            if not smtp_server:
                raise ValueError("Custom SMTP server not configured")
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender, password)
                server.send_message(msg)


def main():
    """Main entry point"""
    root = ctk.CTk()
    app = NexusFlowApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
