"""
EVE Online Market Analyzer - Graphical User Interface

A simple, easy-to-use GUI for analyzing F7C-H0 - BEANBAG market prices
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import asyncio
import httpx
import threading
import webbrowser
from pathlib import Path
import time
import pyperclip
import json
from datetime import datetime


class EVEMarketGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("EVE Online Market Analyzer - F7C-H0 BEANBAG")
        self.root.geometry("1000x700")

        self.api_url = "http://localhost:8000"
        self.character_id = None
        self.is_analyzing = False
        self.last_results = None  # Store last analysis results for re-sorting

        # Trade hub station IDs
        self.trade_hubs = {
            'Jita': 60003760,      # Jita 4-4 CNAP (The Forge)
            'Amarr': 60008494,     # Amarr VIII (Emperor Family Academy)
            'Dodixie': 60011866,   # Dodixie IX - Moon 20 (Federation Navy Assembly Plant)
            'Rens': 60004588,      # Rens VI - Moon 8 (Brutor Tribe Treasury)
            'Hek': 60005686        # Hek VIII - Moon 12 (Boundless Creation Factory)
        }

        self.setup_ui()
        self.load_character_id()
        self.check_auth_status()

    def setup_ui(self):
        """Create the GUI layout"""
        # Title
        title_frame = tk.Frame(self.root, bg="#1e3a5f", height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)

        title_label = tk.Label(
            title_frame,
            text="EVE Online Market Analyzer",
            font=("Arial", 18, "bold"),
            bg="#1e3a5f",
            fg="white"
        )
        title_label.pack(side=tk.LEFT, padx=20, pady=10)

        self.subtitle_label = tk.Label(
            title_frame,
            text="F7C-H0 - BEANBAG vs Jita",
            font=("Arial", 12),
            bg="#1e3a5f",
            fg="#cccccc"
        )
        self.subtitle_label.pack(side=tk.LEFT, padx=5, pady=10)

        # Status bar at top
        status_frame = tk.Frame(self.root, bg="#f0f0f0", height=40)
        status_frame.pack(fill=tk.X)
        status_frame.pack_propagate(False)

        self.status_label = tk.Label(
            status_frame,
            text="Status: Not Authenticated",
            font=("Arial", 10),
            bg="#f0f0f0",
            fg="#cc0000",
            anchor=tk.W
        )
        self.status_label.pack(side=tk.LEFT, padx=20, pady=5)

        self.char_label = tk.Label(
            status_frame,
            text="Character: None",
            font=("Arial", 10),
            bg="#f0f0f0",
            fg="#666666",
            anchor=tk.W
        )
        self.char_label.pack(side=tk.LEFT, padx=20, pady=5)

        # Control Panel
        control_frame = tk.Frame(self.root, bg="white", height=150)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        control_frame.pack_propagate(False)

        # Login Button
        self.login_btn = tk.Button(
            control_frame,
            text="Login with EVE Online",
            command=self.start_login,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            cursor="hand2"
        )
        self.login_btn.pack(side=tk.LEFT, padx=10, pady=20)

        # Settings
        settings_frame = tk.Frame(control_frame, bg="white")
        settings_frame.pack(side=tk.LEFT, padx=20, pady=10)

        tk.Label(settings_frame, text="Min Profit Margin %:", bg="white", font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.margin_var = tk.StringVar(value="10")
        margin_entry = tk.Entry(settings_frame, textvariable=self.margin_var, width=10, font=("Arial", 10))
        margin_entry.grid(row=0, column=1, padx=10, pady=5)

        tk.Label(settings_frame, text="Top Results:", bg="white", font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.top_var = tk.StringVar(value="20")
        top_entry = tk.Entry(settings_frame, textvariable=self.top_var, width=10, font=("Arial", 10))
        top_entry.grid(row=1, column=1, padx=10, pady=5)

        tk.Label(settings_frame, text="Min Daily Volume:", bg="white", font=("Arial", 10)).grid(row=0, column=2, sticky=tk.W, padx=(20, 0), pady=5)
        self.volume_var = tk.StringVar(value="1000")
        volume_entry = tk.Entry(settings_frame, textvariable=self.volume_var, width=10, font=("Arial", 10))
        volume_entry.grid(row=0, column=3, padx=10, pady=5)

        # Trade Direction Toggle
        tk.Label(settings_frame, text="Trade Direction:", bg="white", font=("Arial", 10)).grid(row=1, column=2, sticky=tk.W, padx=(20, 0), pady=5)
        self.direction_var = tk.StringVar(value="both")
        direction_frame = tk.Frame(settings_frame, bg="white")
        direction_frame.grid(row=1, column=3, padx=10, pady=5, sticky=tk.W)

        tk.Radiobutton(direction_frame, text="Both", variable=self.direction_var, value="both", bg="white", font=("Arial", 9)).pack(side=tk.LEFT)
        self.buy_hub_radio = tk.Radiobutton(direction_frame, text="Buy Hub", variable=self.direction_var, value="buy_jita", bg="white", font=("Arial", 9))
        self.buy_hub_radio.pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(direction_frame, text="Buy Home", variable=self.direction_var, value="buy_home", bg="white", font=("Arial", 9)).pack(side=tk.LEFT)

        # Sort By Option
        tk.Label(settings_frame, text="Sort By:", bg="white", font=("Arial", 10)).grid(row=2, column=0, sticky=tk.W, pady=5)
        self.sort_var = tk.StringVar(value="margin")
        sort_frame = tk.Frame(settings_frame, bg="white")
        sort_frame.grid(row=2, column=1, columnspan=3, padx=10, pady=5, sticky=tk.W)

        tk.Radiobutton(sort_frame, text="Margin %", variable=self.sort_var, value="margin", bg="white", font=("Arial", 9), command=self.resort_results).pack(side=tk.LEFT)
        tk.Radiobutton(sort_frame, text="Total Profit", variable=self.sort_var, value="total_profit", bg="white", font=("Arial", 9), command=self.resort_results).pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(sort_frame, text="ISK/m³", variable=self.sort_var, value="isk_per_m3", bg="white", font=("Arial", 9), command=self.resort_results).pack(side=tk.LEFT)

        # Cargo Capacity
        tk.Label(settings_frame, text="Cargo Bay (m³):", bg="white", font=("Arial", 10)).grid(row=3, column=0, sticky=tk.W, pady=5)
        self.cargo_var = tk.StringVar(value="8800")
        cargo_entry = tk.Entry(settings_frame, textvariable=self.cargo_var, width=10, font=("Arial", 10))
        cargo_entry.grid(row=3, column=1, padx=10, pady=5)

        # Trade Hub Selection
        tk.Label(settings_frame, text="Compare vs:", bg="white", font=("Arial", 10)).grid(row=3, column=2, sticky=tk.W, padx=(20, 0), pady=5)
        self.hub_var = tk.StringVar(value="All Hubs")
        hub_dropdown = ttk.Combobox(settings_frame, textvariable=self.hub_var, width=12, font=("Arial", 9), state="readonly")
        hub_dropdown['values'] = ('All Hubs', 'Jita', 'Amarr', 'Dodixie', 'Rens', 'Hek')
        hub_dropdown.grid(row=3, column=3, padx=10, pady=5)
        hub_dropdown.bind('<<ComboboxSelected>>', self.on_hub_changed)

        # Analyze Button
        self.analyze_btn = tk.Button(
            control_frame,
            text="Analyze Market",
            command=self.start_analysis,
            bg="#2196F3",
            fg="white",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.analyze_btn.pack(side=tk.LEFT, padx=10, pady=20)

        # Save Results Button
        self.save_btn = tk.Button(
            control_frame,
            text="Save Results",
            command=self.save_results,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 11, "bold"),
            width=15,
            height=2,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.save_btn.pack(side=tk.LEFT, padx=10, pady=20)

        # Progress
        self.progress_label = tk.Label(
            control_frame,
            text="",
            font=("Arial", 9),
            bg="white",
            fg="#666666"
        )
        self.progress_label.pack(side=tk.LEFT, padx=10)

        # Results Area
        results_frame = tk.Frame(self.root)
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Create Treeview for results
        columns = ("Item", "Strategy", "Buy Price", "Buy Qty", "Sell Price", "Sell Qty", "Profit/Unit", "Total Profit", "Margin %")
        self.tree = ttk.Treeview(results_frame, columns=columns, show="tree headings", height=20)

        self.tree.heading("#0", text="#")
        self.tree.column("#0", width=40, anchor=tk.CENTER)

        self.tree.heading("Item", text="Item Name")
        self.tree.column("Item", width=180, anchor=tk.W)

        self.tree.heading("Strategy", text="Strategy")
        self.tree.column("Strategy", width=110, anchor=tk.CENTER)

        self.tree.heading("Buy Price", text="Buy Price")
        self.tree.column("Buy Price", width=95, anchor=tk.E)

        self.tree.heading("Buy Qty", text="Buy Qty")
        self.tree.column("Buy Qty", width=70, anchor=tk.E)

        self.tree.heading("Sell Price", text="Sell Price")
        self.tree.column("Sell Price", width=95, anchor=tk.E)

        self.tree.heading("Sell Qty", text="Sell Qty")
        self.tree.column("Sell Qty", width=70, anchor=tk.E)

        self.tree.heading("Profit/Unit", text="Profit/Unit")
        self.tree.column("Profit/Unit", width=90, anchor=tk.E)

        self.tree.heading("Total Profit", text="Total Profit")
        self.tree.column("Total Profit", width=100, anchor=tk.E)

        self.tree.heading("Margin %", text="Margin %")
        self.tree.column("Margin %", width=80, anchor=tk.E)

        # Scrollbar
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Right-click context menu for copying item names
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Copy Item Name", command=self.copy_item_name)

        # Bind right-click to show context menu
        self.tree.bind("<Button-3>", self.show_context_menu)

        # Bind Ctrl+C to copy item name
        self.root.bind("<Control-c>", lambda e: self.copy_item_name())

        # Summary at bottom
        summary_frame = tk.Frame(self.root, bg="#f5f5f5", height=60)
        summary_frame.pack(fill=tk.X, padx=10, pady=5)
        summary_frame.pack_propagate(False)

        self.summary_label = tk.Label(
            summary_frame,
            text="No analysis performed yet. Click 'Analyze Market' to begin.",
            font=("Arial", 10),
            bg="#f5f5f5",
            fg="#333333",
            anchor=tk.W
        )
        self.summary_label.pack(padx=20, pady=10)

        # Tag colors for alternating rows
        self.tree.tag_configure('oddrow', background='#f9f9f9')
        self.tree.tag_configure('evenrow', background='white')

    def load_character_id(self):
        """Load saved character ID if it exists"""
        char_file = Path("character_id.txt")
        if char_file.exists():
            self.character_id = char_file.read_text().strip()
            self.char_label.config(text=f"Character ID: {self.character_id}")

    def check_auth_status(self):
        """Check if user is authenticated"""
        def check():
            try:
                response = httpx.get(f"{self.api_url}/auth/status", timeout=5.0)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("authenticated"):
                        self.root.after(0, self.update_auth_status, True, data.get("character_ids", []))
                    else:
                        self.root.after(0, self.update_auth_status, False, [])
                else:
                    self.root.after(0, self.update_auth_status, False, [])
            except:
                self.root.after(0, self.update_server_offline)

        threading.Thread(target=check, daemon=True).start()

    def update_auth_status(self, authenticated, char_ids):
        """Update UI based on auth status"""
        if authenticated and char_ids:
            self.character_id = char_ids[0]
            self.status_label.config(text="Status: Authenticated", fg="#00aa00")
            self.char_label.config(text=f"Character ID: {self.character_id}")
            self.analyze_btn.config(state=tk.NORMAL)
            self.login_btn.config(text="Re-authenticate", bg="#FFA500")
        else:
            self.status_label.config(text="Status: Not Authenticated", fg="#cc0000")
            self.char_label.config(text="Character: None")
            self.analyze_btn.config(state=tk.DISABLED)
            self.login_btn.config(text="Login with EVE Online", bg="#4CAF50")

    def update_server_offline(self):
        """Update UI when server is offline"""
        self.status_label.config(text="Status: Server Offline", fg="#cc0000")
        self.login_btn.config(state=tk.DISABLED)
        self.analyze_btn.config(state=tk.DISABLED)
        messagebox.showerror(
            "Server Offline",
            "Cannot connect to API server at http://localhost:8000\n\nPlease start the server:\npython main.py"
        )

    def start_login(self):
        """Start the login process"""
        def login_thread():
            try:
                # Get auth URL
                response = httpx.get(f"{self.api_url}/auth/login", timeout=10.0)
                if response.status_code == 200:
                    data = response.json()
                    auth_url = data.get("authorization_url")

                    if "your_client_id_here" in auth_url:
                        self.root.after(0, lambda: messagebox.showerror(
                            "Configuration Error",
                            "EVE SSO not configured!\n\nPlease add your EVE_CLIENT_ID and EVE_CLIENT_SECRET to .env file.\n\nSee SETUP_AUTH.md for instructions."
                        ))
                        return

                    # Open browser
                    webbrowser.open(auth_url)

                    self.root.after(0, lambda: messagebox.showinfo(
                        "Login Started",
                        "Browser opened for authentication.\n\n1. Login with your EVE character\n2. Click 'Authorize'\n3. Wait for redirect\n\nThe app will detect when you're authenticated."
                    ))

                    # Poll for auth completion
                    for _ in range(60):  # Check for 2 minutes
                        time.sleep(2)
                        try:
                            status_resp = httpx.get(f"{self.api_url}/auth/status", timeout=5.0)
                            if status_resp.status_code == 200:
                                status_data = status_resp.json()
                                if status_data.get("authenticated"):
                                    char_ids = status_data.get("character_ids", [])
                                    if char_ids:
                                        # Save character ID
                                        with open("character_id.txt", "w") as f:
                                            f.write(char_ids[0])

                                        self.root.after(0, lambda: self.update_auth_status(True, char_ids))
                                        self.root.after(0, lambda: messagebox.showinfo(
                                            "Success!",
                                            f"Authentication successful!\n\nCharacter ID: {char_ids[0]}\n\nYou can now analyze the market."
                                        ))
                                        return
                        except:
                            pass

                    self.root.after(0, lambda: messagebox.showwarning(
                        "Timeout",
                        "Authentication not completed.\n\nCheck auth status manually or try again."
                    ))

            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Login failed: {e}"))

        threading.Thread(target=login_thread, daemon=True).start()

    def start_analysis(self):
        """Start market analysis"""
        if self.is_analyzing:
            return

        if not self.character_id:
            messagebox.showerror("Error", "Please login first!")
            return

        try:
            margin = float(self.margin_var.get())
            top_n = int(self.top_var.get())
            min_volume = int(self.volume_var.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid margin, top, or volume value!")
            return

        self.is_analyzing = True
        self.analyze_btn.config(state=tk.DISABLED, text="Analyzing...")
        self.progress_label.config(text="Fetching market data and volume history... (30-60s)")

        # Clear previous results
        for item in self.tree.get_children():
            self.tree.delete(item)

        def analysis_thread():
            try:
                # Get selected trade hub
                selected_hub = self.hub_var.get()

                # Determine which endpoint to use
                if selected_hub == "All Hubs":
                    # Use all-hubs endpoint
                    endpoint = f"{self.api_url}/analyze/all_hubs"
                    params = {
                        "character_id": self.character_id,
                        "min_profit_margin": margin,
                        "top_n": top_n,
                        "min_daily_volume": min_volume
                    }
                else:
                    # Use single-hub endpoint
                    trade_hub_id = self.trade_hubs.get(selected_hub, 60003760)  # Default to Jita
                    endpoint = f"{self.api_url}/analyze/structure"
                    params = {
                        "character_id": self.character_id,
                        "jita_station_id": trade_hub_id,
                        "min_profit_margin": margin,
                        "top_n": top_n,
                        "min_daily_volume": min_volume
                    }

                response = httpx.get(
                    endpoint,
                    params=params,
                    timeout=300.0  # 5 minutes for volume analysis
                )

                if response.status_code == 200:
                    data = response.json()
                    self.root.after(0, lambda: self.display_results(data))
                elif response.status_code == 401:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Authentication Expired",
                        "Your session has expired (tokens last 20 min).\n\nPlease login again."
                    ))
                    self.root.after(0, lambda: self.update_auth_status(False, []))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error",
                        f"Analysis failed: {response.status_code}\n{response.text}"
                    ))
            except httpx.TimeoutException:
                self.root.after(0, lambda: messagebox.showerror(
                    "Timeout",
                    "Request timed out. The EVE API may be slow.\n\nTry again in a moment."
                ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Analysis failed: {e}"))
            finally:
                self.root.after(0, self.analysis_complete)

        threading.Thread(target=analysis_thread, daemon=True).start()

    def display_results(self, data):
        """Display analysis results in the treeview"""
        # Store results for re-sorting
        self.last_results = data

        # Enable save button now that we have results
        self.save_btn.config(state=tk.NORMAL)

        recommendations = data.get("recommendations", [])
        total_analyzed = data.get("total_items_analyzed", 0)

        # Filter based on selected direction
        direction = self.direction_var.get()
        hub_names = ['Jita', 'Amarr', 'Dodixie', 'Rens', 'Hek']
        if direction == "buy_jita":
            # Only show opportunities where you buy from the trade hub
            recommendations = [r for r in recommendations if r['buy_location'] in hub_names]
        elif direction == "buy_home":
            # Only show opportunities where you buy from home/structure
            recommendations = [r for r in recommendations if r['buy_location'] in ['Home', 'Structure']]
        # If "both", show all recommendations (no filtering)

        # Add total profit calculation to each recommendation
        for rec in recommendations:
            buy_qty = rec.get('buy_quantity', 0)
            sell_qty = rec.get('sell_quantity', 0)
            # Use the minimum of buy and sell quantities (can't trade more than available on either side)
            tradeable_qty = min(buy_qty, sell_qty) if buy_qty > 0 and sell_qty > 0 else 0
            rec['total_profit'] = tradeable_qty * rec['profit_per_unit']

        # Sort based on selected option
        sort_by = self.sort_var.get()
        if sort_by == "total_profit":
            recommendations.sort(key=lambda x: x.get('total_profit', 0), reverse=True)
        elif sort_by == "profit_unit":
            recommendations.sort(key=lambda x: x['profit_per_unit'], reverse=True)
        elif sort_by == "isk_per_m3":
            recommendations.sort(key=lambda x: x.get('profit_per_m3', 0), reverse=True)
        else:  # margin (default)
            recommendations.sort(key=lambda x: x['profit_margin_percent'], reverse=True)

        if not recommendations:
            messagebox.showinfo(
                "No Results",
                f"No profitable opportunities found for '{direction}' direction.\n\nItems analyzed: {total_analyzed}\n\nTry:\n- Changing the trade direction\n- Lowering the minimum profit margin"
            )
            return

        # Populate treeview
        for idx, rec in enumerate(recommendations, 1):
            tag = 'evenrow' if idx % 2 == 0 else 'oddrow'

            strategy = f"{rec['buy_location']} -> {rec['sell_location']}"

            # Calculate total profit potential (limited by the smaller quantity available)
            buy_qty = rec.get('buy_quantity', 0)
            sell_qty = rec.get('sell_quantity', 0)
            # Use minimum of buy and sell quantities (can't trade more than available on either side)
            tradeable_qty = min(buy_qty, sell_qty) if buy_qty > 0 and sell_qty > 0 else 0
            total_profit = tradeable_qty * rec['profit_per_unit']

            self.tree.insert(
                "",
                tk.END,
                text=str(idx),
                values=(
                    rec['type_name'],
                    strategy,
                    f"{rec['buy_price']:,.2f}",
                    f"{buy_qty:,}",
                    f"{rec['sell_price']:,.2f}",
                    f"{sell_qty:,}",
                    f"{rec['profit_per_unit']:,.2f}",
                    f"{total_profit:,.0f}",
                    f"{rec['profit_margin_percent']:.2f}%"
                ),
                tags=(tag,)
            )

        # Update summary with cargo optimization
        avg_margin = sum(r['profit_margin_percent'] for r in recommendations) / len(recommendations)
        best_margin = recommendations[0]['profit_margin_percent']

        # Calculate cargo bay optimization
        try:
            cargo_capacity = float(self.cargo_var.get())
            cargo_info = self._optimize_cargo(recommendations, cargo_capacity)

            summary_text = (
                f"Analysis Complete! | "
                f"Items: {total_analyzed:,} | "
                f"Opportunities: {len(recommendations)} | "
                f"Best Margin: {best_margin:,.2f}% | "
                f"Cargo ({cargo_capacity:,.0f}m³): {cargo_info}"
            )
        except:
            summary_text = (
                f"Analysis Complete! | "
                f"Items Analyzed: {total_analyzed:,} | "
                f"Opportunities Found: {len(recommendations)} | "
                f"Best Margin: {best_margin:,.2f}% | "
                f"Avg Margin: {avg_margin:,.2f}%"
            )

        self.summary_label.config(text=summary_text)

        self.progress_label.config(text="Analysis complete!")

    def analysis_complete(self):
        """Reset UI after analysis"""
        self.is_analyzing = False
        self.analyze_btn.config(state=tk.NORMAL, text="Analyze Market")
        self.progress_label.config(text="")

    def show_context_menu(self, event):
        """Show context menu on right-click"""
        # Select the row under the cursor
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def copy_item_name(self):
        """Copy selected item name to clipboard"""
        selection = self.tree.selection()
        if selection:
            item = selection[0]
            values = self.tree.item(item, 'values')
            if values:
                item_name = values[0]  # First column is the item name
                pyperclip.copy(item_name)
                # Show brief feedback
                self.progress_label.config(text=f"Copied: {item_name}")
                # Clear message after 2 seconds
                self.root.after(2000, lambda: self.progress_label.config(text=""))

    def resort_results(self):
        """Re-sort and re-display the last results"""
        if self.last_results:
            self.display_results(self.last_results)

    def save_results(self):
        """Save analysis results to JSON file"""
        if not self.last_results:
            messagebox.showwarning("No Results", "No analysis results to save. Please run an analysis first.")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        selected_hub = self.hub_var.get().replace(" ", "_")
        filename = f"market_analysis_{selected_hub}_{timestamp}.json"

        try:
            with open(filename, 'w') as f:
                json.dump(self.last_results, f, indent=2)
            messagebox.showinfo("Success", f"Results saved to:\n{filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save results:\n{str(e)}")

    def on_hub_changed(self, event=None):
        """Update UI when trade hub selection changes"""
        selected_hub = self.hub_var.get()
        # Update subtitle
        self.subtitle_label.config(text=f"F7C-H0 - BEANBAG vs {selected_hub}")
        # Update radio button label
        self.buy_hub_radio.config(text=f"Buy {selected_hub}")

    def _optimize_cargo(self, recommendations, cargo_capacity):
        """Calculate best items to fill cargo bay with"""
        # Sort by ISK/m³ for best efficiency
        sorted_recs = sorted(recommendations, key=lambda x: x.get('profit_per_m3', 0), reverse=True)

        total_profit = 0
        total_volume = 0

        for rec in sorted_recs:
            item_vol = rec.get('item_volume', 0)
            if item_vol <= 0:
                continue

            # How many can we fit?
            buy_qty = rec.get('buy_quantity', 0)
            sell_qty = rec.get('sell_quantity', 0)
            available_qty = min(buy_qty, sell_qty)

            remaining_space = cargo_capacity - total_volume
            max_fit = int(remaining_space / item_vol)
            qty_to_load = min(available_qty, max_fit)

            if qty_to_load > 0:
                total_volume += qty_to_load * item_vol
                total_profit += qty_to_load * rec['profit_per_unit']

        return f"{total_profit:,.0f} ISK profit"


def main():
    """Main entry point"""
    root = tk.Tk()
    app = EVEMarketGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
