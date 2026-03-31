# dashboard_fullscreen_basemap.py
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

# Try to import basemap
try:
    from mpl_toolkits.basemap import Basemap
    BASEMAP_AVAILABLE = True
except Exception:
    Basemap = None
    BASEMAP_AVAILABLE = False

plt.style.use('ggplot')
sns.set_palette("husl")

class MasterDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Food Safety Analysis Dashboard")
        # Make full screen as requested
        self.root.state('zoomed')  # Works on Windows; on other OSes user can resize
        # fallback geometry if needed: self.root.geometry("1400x900")

        # --- Colors ---
        self.col_bg = "#2c3e50"
        self.col_content = "#ecf0f1"
        self.col_accent = "#e67e22"
        self.col_btn = "#34495e"

        # --- Data State ---
        self.df = None
        self.original_df = None
        self.selected_y_columns = []

        # --- Layout ---
        # Left sidebar with scroll; right main area for top controls + one big plot
        self.container = tk.Frame(self.root, bg=self.col_bg)
        self.container.pack(fill=tk.BOTH, expand=True)

        # Sidebar frame with scrollbar
        self.sidebar_outer = tk.Frame(self.container, bg=self.col_bg, width=350)
        self.sidebar_outer.pack(side=tk.LEFT, fill=tk.Y)

        self.sidebar_canvas = tk.Canvas(self.sidebar_outer, bg=self.col_bg, highlightthickness=0)
        self.sidebar_scroll = ttk.Scrollbar(self.sidebar_outer, orient=tk.VERTICAL, command=self.sidebar_canvas.yview)
        self.sidebar_inner = tk.Frame(self.sidebar_canvas, bg=self.col_bg)

        self.sidebar_inner_id = self.sidebar_canvas.create_window((0,0), window=self.sidebar_inner, anchor='nw')
        self.sidebar_canvas.configure(yscrollcommand=self.sidebar_scroll.set)

        self.sidebar_canvas.pack(side=tk.LEFT, fill=tk.Y, expand=True)
        self.sidebar_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # update scrollregion on resize
        self.sidebar_inner.bind("<Configure>", lambda e: self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox("all")))
        self.sidebar_canvas.bind("<Configure>", self._on_sidebar_canvas_configure)

        # Main area
        self.main_area = tk.Frame(self.container, bg="white")
        self.main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Build UI pieces
        self._build_sidebar_contents()
        self._build_top_controls()
        self._build_plot_area()

    def _on_sidebar_canvas_configure(self, event):
        # Make inner window width match canvas (so widgets stretch)
        canvas_w = event.width
        self.sidebar_canvas.itemconfig(self.sidebar_inner_id, width=canvas_w)

    def _build_sidebar_contents(self):
        s = self.sidebar_inner
        tk.Label(s, text="DATA CONTROLS", bg=self.col_bg, fg="#e74c3c",
                 font=("Arial", 16, "bold")).pack(pady=(6, 12), fill=tk.X)

        btn_load = tk.Button(s, text="📂 LOAD DATASET", bg="#1abc9c", fg="white",
                             font=("Arial", 11, "bold"), relief="flat", command=self.load_data)
        btn_load.pack(fill=tk.X, pady=4, padx=8)

        tk.Frame(s, height=2, bg="grey").pack(fill=tk.X, pady=8, padx=8)

        # Operation buttons
        ops = [
            ("📊 Summary Statistics", self.op_summary),
            ("🔍 Filter Data", self.op_filter),
            ("➕ Insert Nulls", self.op_insert_nulls),
            ("⚡ Insert Outliers", self.op_insert_outliers),
            ("🧹 Fill Missing Values", self.op_fill_missing),
            ("⚖ Normalization", self.op_normalization),
            ("🗺️ Basemap Examples (open fullscreen)", self.op_basemap_examples),
        ]
        for text, cmd in ops:
            btn = tk.Button(s, text=text, bg=self.col_btn, fg="white",
                            font=("Arial", 10), anchor="w", padx=12, pady=8,
                            relief="groove", command=cmd)
            btn.pack(fill=tk.X, pady=6, padx=8)

        tk.Frame(s, height=2, bg="grey").pack(fill=tk.X, pady=12, padx=8)
        tk.Label(s, text="OPERATION SETTINGS", bg=self.col_bg, fg="#95a5a6",
                 font=("Arial", 10, "bold")).pack(anchor="w", padx=8)
        self.side_options = tk.Frame(s, bg=self.col_bg)
        self.side_options.pack(fill=tk.BOTH, expand=True, pady=6, padx=8)
        tk.Label(self.side_options, text="Select an operation above...", bg=self.col_bg, fg="grey").pack()

    def _build_top_controls(self):
        top = tk.Frame(self.main_area, bg=self.col_content, height=110)
        top.pack(side=tk.TOP, fill=tk.X, padx=10, pady=8)
        top.pack_propagate(False)

        tk.Label(top, text="VISUALIZATION STUDIO", font=("Arial", 12, "bold"),
                 bg=self.col_content, fg="#2c3e50").pack(anchor="w", padx=10, pady=4)

        row = tk.Frame(top, bg=self.col_content)
        row.pack(fill=tk.X, padx=10, pady=4)

        tk.Label(row, text="Type:", bg=self.col_content).pack(side=tk.LEFT)
        self.var_ptype = tk.StringVar()
        self.cb_ptype = ttk.Combobox(row, textvariable=self.var_ptype, state="readonly", width=28)
        self.cb_ptype['values'] = [
            "Histogram", "Box Plot", "Scatter Plot", "Bar Chart",
            "Line Plot", "Pie Chart", "Density Plot", "Violin Plot",
            "Bubble Plot", "Web Chart", "Contour Plot", "Geo Map (Scatter)",
            "Time Series", "Basemap Scatter", "Basemap Heatmap",
            "Basemap Filled", "Basemap Quiver", "Basemap Contour",
            "Basemap Mollweide", "Basemap Mercator", "Basemap Robinson"
        ]
        self.cb_ptype.pack(side=tk.LEFT, padx=6)
        self.cb_ptype.bind("<<ComboboxSelected>>", self.on_plot_change)

        tk.Label(row, text="X:", bg=self.col_content).pack(side=tk.LEFT, padx=(8,0))
        self.cb_x = ttk.Combobox(row, state="readonly", width=12)
        self.cb_x.pack(side=tk.LEFT, padx=4)

        tk.Label(row, text="Y:", bg=self.col_content).pack(side=tk.LEFT, padx=(8,0))
        self.cb_y = ttk.Combobox(row, state="readonly", width=12)
        self.cb_y.pack(side=tk.LEFT, padx=4)

        # second row of controls
        row2 = tk.Frame(top, bg=self.col_content)
        row2.pack(fill=tk.X, padx=10, pady=4)

        tk.Label(row2, text="Y Multi:", bg=self.col_content).pack(side=tk.LEFT)
        self.cb_y_multi = ttk.Combobox(row2, state="readonly", width=18)
        self.cb_y_multi.pack(side=tk.LEFT, padx=4)

        tk.Button(row2, text="Add Y", bg="#3498db", fg="white", font=("Arial", 9),
                  command=self.add_y_column).pack(side=tk.LEFT, padx=6)

        tk.Label(row2, text="Hue:", bg=self.col_content).pack(side=tk.LEFT, padx=(10,0))
        self.cb_hue = ttk.Combobox(row2, state="readonly", width=12)
        self.cb_hue.pack(side=tk.LEFT, padx=4)

        tk.Label(row2, text="Size:", bg=self.col_content).pack(side=tk.LEFT, padx=(10,0))
        self.cb_size = ttk.Combobox(row2, state="readonly", width=10)
        self.cb_size.pack(side=tk.LEFT, padx=4)

        self.var_x_only = tk.BooleanVar(value=False)
        tk.Checkbutton(row2, text="X-Only", variable=self.var_x_only, bg=self.col_content).pack(side=tk.LEFT, padx=8)

        tk.Button(row2, text="PLOT", bg=self.col_accent, fg="white", font=("Arial", 11, "bold"),
                  padx=12, pady=4, command=self.generate_plot).pack(side=tk.RIGHT, padx=10)

    def _build_plot_area(self):
        # Single full plot area to the right
        self.plot_frame = tk.Frame(self.main_area, bg="white")
        self.plot_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,10))

        # Initially show text output
        self.text_view = tk.Text(self.plot_frame, bg="#2c3e50", fg="white", font=("Consolas", 10))
        self.text_view.pack(fill=tk.BOTH, expand=True)
        self.canvas_widget = None
        self.current_fig = None

    def switch_to_text(self):
        self._clear_plot_frame()
        self.text_view.pack(fill=tk.BOTH, expand=True)

    def switch_to_plot(self):
        self.text_view.pack_forget()

    def _clear_plot_frame(self):
        # remove any embedded canvas and text
        if self.canvas_widget:
            try:
                self.canvas_widget.get_tk_widget().destroy()
            except Exception:
                pass
            self.canvas_widget = None
        for w in self.plot_frame.winfo_children():
            w.pack_forget()

    def log(self, msg, clear=False):
        self.switch_to_text()
        if clear:
            self.text_view.delete(1.0, tk.END)
        self.text_view.insert(tk.END, f"{msg}\n")
        self.text_view.see(tk.END)

    # ------- Data load & combos -------
    def load_data(self, path_override=None):
        if path_override:
            path = path_override
        else:
            path = filedialog.askopenfilename(filetypes=[("CSV/Excel", "*.csv *.xlsx")])
            if not path:
                return
        try:
            if path.lower().endswith('.csv'):
                self.df = pd.read_csv(path)
            else:
                self.df = pd.read_excel(path)
            # Clean unnamed
            self.df.columns = [f"Column_{i}" if str(c).startswith("Unnamed") else str(c) for i, c in enumerate(self.df.columns)]
            self.original_df = self.df.copy()
            self.log(f"Loaded: {os.path.basename(path)}", clear=True)
            self.log(f"Shape: {self.df.shape}")
            self.log(f"Columns:\n{list(self.df.columns)}")
            self.update_combos()
        except Exception as e:
            messagebox.showerror("Load Error", str(e))

    def update_combos(self):
        if self.df is None:
            return
        cols = list(self.df.columns)
        nums = [c for c in cols if pd.api.types.is_numeric_dtype(self.df[c])]
        for cb in [self.cb_x, self.cb_y, self.cb_hue, self.cb_size, self.cb_y_multi]:
            cb['values'] = cols if cb != self.cb_size else nums

    # ------- Sidebar operations -------
    def clear_side_options(self):
        for w in self.side_options.winfo_children():
            w.destroy()

    def op_summary(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="No dataset loaded.", bg=self.col_bg, fg="white").pack()
            return
        tk.Label(self.side_options, text="SUMMARY TOOLS", bg=self.col_bg, fg="white").pack(pady=6)
        tk.Button(self.side_options, text="Full Description", bg="#95a5a6", fg="white",
                  command=lambda: self.log(self.df.describe(include='all').to_string(), clear=True)).pack(fill=tk.X, pady=3)
        tk.Button(self.side_options, text="Missing Values Info", bg="#95a5a6", fg="white",
                  command=lambda: self.log(self.df.isnull().sum().to_string(), clear=True)).pack(fill=tk.X, pady=3)
        tk.Button(self.side_options, text="Data Types", bg="#95a5a6", fg="white",
                  command=lambda: self.log(self.df.dtypes.to_string(), clear=True)).pack(fill=tk.X, pady=3)

    def op_filter(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="No dataset loaded.", bg=self.col_bg, fg="white").pack()
            return
        tk.Label(self.side_options, text="FILTER", bg=self.col_bg, fg="white", font=("Arial", 10, "bold")).pack(pady=5)
        tk.Label(self.side_options, text="Col:", bg=self.col_bg, fg="white").pack(anchor="w")
        c_col = ttk.Combobox(self.side_options, values=list(self.df.columns))
        c_col.pack(fill=tk.X)
        tk.Label(self.side_options, text="Op:", bg=self.col_bg, fg="white").pack(anchor="w")
        c_op = ttk.Combobox(self.side_options, values=["==", "!=", ">", "<", ">=", "<="])
        c_op.pack(fill=tk.X)
        tk.Label(self.side_options, text="Val:", bg=self.col_bg, fg="white").pack(anchor="w")
        e_val = tk.Entry(self.side_options)
        e_val.pack(fill=tk.X)

        def run_filter():
            try:
                col, op, val_text = c_col.get(), c_op.get(), e_val.get()
                if col == "" or op == "":
                    self.log("Please select column and operator.", clear=True); return
                if pd.api.types.is_numeric_dtype(self.df[col]):
                    try:
                        val = float(val_text)
                    except:
                        self.log("Value must be numeric.", clear=True); return
                    q = f"`{col}` {op} @val"
                    self.df = self.df.query(q)
                else:
                    val_escaped = val_text.replace("'", "\\'")
                    q = f"`{col}` {op} '{val_escaped}'"
                    self.df = self.df.query(q)
                self.log(f"Filter applied: {q}", clear=True)
                self.log(f"New rows: {len(self.df)}")
                self.log(self.df.head().to_string())
                self.update_combos()
            except Exception as e:
                self.log(f"Filter Error: {e}")

        tk.Button(self.side_options, text="Apply", bg=self.col_accent, fg="white", command=run_filter).pack(fill=tk.X, pady=6)
        tk.Button(self.side_options, text="Reset Data", bg="red", fg="white",
                  command=lambda: (setattr(self, 'df', self.original_df.copy()), self.log("Data Reset", clear=True),
                                   self.log(self.df.head().to_string()))).pack(fill=tk.X)

    def op_insert_nulls(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="No dataset loaded.", bg=self.col_bg, fg="white").pack(); return
        tk.Label(self.side_options, text="INSERT NULLS", bg=self.col_bg, fg="white").pack(pady=6)
        c_col = ttk.Combobox(self.side_options, values=list(self.df.columns))
        c_col.pack(fill=tk.X)
        tk.Label(self.side_options, text="Percent (0-100):", bg=self.col_bg, fg="white").pack(anchor="w")
        e_pct = tk.Entry(self.side_options); e_pct.insert(0, "10"); e_pct.pack(fill=tk.X)

        def run():
            col = c_col.get()
            if col == "":
                self.log("Select a column.", clear=True); return
            try:
                pct = float(e_pct.get()) / 100.0
                mask = np.random.rand(len(self.df)) < pct
                self.df.loc[mask, col] = np.nan
                self.log(f"Inserted {int(pct*100)}% NaNs into {col}.", clear=True)
                self.log(self.df.isnull().sum().to_string())
            except Exception as e:
                self.log(f"Insert Nulls Error: {e}")

        tk.Button(self.side_options, text="Insert", bg=self.col_accent, fg="white", command=run).pack(fill=tk.X, pady=6)

    def op_insert_outliers(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="No dataset loaded.", bg=self.col_bg, fg="white").pack(); return
        tk.Label(self.side_options, text="INSERT OUTLIERS", bg=self.col_bg, fg="white").pack(pady=6)
        nums = self.df.select_dtypes(include=np.number).columns.tolist()
        c_col = ttk.Combobox(self.side_options, values=nums); c_col.pack(fill=tk.X)
        tk.Label(self.side_options, text="Number of outliers:", bg=self.col_bg, fg="white").pack(anchor="w")
        e_n = tk.Entry(self.side_options); e_n.insert(0, "5"); e_n.pack(fill=tk.X)

        def run():
            col = c_col.get()
            if col == "":
                self.log("Select numeric column.", clear=True); return
            try:
                n = int(e_n.get())
                idx = np.random.choice(self.df.index, min(n, len(self.df)), replace=False)
                vmax = self.df[col].max(skipna=True)
                if not np.isfinite(vmax):
                    vmax = self.df[col].mean(skipna=True)
                self.df.loc[idx, col] = vmax * 10
                self.log(f"Inserted {len(idx)} outliers into {col}.", clear=True)
                self.log(self.df.loc[idx].to_string())
            except Exception as e:
                self.log(f"Insert Outliers Error: {e}")

        tk.Button(self.side_options, text="Insert", bg=self.col_accent, fg="white", command=run).pack(fill=tk.X, pady=6)

    def op_fill_missing(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="No dataset loaded.", bg=self.col_bg, fg="white").pack(); return
        tk.Label(self.side_options, text="FILL MISSING", bg=self.col_bg, fg="white").pack(pady=6)
        c_col = ttk.Combobox(self.side_options, values=list(self.df.columns)); c_col.pack(fill=tk.X)

        v_meth = tk.StringVar(value="Mean")
        for m in ["Mean", "Median", "Mode", "Forward Fill", "Backward Fill", "Drop Rows"]:
            tk.Radiobutton(self.side_options, text=m, variable=v_meth, value=m, bg=self.col_bg, fg="white", selectcolor=self.col_bg).pack(anchor="w")

        def run():
            col = c_col.get(); meth = v_meth.get()
            if col == "": self.log("Select column.", clear=True); return
            try:
                if meth == "Drop Rows":
                    self.df.dropna(subset=[col], inplace=True)
                elif meth == "Mean":
                    if pd.api.types.is_numeric_dtype(self.df[col]):
                        self.df[col].fillna(self.df[col].mean(), inplace=True)
                elif meth == "Median":
                    if pd.api.types.is_numeric_dtype(self.df[col]):
                        self.df[col].fillna(self.df[col].median(), inplace=True)
                elif meth == "Mode":
                    mv = self.df[col].mode();
                    if not mv.empty: self.df[col].fillna(mv[0], inplace=True)
                elif meth == "Forward Fill":
                    self.df[col].fillna(method='ffill', inplace=True)
                elif meth == "Backward Fill":
                    self.df[col].fillna(method='bfill', inplace=True)
                self.log(f"Applied {meth} to {col}.", clear=True)
            except Exception as e:
                self.log(f"Fill Missing Error: {e}")

        tk.Button(self.side_options, text="Apply", bg=self.col_accent, fg="white", command=run).pack(fill=tk.X, pady=6)

    def op_normalization(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="No dataset loaded.", bg=self.col_bg, fg="white").pack(); return
        tk.Label(self.side_options, text="NORMALIZATION", bg=self.col_bg, fg="white").pack(pady=6)
        nums = self.df.select_dtypes(include=np.number).columns.tolist()
        c_col = ttk.Combobox(self.side_options, values=nums); c_col.pack(fill=tk.X)

        v_type = tk.StringVar(value="Min-Max")
        tk.Radiobutton(self.side_options, text="Min-Max", variable=v_type, value="Min-Max", bg=self.col_bg, fg="white", selectcolor=self.col_bg).pack(anchor="w")
        tk.Radiobutton(self.side_options, text="Z-Score", variable=v_type, value="Z-Score", bg=self.col_bg, fg="white", selectcolor=self.col_bg).pack(anchor="w")

        def run():
            col = c_col.get(); t = v_type.get()
            if col == "": self.log("Select numeric column.", clear=True); return
            try:
                if t == "Min-Max":
                    denom = (self.df[col].max() - self.df[col].min())
                    if denom != 0: self.df[col] = (self.df[col] - self.df[col].min()) / denom
                else:
                    std = self.df[col].std()
                    if std != 0: self.df[col] = (self.df[col] - self.df[col].mean()) / std
                self.log(f"Normalized {col} using {t}.", clear=True)
                self.log(self.df[col].head().to_string())
            except Exception as e:
                self.log(f"Normalization Error: {e}")

        tk.Button(self.side_options, text="Run", bg=self.col_accent, fg="white", command=run).pack(fill=tk.X, pady=6)

    # Basemap examples opener (opens a small chooser then spawns fullscreen basemap)
    def op_basemap_examples(self):
        self.clear_side_options()
        if self.df is None:
            tk.Label(self.side_options, text="Load a geospatial dataset first.", bg=self.col_bg, fg="white").pack()
            return

        tk.Label(self.side_options, text="Basemap Examples (will open fullscreen windows)", bg=self.col_bg, fg="white").pack(pady=6)
        variants = [
            "Country locations",
            "Renewable energy share (bubble)",
            "Top 10 CO2 emitters",
            "Low access to electricity (<75%)",
            "Renewable vs CO2",
        ]
        var_cb = ttk.Combobox(self.side_options, values=variants)
        var_cb.pack(fill=tk.X, pady=4)

        proj_cb = ttk.Combobox(self.side_options, values=["cyl", "merc", "ortho", "robin"], state="readonly")
        proj_cb.set("ortho")
        proj_cb.pack(fill=tk.X, pady=4)

        def run():
            variant = var_cb.get()
            proj = proj_cb.get() or "ortho"
            if not variant:
                self.log("Select a basemap variant.", clear=True); return
            # spawn thread to show fullscreen basemap so Tk stays responsive
            threading.Thread(target=self._show_basemap_fullscreen, args=(variant, proj), daemon=True).start()

        tk.Button(self.side_options, text="Open Basemap (fullscreen)", bg=self.col_accent, fg="white", command=run).pack(fill=tk.X, pady=6)

    # ------- Helpers -------
    def add_y_column(self):
        y_col = self.cb_y_multi.get()
        if y_col and y_col not in self.selected_y_columns:
            self.selected_y_columns.append(y_col)
        elif y_col in self.selected_y_columns:
            self.selected_y_columns.remove(y_col)
        display = ", ".join(self.selected_y_columns[:3]) + ("..." if len(self.selected_y_columns) > 3 else "")
        self.cb_y.set(display)

    def on_plot_change(self, event):
        if self.df is None: return
        ptype = self.cb_ptype.get()
        cols = list(self.df.columns)
        nums = [c for c in cols if pd.api.types.is_numeric_dtype(self.df[c])]

        if ptype == "Pie Chart":
            self.cb_x['values'] = cols; self.cb_y['values'] = nums
        elif ptype == "Bubble Plot":
            self.cb_x['values'] = nums; self.cb_y['values'] = nums; self.cb_size['values'] = nums
        elif ptype == "Time Series":
            self.cb_x['values'] = cols; self.cb_y['values'] = nums; self.cb_hue['values'] = cols
        elif ptype.startswith("Basemap"):
            # basemap expects lon/lat columns - give full list
            self.cb_x['values'] = cols; self.cb_y['values'] = cols; self.cb_hue['values'] = cols
        else:
            self.cb_x['values'] = cols
            self.cb_y['values'] = nums if ptype not in ["Scatter Plot"] else cols

    # ------- Plot generation (embedded for normal plots) -------
    def generate_plot(self):
        if self.df is None:
            messagebox.showwarning("No data", "Load a dataset first.")
            return

        ptype = self.cb_ptype.get()
        x = self.cb_x.get()
        y = self.cb_y.get()
        hue = self.cb_hue.get() or None
        size_col = self.cb_size.get() or None
        x_only = self.var_x_only.get()

        # Basemap family handled by fullscreen thread
        if ptype.startswith("Basemap"):
            # call fullscreen basemap using specified projection variant mapping
            variant = ptype.replace("Basemap ", "").strip()
            proj = "ortho" if "Ortho" in ptype or "Orthographic" in ptype else "merc"
            threading.Thread(target=self._show_basemap_fullscreen, args=(variant, proj, x, y, hue, size_col), daemon=True).start()
            return

        # Geo unprojected scatter (plotted embedded)
        if ptype == "Geo Map (Scatter)":
            if not (x and y):
                messagebox.showinfo("Select columns", "Select Longitude (X) and Latitude (Y) columns")
                return

        # Build figure and embed
        self._clear_plot_frame()
        self.switch_to_plot()
        fig = plt.Figure(figsize=(12,8), dpi=100)
        ax = fig.add_subplot(111)

        try:
            plot_data = self.df.copy()

            if x_only and x:
                plot_data_clean = plot_data.dropna(subset=[x])
                if pd.api.types.is_numeric_dtype(plot_data_clean[x]):
                    ax.hist(plot_data_clean[x], bins=30, edgecolor='black', alpha=0.75)
                else:
                    counts = plot_data_clean[x].value_counts()
                    ax.bar(range(len(counts)), counts.values, edgecolor='black', alpha=0.75)
                    ax.set_xticks(range(len(counts))); ax.set_xticklabels(counts.index, rotation=45)
                ax.set_title(f"Distribution of {x}")
            elif ptype == "Histogram":
                if x:
                    sd = plot_data.dropna(subset=[x])
                    sns.histplot(data=sd, x=x, hue=hue, kde=True, ax=ax)
                else:
                    ax.text(0.5,0.5,"Select X column", ha='center')
            elif ptype == "Box Plot":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    sns.boxplot(data=sd, x=x, y=y, hue=hue, ax=ax)
                    ax.tick_params(axis='x', rotation=45)
                else:
                    ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Scatter Plot":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    sns.scatterplot(data=sd, x=x, y=y, hue=hue, ax=ax)
                else:
                    ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Bubble Plot":
                if x and y and size_col:
                    sd = plot_data.dropna(subset=[x,y,size_col])
                    sns.scatterplot(data=sd, x=x, y=y, size=size_col, hue=hue, sizes=(20,500), ax=ax, alpha=0.6)
                else:
                    ax.text(0.5,0.5,"Select X, Y and Size columns", ha='center')
            elif ptype == "Bar Chart":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    sns.barplot(data=sd, x=x, y=y, hue=hue, ax=ax)
                    ax.tick_params(axis='x', rotation=45)
                else:
                    ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Line Plot":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    try:
                        sd[x] = pd.to_datetime(sd[x]); sd = sd.sort_values(by=x)
                    except:
                        pass
                    sns.lineplot(data=sd, x=x, y=y, hue=hue, ax=ax)
                else:
                    ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Pie Chart":
                if x:
                    temp = plot_data.dropna(subset=[x])
                    if y: temp = temp.dropna(subset=[y]); data = temp.groupby(x)[y].sum()
                    else: data = temp[x].value_counts()
                    ax.pie(data, labels=data.index, autopct='%1.1f%%', startangle=90)
                else:
                    ax.text(0.5,0.5,"Select X column", ha='center')
            elif ptype == "Density Plot":
                if x:
                    sd = plot_data.dropna(subset=[x])
                    sns.kdeplot(data=sd, x=x, hue=hue, fill=True, ax=ax)
                else:
                    ax.text(0.5,0.5,"Select X column", ha='center')
            elif ptype == "Violin Plot":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    sns.violinplot(data=sd, x=x, y=y, hue=hue, ax=ax)
                    ax.tick_params(axis='x', rotation=45)
                else:
                    ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Web Chart":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    categories = sd[x].unique()
                    values = [sd[sd[x]==cat][y].sum() for cat in categories]
                    angles = np.linspace(0, 2*np.pi, len(categories), endpoint=False).tolist()
                    vals = values + [values[0]]; angs = angles + [angles[0]]
                    ax = fig.add_subplot(111, projection='polar'); ax.plot(angs, vals, 'o-', linewidth=2); ax.fill(angs, vals, alpha=0.25)
                    ax.set_xticks(angles); ax.set_xticklabels(categories); ax.set_title("Web/Radar Chart")
                else: ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Contour Plot":
                if x and y:
                    sd = plot_data.dropna(subset=[x,y])
                    if len(sd) > 3:
                        xvals = sd[x].values; yvals = sd[y].values; zvals = np.arange(len(sd))
                        ax.tricontourf(xvals, yvals, zvals, levels=15, cmap='viridis')
                        ax.tricontour(xvals, yvals, zvals, levels=15, colors='black', linewidths=0.5, alpha=0.3)
                        plt.colorbar(ax.collections[0], ax=ax, label='Density')
                        ax.set_xlabel(x); ax.set_ylabel(y)
                    ax.set_title("Contour Plot")
                else:
                    ax.text(0.5,0.5,"Select X and Y", ha='center')
            elif ptype == "Geo Map (Scatter)":
                sd = plot_data.dropna(subset=[x,y])
                ax.scatter(sd[x].astype(float), sd[y].astype(float), c='orange', alpha=0.6, edgecolors='k')
                ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude"); ax.set_title("Geographical Distribution (unprojected)")
            elif ptype == "Time Series":
                if x and (y or self.selected_y_columns):
                    ycols = self.selected_y_columns if self.selected_y_columns else [y]
                    cols_to_check = [x] + ycols
                    sd = plot_data.dropna(subset=cols_to_check)
                    try:
                        sd[x] = pd.to_datetime(sd[x]); sd = sd.sort_values(by=x)
                        colors = plt.cm.tab10(np.linspace(0,1,len(ycols)))
                        for idx, ycol in enumerate(ycols):
                            if hue:
                                for g in sd[hue].unique():
                                    gdata = sd[sd[hue]==g]
                                    ax.plot(gdata[x], gdata[ycol], label=f"{ycol}-{g}", color=colors[idx], marker='o')
                            else:
                                ax.plot(sd[x], sd[ycol], label=ycol, marker='o', color=colors[idx])
                        ax.legend(); ax.set_xlabel("Date"); ax.set_ylabel("Value")
                        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
                    except Exception as e:
                        ax.text(0.5,0.5,f"Time Series Error: {e}", ha='center')
                else:
                    ax.text(0.5,0.5,"Select X (date) and Y (value) or use Add Y", ha='center')
            else:
                ax.text(0.5,0.5,f"Plot type '{ptype}' not implemented", ha='center')

            fig.tight_layout()
            self.current_fig = fig
            canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            self.canvas_widget = canvas

        except Exception as e:
            self._clear_plot_frame()
            self.log(f"Plot Error: {e}", clear=True)

    # ------- Basemap fullscreen plotting (A1) -------
    def _show_basemap_fullscreen(self, variant, projection_choice='ortho', lon_col=None, lat_col=None, hue=None, size_col=None):
        """
        Runs in background thread. Opens a new matplotlib window (fullscreen) to render Basemap-based visualizations.
        variant: string selecting which basemap example to render (user-chosen)
        projection_choice: 'cyl','ortho','robin','merc' etc.
        lon_col, lat_col: optional override columns
        """
        if not BASEMAP_AVAILABLE:
            # show message in main Tk thread
            self.root.after(0, lambda: messagebox.showerror("Basemap missing", "Basemap not installed in this environment.\nInstall basemap and basemap-data." ))
            return

        # Ensure dataset exists
        df = self.df
        if df is None:
            self.root.after(0, lambda: messagebox.showinfo("No data", "Load dataset containing longitude/latitude first."))
            return

        # Helper: find lon/lat columns
        def find_lon_lat_columns(df):
            lon_keys = ['lon','longitude','lng','long']
            lat_keys = ['lat','latitude']
            lon_c = None; lat_c = None
            for c in df.columns:
                lc = c.lower()
                if lon_c is None and any(k in lc for k in lon_keys):
                    lon_c = c
                if lat_c is None and any(k in lc for k in lat_keys):
                    lat_c = c
            return lon_c, lat_c

        # normalize arrays to numeric floats
        def normalize_lon_lat(lons_raw, lats_raw):
            lons = pd.to_numeric(lons_raw, errors='coerce')
            lats = pd.to_numeric(lats_raw, errors='coerce')
            return lons.values, lats.values

        try:
            # choose columns
            det_lon, det_lat = find_lon_lat_columns(df)
            lon_col = lon_col or det_lon
            lat_col = lat_col or det_lat
            if not lon_col or not lat_col:
                self.root.after(0, lambda: messagebox.showerror("No coordinates", "Longitude/Latitude columns not found in dataset."))
                return

            lons_raw = df[lon_col]
            lats_raw = df[lat_col]
            lons, lats = normalize_lon_lat(lons_raw, lats_raw)
            mask = np.isfinite(lons) & np.isfinite(lats)
            if not mask.any():
                self.root.after(0, lambda: messagebox.showerror("No coordinates", "Dataset appears to contain no valid coordinates."))
                return

            # Start a new figure (fullscreen) in its own thread
            fig = plt.figure(figsize=(16,9))
            # Try to maximize / full-screen for many backends:
            try:
                mng = plt.get_current_fig_manager()
                # toggling fullscreen if available
                try:
                    mng.full_screen_toggle()
                except Exception:
                    try:
                        mng.window.state('zoomed')  # Windows
                    except Exception:
                        pass
            except Exception:
                pass

            # projection kwargs
            proj = projection_choice or 'ortho'
            # pick Basemap projection args best-fit
            if proj == 'ortho':
                m = Basemap(projection='ortho', lon_0=0, lat_0=20, resolution='l')
            elif proj == 'robin' or proj == 'robinson':
                m = Basemap(projection='robin', lon_0=0, resolution='l')
            elif proj == 'merc':
                m = Basemap(projection='merc', llcrnrlat=-80, urcrnrlat=80, llcrnrlon=-180, urcrnrlon=180, resolution='c')
            else:
                m = Basemap(projection='cyl', resolution='c')

            ax = fig.add_subplot(111)
            m.drawcoastlines(); m.drawcountries()
            try:
                m.drawmapboundary(fill_color='lightblue'); m.fillcontinents(color='lightgrey', lake_color='lightblue')
            except Exception:
                pass

            # map coordinates
            xs, ys = m(lons[mask], lats[mask])

            variant_lower = variant.lower()
            # Implement a few variants from user's Module 5 (expand as needed)
            if "country locations" in variant_lower or "entity locations" in variant_lower:
                m.scatter(xs, ys, s=20, c='cyan', alpha=0.85, edgecolor='k', zorder=5)
                ax.set_title("Entity / Country Locations")
            elif "renewable" in variant_lower and "share" in variant_lower or "renewable" in variant_lower:
                # attempt to find renewable column
                col = next((c for c in df.columns if "renewable" in c.lower() and "share" in c.lower()), None)
                if col is None:
                    col = next((c for c in df.columns if "renewable" in c.lower()), None)
                if col is None:
                    ax.text(0.5,0.5,"Renewable column not found", ha='center')
                else:
                    vals = pd.to_numeric(df[col].values[mask], errors='coerce')
                    sc = m.scatter(xs, ys, s=30, c=vals, cmap='Greens', alpha=0.75, edgecolor='k', zorder=5)
                    fig.colorbar(sc, ax=ax, orientation='vertical', pad=0.02, label=col)
                    ax.set_title("Renewable Energy (share) Map")
            elif "top 10 co2" in variant_lower or "co2" in variant_lower:
                co2_col = next((c for c in df.columns if "co2" in c.lower()), None)
                entity_col = next((c for c in df.columns if c.lower() in ("entity","country","name")), None)
                if co2_col is None or entity_col is None:
                    ax.text(0.5,0.5,"CO2 or Entity column not found", ha='center')
                else:
                    top10 = df.groupby(entity_col)[co2_col].max().nlargest(10).reset_index()
                    merged = top10.merge(df[[entity_col, lon_col, lat_col]], on=entity_col, how='left')
                    lon_m = pd.to_numeric(merged[lon_col], errors='coerce').values
                    lat_m = pd.to_numeric(merged[lat_col], errors='coerce').values
                    xm, ym = m(lon_m, lat_m)
                    m.scatter(xm, ym, s=120, c='red', edgecolor='k', zorder=6)
                    ax.set_title("Top 10 CO2 Emitting Countries")
            elif "low access" in variant_lower or "<75" in variant_lower:
                access_col = next((c for c in df.columns if "access to electricity" in c.lower()), None)
                if access_col is None:
                    ax.text(0.5,0.5,"Access to electricity column not found", ha='center')
                else:
                    vals = pd.to_numeric(df[access_col], errors='coerce')
                    mask2 = (vals < 75) & np.isfinite(vals)
                    if mask2.any():
                        x2, y2 = m(lons[mask2], lats[mask2])
                        m.scatter(x2, y2, s=80, c='orange', edgecolor='k', zorder=6)
                        ax.set_title("Countries with <75% Electricity Access")
                    else:
                        ax.set_title("No countries with <75% electricity access in dataset")
            else:
                # fallback: simple scatter
                m.scatter(xs, ys, s=40, c='darkblue', alpha=0.7, zorder=5)
                ax.set_title(f"Basemap: {variant}")

            plt.tight_layout()
            plt.show()
        except Exception as e:
            # surface error to user
            self.root.after(0, lambda: messagebox.showerror("Basemap plot error", str(e)))

# Run app
if __name__ == "__main__":
    root = tk.Tk()
    app = MasterDashboard(root)
    root.mainloop()
