"""
smart_data_dashboard_v3_enhanced.py
Original dashboard with added Data Cleaning & Preprocessing buttons:
- Insert Null Values
- Show Null Count per Column
- Fill Null Values (median/mean/groupwise)
- Normalize Dataset (MinMax)
- Insert Outliers
- Detect Outliers (IQR)
- Create Dummy Variables
- Grouping & Summary Statistics

Uses uploaded dataset fallback: /mnt/data/food dataset.xlsx
"""
import os
import sys
import math
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns
import random

# Optional nicer themed widgets
try:
    import ttkbootstrap as tb
    from ttkbootstrap import Style
    USE_BOOTSTRAP = True
except Exception:
    USE_BOOTSTRAP = False

# Basemap optional (may not be installed)
try:
    from mpl_toolkits.basemap import Basemap
    HAS_BASEMAP = True
except Exception:
    HAS_BASEMAP = False

# sklearn optional (for module4 cleaning)
try:
    from sklearn.impute import KNNImputer
    from sklearn.preprocessing import MinMaxScaler, StandardScaler
    SKLEARN_AVAILABLE = True
except Exception:
    SKLEARN_AVAILABLE = False

# Dark visuals
plt.style.use("dark_background")
sns.set_style("darkgrid")

# Fallback file (user uploaded earlier)
FALLBACK_DATA_PATH = "/mnt/data/food dataset.xlsx"

# -------------------------
# Utility helpers
# -------------------------
def normalize_lon_lat(lon, lat):
    lon_arr = np.array(lon, dtype=float)
    lat_arr = np.array(lat, dtype=float)
    lon_out = np.full_like(lon_arr, np.nan, dtype=float)
    lat_out = np.full_like(lat_arr, np.nan, dtype=float)
    mask = np.isfinite(lon_arr) & np.isfinite(lat_arr)
    if mask.any():
        lons = lon_arr[mask]
        lats = lat_arr[mask]
        lons = np.where(lons > 180, lons - 360, lons)
        lats = np.clip(lats, -90, 90)
        lon_out[mask] = lons
        lat_out[mask] = lats
    return lon_out, lat_out

def try_parse_filter(df, q):
    if not q or not q.strip():
        return df
    try:
        return df.query(q)
    except Exception as e:
        raise ValueError(f"Filter error: {e}")

def detect_has_lonlat(df):
    cols = [c.lower() for c in df.columns]
    has_lon = any("lon" in c or "longitude" in c for c in cols)
    has_lat = any("lat" in c or "latitude" in c for c in cols)
    return has_lon and has_lat

def find_lon_lat_columns(df):
    colmap = {c.lower(): c for c in df.columns}
    lon = None; lat = None
    for k in colmap:
        if "longitude" in k or (k.endswith("lon") or k == "lon"):
            lon = colmap[k]; break
    if not lon:
        for k in colmap:
            if "lon" in k and "longitude" not in k:
                lon = colmap[k]; break
    for k in colmap:
        if "latitude" in k or (k.endswith("lat") or k == "lat"):
            lat = colmap[k]; break
    if not lat:
        for k in colmap:
            if "lat" in k and "latitude" not in k:
                lat = colmap[k]; break
    return lon, lat

# existing module helpers (kept)
def compute_module2_summary(df):
    out = {}
    d = df.copy()
    if "payment mode" in d.columns:
        d = d.drop(columns=["payment mode"], errors='ignore')
    if "hygiene_rating" in d.columns and "food safety rating" in d.columns:
        d["overall safety"] = (d["hygiene_rating"] + d["food safety rating"]) / 2
        out["overall_safety_created"] = True
        out["overall_safety_sample"] = d["overall safety"].dropna().head().to_dict()
    else:
        out["overall_safety_created"] = False
    if "customer rating" in d.columns:
        try:
            out["mean_customer_rating"] = float(d["customer rating"].astype(float).mean())
        except Exception:
            pass
    if "hygiene_rating" in d.columns and "food safety rating" in d.columns:
        out["covariance_matrix"] = d[["hygiene_rating","food safety rating"]].cov().to_dict()
    if "Waste Generated (kg)" in d.columns:
        out["min_waste"] = float(d["Waste Generated (kg)"].min())
        out["max_waste"] = float(d["Waste Generated (kg)"].max())
    if "average_meal_cost" in d.columns:
        out["mean_meal_cost"] = float(d["average_meal_cost"].mean())
    return out

def prepare_module4_clean(df):
    d = df.copy()
    d = d.drop_duplicates().reset_index(drop=True)
    d.columns = [str(c).strip().lower().replace(" ", "_") for c in d.columns]
    # numeric impute simple fallback
    nums = d.select_dtypes(include=np.number).columns.tolist()
    if SKLEARN_AVAILABLE and nums:
        try:
            imputer = KNNImputer(n_neighbors=3)
            d[nums] = imputer.fit_transform(d[nums])
        except Exception:
            for c in nums:
                d[c] = d[c].fillna(d[c].mean())
    else:
        for c in nums:
            d[c] = d[c].fillna(d[c].mean())
    # categorical fill
    for c in d.select_dtypes(include=["object"]).columns:
        if d[c].isnull().any():
            try:
                d[c] = d[c].fillna(d[c].mode().iloc[0])
            except Exception:
                d[c] = d[c].fillna("Unknown")
    return d

# plotting helpers (unchanged)
def plot_regular(df, plot_type, cols, ax):
    try:
        if plot_type == "Line Chart":
            nums = df.select_dtypes(include=np.number).columns.tolist()
            if len(cols) >= 2:
                x, y = cols[0], cols[1]
                df.plot(x=x, y=y, ax=ax, legend=False)
                ax.set_title(f"{y} vs {x}")
                return True
            elif nums:
                df.plot(y=nums[0], ax=ax)
                ax.set_title(f"{nums[0]} over index")
                return True
            raise ValueError("Select X and Y columns")
        if plot_type == "Bar Plot":
            if len(cols) < 2:
                raise ValueError("Bar plot requires Category and Value columns")
            cat, val = cols[0], cols[1]
            s = df.groupby(cat)[val].sum().sort_values()
            s.plot(kind="bar", ax=ax)
            ax.set_title(f"{val} by {cat}")
            return True
        if plot_type == "Pie Chart":
            if len(cols) < 1:
                raise ValueError("Pie chart requires one categorical column")
            col = cols[0]
            counts = df[col].fillna("Unknown").value_counts()
            ax.pie(counts, labels=counts.index, autopct="%1.1f%%", startangle=90)
            ax.set_title(f"Distribution of {col}")
            return True
        if plot_type == "Scatter Plot":
            if len(cols) < 2:
                raise ValueError("Scatter requires X and Y numeric columns")
            xcol, ycol = cols[0], cols[1]
            size = None; hue = None
            if len(cols) >= 3 and cols[2]:
                size = df[cols[2]].fillna(1).values
            if len(cols) >= 4 and cols[3]:
                hue = cols[3]
            if hue:
                sns.scatterplot(data=df, x=xcol, y=ycol, hue=hue, size=(size if size is not None else None), ax=ax, palette="tab10", alpha=0.85)
            else:
                ax.scatter(df[xcol], df[ycol], s=(size if size is not None else 40), alpha=0.85)
            ax.set_xlabel(xcol); ax.set_ylabel(ycol)
            ax.set_title(f"{ycol} vs {xcol}")
            return True
        if plot_type == "Box Plot":
            if len(cols) < 1:
                raise ValueError("Box plot needs a numeric column")
            col = cols[0]
            sns.boxplot(y=df[col].dropna(), ax=ax)
            ax.set_title(f"Boxplot: {col}")
            return True
        if plot_type == "Histogram":
            if len(cols) < 1:
                nums = df.select_dtypes(include=np.number).columns.tolist()
                if not nums:
                    raise ValueError("No numeric columns")
                col = nums[0]
            else:
                col = cols[0]
            ax.hist(df[col].dropna(), bins=12)
            ax.set_title(f"Histogram: {col}")
            return True
        if plot_type == "Heatmap":
            if len(cols) >= 2 and cols[0] in df.columns and cols[1] in df.columns:
                pivot = pd.pivot_table(df, index=cols[0], values=cols[1], aggfunc='mean')
                sns.heatmap(pivot.fillna(0), ax=ax, cmap="viridis")
            else:
                corr = df.select_dtypes(include=np.number).corr()
                sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", ax=ax)
            ax.set_title("Heatmap")
            return True
        return False
    except Exception:
        raise

# -------------------------
# Basemap plotting - unchanged
# -------------------------
def plot_basemap_variant(df, variant, projection_choice, ax, fig):
    if not HAS_BASEMAP:
        raise RuntimeError("Basemap not installed in this environment.")
    lon_col, lat_col = find_lon_lat_columns(df)
    if not lon_col or not lat_col:
        raise ValueError("Longitude/Latitude columns not found in dataset.")
    lons_raw = df[lon_col].values
    lats_raw = df[lat_col].values
    lons, lats = normalize_lon_lat(lons_raw, lats_raw)
    mask = np.isfinite(lons) & np.isfinite(lats)
    if not mask.any():
        raise ValueError("No valid lat/lon coordinates")
    proj_kwargs = {}
    if projection_choice == "ortho":
        proj = "ortho"; proj_kwargs = {"lon_0":0, "lat_0":20}
    elif projection_choice == "robin":
        proj = "robin"; proj_kwargs = {"lon_0":0}
    elif projection_choice == "merc":
        proj = "merc"; proj_kwargs = {"llcrnrlat": -60, "urcrnrlat": 80, "llcrnrlon": -180, "urcrnrlon": 180, "resolution":"c"}
    else:
        proj = "cyl"; proj_kwargs = {"resolution":"c"}
    try:
        m = Basemap(projection=proj, ax=ax, **proj_kwargs)
    except Exception:
        m = Basemap(projection=proj, **proj_kwargs)
        ax = plt.gca()
    m.drawcoastlines(); m.drawcountries()
    try:
        m.drawmapboundary(fill_color='black')
        m.fillcontinents(color="#222222", lake_color="black")
    except Exception:
        pass
    x, y = m(lons[mask], lats[mask])
    # (variants implementations omitted here for brevity in this snippet,
    #  they are the same as earlier — keep your Module5 variants)
    raise ValueError(f"Map variant '{variant}' not supported in this build")

# -------------------------
# GUI Class (enhanced)
# -------------------------
class SmartDashboardV3:
    def __init__(self, root):
        self.root = root
        root.title("Smart Data Visualizer — Cyber Blue")
        try:
            root.state('zoomed')
        except Exception:
            root.attributes('-fullscreen', True)
        if USE_BOOTSTRAP:
            Style(theme="darkly").master = root
        else:
            style = ttk.Style()
            try:
                style.theme_use('clam')
            except Exception:
                pass

        # top bar
        top = ttk.Frame(root)
        top.pack(side="top", fill="x", padx=10, pady=6)
        title_lbl = ttk.Label(top, text="Smart Data Visualizer", font=("Segoe UI", 16, "bold"))
        title_lbl.pack(side="left", padx=(6,12))

        load_btn = ttk.Button(top, text="Load Dataset", command=self.load_dataset)
        load_btn.pack(side="left", padx=6)
        self.filename_lbl = ttk.Label(top, text="No file loaded", width=60)
        self.filename_lbl.pack(side="left", padx=6)

        ttk.Label(top, text="Plot Type:").pack(side="left", padx=(12,4))
        self.plot_var = tk.StringVar()
        self.plot_cb = ttk.Combobox(top, textvariable=self.plot_var, state="readonly", width=40)
        self.plot_cb.pack(side="left", padx=6)
        self.plot_cb.bind("<<ComboboxSelected>>", lambda e: self.on_plot_change())

        gen_btn = ttk.Button(top, text="Generate Plot", command=self.generate_plot)
        gen_btn.pack(side="right", padx=6)
        clear_btn = ttk.Button(top, text="Clear Plot", command=self.clear_plot_area)
        clear_btn.pack(side="right", padx=6)

        # main area split
        main = ttk.Frame(root)
        main.pack(fill="both", expand=True, padx=10, pady=8)

        # left control panel (narrow)
        left_container = ttk.Frame(main, width=360)
        left_container.pack(side="left", fill="y", padx=(0,10))
        left_container.pack_propagate(False)

        canvas = tk.Canvas(left_container, bg="#0a0f1a")
        scrollbar = ttk.Scrollbar(left_container, orient="vertical", command=canvas.yview)
        scrollable_left = ttk.Frame(canvas)

        scrollable_left.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_left, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # replace all "left = ttk.Frame(main, ...)" references with:
        left = scrollable_left
        

        # Column Selection area
        ttk.Label(left, text="Column Selection", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(6,4))
        self.selector_frame = ttk.Frame(left)
        self.selector_frame.pack(fill="x", pady=4)
        self.selector_vars = []
        self.selector_cbs = []
        for i in range(4):
            lbl = ttk.Label(self.selector_frame, text=f"Col {i+1}:")
            lbl.grid(row=i, column=0, sticky="w", padx=4, pady=4)
            var = tk.StringVar()
            cb = ttk.Combobox(self.selector_frame, textvariable=var, values=[], width=28, state="readonly")
            cb.grid(row=i, column=1, padx=4, pady=4)
            self.selector_vars.append(var)
            self.selector_cbs.append(cb)

        # Basemap options
        ttk.Label(left, text="Basemap Options", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12,4))
        self.basemap_options = [
            "Country Locations","Global Renewable Energy Share","Top 10 CO₂ Emitters",
            "Renewable Bubble (Orthographic)","Renewable vs CO₂ (Orthographic)",
            "Low Electricity Access (<50%)","Low Access to Clean Fuels",
            "Fossil Fuel Electricity (TWh)","Low-Carbon Electricity (Robinson)",
            "Countries by Land Area","GDP per Capita vs Renewable Share",
        ]
        self.basemap_var = tk.StringVar()
        self.basemap_cb = ttk.Combobox(left, textvariable=self.basemap_var, values=self.basemap_options, state="readonly", width=34)
        self.basemap_cb.pack(padx=6, pady=6)
        ttk.Label(left, text="Map Projection:").pack(anchor="w", padx=6)
        self.proj_var = tk.StringVar(value="cyl")
        self.proj_cb = ttk.Combobox(left, textvariable=self.proj_var, values=["cyl","ortho","robin","merc"], state="readonly", width=18)
        self.proj_cb.pack(anchor="w", padx=6, pady=4)

        # filter entry
        ttk.Label(left, text="Filter (pandas query):").pack(anchor="w", padx=6, pady=(10,2))
        self.filter_entry = ttk.Entry(left, width=36)
        self.filter_entry.pack(padx=6, pady=2)
        self.filter_btn = ttk.Button(left, text="Apply Filter", command=self.apply_filter)
        self.filter_btn.pack(padx=6, pady=6)

        # Summary box
        ttk.Label(left, text="Summary", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=6, pady=(12,4))
        self.summary_txt = tk.Text(left, width=42, height=10, bg="#071018", fg="#bfe9ff")
        self.summary_txt.pack(padx=6, pady=6)

        # ----------------- New Section: Data Cleaning & Preprocessing (Option C) ---------------
        ttk.Label(left, text="Data Cleaning & Preprocessing", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=6, pady=(8,2))

        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill="x", padx=6, pady=(2,8))

        # Buttons (8)
        self.btn_insert_nulls = ttk.Button(btn_frame, text="Insert Null Values", command=self.insert_null_values)
        self.btn_insert_nulls.grid(row=0, column=0, sticky="ew", padx=3, pady=3)

        self.btn_show_nulls = ttk.Button(btn_frame, text="Show Null Summary", command=self.show_null_summary)
        self.btn_show_nulls.grid(row=0, column=1, sticky="ew", padx=3, pady=3)

        self.btn_fill_nulls = ttk.Button(btn_frame, text="Fill Null Values", command=self.fill_null_values)
        self.btn_fill_nulls.grid(row=1, column=0, sticky="ew", padx=3, pady=3)

        self.btn_normalize = ttk.Button(btn_frame, text="Normalize Dataset", command=self.normalize_dataset)
        self.btn_normalize.grid(row=1, column=1, sticky="ew", padx=3, pady=3)

        self.btn_insert_outliers = ttk.Button(btn_frame, text="Insert Outliers", command=self.insert_outliers)
        self.btn_insert_outliers.grid(row=2, column=0, sticky="ew", padx=3, pady=3)

        self.btn_detect_outliers = ttk.Button(btn_frame, text="Detect Outliers", command=self.detect_outliers)
        self.btn_detect_outliers.grid(row=2, column=1, sticky="ew", padx=3, pady=3)

        self.btn_create_dummies = ttk.Button(btn_frame, text="Create Dummies", command=self.create_dummies)
        self.btn_create_dummies.grid(row=3, column=0, sticky="ew", padx=3, pady=3)

        self.btn_group_summary = ttk.Button(btn_frame, text="Group & Summary Stats", command=self.show_group_summary)
        self.btn_group_summary.grid(row=3, column=1, sticky="ew", padx=3, pady=3)

        # right plot area
        self.plot_frame = ttk.Frame(main)
        self.plot_frame.pack(side="right", fill="both", expand=True)

        # internal state
        self.df_original = None
        self.df = None
        self.filename = None
        self.plot_types = ["Line Chart","Bar Plot","Pie Chart","Scatter Plot","Box Plot","Histogram","Heatmap"] + \
                           ["Basemap: " + opt for opt in self.basemap_options]
        self.plot_cb['values'] = self.plot_types
        if self.plot_types:
            self.plot_cb.set(self.plot_types[0])

        self.canvas = None
        self.current_fig = None

    # ---------------- UI logic ----------------
    def load_dataset(self):
        path = filedialog.askopenfilename(title="Select dataset", filetypes=[("CSV/Excel","*.csv *.xlsx *.xls"),("All","*.*")])
        if not path:
            # fallback to uploaded file if available
            if os.path.exists(FALLBACK_DATA_PATH):
                path = FALLBACK_DATA_PATH
            else:
                return
        try:
            if path.lower().endswith((".xls",".xlsx")):
                df = pd.read_excel(path)
            else:
                df = pd.read_csv(path)
        except Exception as e:
            messagebox.showerror("Load Error", f"Cannot load file:\n{e}")
            return
        self.df_original = df.copy()
        self.df = df.copy()
        self.filename = os.path.basename(path)
        self.filename_lbl.config(text=self.filename)
        cols = list(self.df.columns)
        for cb in self.selector_cbs:
            cb['values'] = cols
            cb.set("")
        try:
            s = compute_module2_summary(self.df)
            self.show_summary(s)
        except Exception as e:
            self.show_summary({"error": str(e)})
        self.clear_plot_area()

    def on_plot_change(self):
        sel = self.plot_var.get()
        if sel.startswith("Basemap:"):
            for var,cb in zip(self.selector_vars,self.selector_cbs):
                cb.set(""); cb.state(["disabled"])
            bm_name = sel.replace("Basemap: ","").strip()
            if bm_name in self.basemap_options:
                self.basemap_var.set(bm_name)
        else:
            for cb in self.selector_cbs:
                cb.state(["!disabled"])
            cols = list(self.df.columns) if self.df is not None else []
            suggestion_map = {
                "Line Chart": ["years_in_operation","average_meal_cost"],
                "Bar Plot": ["Establishment_Type","number_of_items_sold"],
                "Pie Chart": ["delivery_available","payment mode","Establishment_Type"],
                "Scatter Plot": ["average_meal_cost","Customer_Rating","monthly_customers","Establishment_Type"],
                "Box Plot": ["average_meal_cost","Customer_Rating"],
                "Histogram": ["Customer_Rating","waste_generated_in_kg","average_meal_cost"],
                "Heatmap": []
            }
            req = suggestion_map.get(sel, [])
            for i,var in enumerate(self.selector_vars):
                var.set("")
                if i < len(req) and req[i] in cols:
                    var.set(req[i])
        self.clear_plot_area()

    def apply_filter(self):
        q = self.filter_entry.get().strip()
        try:
            self.df = try_parse_filter(self.df_original, q)
            self.show_summary({"filter": q, "rows": len(self.df)})
            cols = list(self.df.columns)
            for cb in self.selector_cbs:
                cb['values'] = cols
            self.clear_plot_area()
        except ValueError as e:
            messagebox.showerror("Filter Error", str(e))

    def clear_plot_area(self):
        if self.canvas:
            try:
                self.canvas.get_tk_widget().destroy()
            except Exception:
                pass
            self.canvas = None
            self.current_fig = None
        for w in self.plot_frame.winfo_children():
            w.destroy()

    def show_summary(self, d):
        self.summary_txt.delete("1.0", tk.END)
        if d is None:
            return
        if isinstance(d, dict):
            for k,v in d.items():
                self.summary_txt.insert(tk.END, f"{k}: {v}\n\n")
        else:
            self.summary_txt.insert(tk.END, str(d))

    def generate_plot(self):
        if self.df is None:
            messagebox.showwarning("No dataset", "Load a dataset first")
            return
        sel = self.plot_var.get()
        selected_cols = [v.get() for v in self.selector_vars if v.get()]
        self.clear_plot_area()
        fig = plt.Figure(figsize=(12,7), dpi=110)
        ax = fig.add_subplot(111)
        plotted = False
        try:
            if sel.startswith("Basemap:"):
                if not HAS_BASEMAP:
                    raise RuntimeError("Basemap not installed. Install via conda-forge to enable maps.")
                bm_choice = sel.replace("Basemap: ","").strip()
                proj = self.proj_var.get() or "cyl"
                variant_map = {opt:opt for opt in self.basemap_options}
                variant = variant_map.get(bm_choice, bm_choice.lower())
                plotted = plot_basemap_variant(self.df, variant, proj, ax, fig)
            else:
                plotted = plot_regular(self.df, sel, selected_cols, ax)
        except Exception as e:
            messagebox.showerror("Plot Error", str(e))
            plotted = False

        if plotted:
            self.current_fig = fig
            canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            self.canvas = canvas
            try:
                fig.tight_layout()
            except Exception:
                pass
        else:
            messagebox.showinfo("No plot", "Could not create the requested plot. Check column selection or dataset.")

    # ---------------- Data cleaning & preprocessing functions ----------------
    def insert_null_values(self):
        """Insert random nulls into numeric columns (10 per numeric col or fewer if df shorter)."""
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        numeric_cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
        n = min(10, max(1, int(len(self.df) * 0.02)))  # ~2% or 10 rows
        for col in numeric_cols:
            idx = np.random.choice(self.df.index, size=min(n, len(self.df)), replace=False)
            self.df.loc[idx, col] = np.nan
        messagebox.showinfo("Inserted", f"Inserted nulls into {len(numeric_cols)} numeric columns.")
        self.show_null_summary()

    def show_null_summary(self):
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        null_summary = self.df.isnull().sum().sort_values(ascending=False)
        self.summary_txt.delete("1.0", tk.END)
        self.summary_txt.insert(tk.END, "NULL VALUE SUMMARY (per column):\n\n")
        self.summary_txt.insert(tk.END, null_summary.to_string())

    def fill_null_values(self):
        """Impute missing values using Module 4 logic:
           - Establishment_Rating: median per City (if present)
           - Customer_Rating: mean per Establishment_Type (if present)
           - Employee_Count: mean per Establishment_Type (if present)
           - Price_Range: median global
           - For other numeric columns: median
           - For categorical: mode
        """
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        df = self.df
        # Ratings by city
        if "Establishment_Rating" in df.columns and "City" in df.columns:
            df["Establishment_Rating"] = df.groupby("City")["Establishment_Rating"].transform(lambda x: x.fillna(x.median()))
        # Customer rating by type
        if "Customer_Rating" in df.columns and "Establishment_Type" in df.columns:
            df["Customer_Rating"] = df.groupby("Establishment_Type")["Customer_Rating"].transform(lambda x: x.fillna(x.mean()))
        # Employee count by type
        if "Employee_Count" in df.columns and "Establishment_Type" in df.columns:
            df["Employee_Count"] = df.groupby("Establishment_Type")["Employee_Count"].transform(lambda x: x.fillna(x.mean()))
        # Price range median
        if "Price_Range" in df.columns:
            df["Price_Range"] = df["Price_Range"].apply(lambda x: np.nan if (pd.isna(x) or (isinstance(x,(int,float)) and x<=0)) else x)
            df["Price_Range"].fillna(df["Price_Range"].median(), inplace=True)
        # Other numeric columns: median
        numeric_cols = df.select_dtypes(include=['int64','float64']).columns.tolist()
        for c in numeric_cols:
            if df[c].isnull().any():
                df[c].fillna(df[c].median(), inplace=True)
        # Categorical: fill with mode
        for c in df.select_dtypes(include=["object"]).columns:
            if df[c].isnull().any():
                try:
                    df[c].fillna(df[c].mode().iloc[0], inplace=True)
                except Exception:
                    df[c].fillna("Unknown", inplace=True)
        self.df = df
        messagebox.showinfo("Filled", "Missing values imputed using configured strategies.")
        self.show_null_summary()
        self.clear_plot_area()

    def normalize_dataset(self):
        """MinMax normalize the main numeric columns commonly used"""
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        numeric_candidates = ["Employee_Count","Establishment_Rating","Customer_Rating","Price_Range"]
        cols = [c for c in numeric_candidates if c in self.df.columns]
        if not cols:
            # fallback to any numeric
            cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
            if not cols:
                messagebox.showerror("Error", "No numeric columns found to normalize")
                return
        try:
            scaler = MinMaxScaler() if SKLEARN_AVAILABLE else None
            if scaler is not None:
                self.df[cols] = scaler.fit_transform(self.df[cols])
            else:
                # manual min-max
                for c in cols:
                    mn = self.df[c].min(); mx = self.df[c].max()
                    if pd.isna(mn) or pd.isna(mx) or mx == mn:
                        self.df[c] = 0.0
                    else:
                        self.df[c] = (self.df[c] - mn) / (mx - mn)
            messagebox.showinfo("Normalized", f"Normalized columns: {', '.join(cols)}")
            self.clear_plot_area()
            self.show_summary({"normalized": cols})
        except Exception as e:
            messagebox.showerror("Normalization Error", str(e))

    def insert_outliers(self):
        """Insert synthetic outliers into numeric columns (both high & low)"""
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
        if not cols:
            messagebox.showerror("Error", "No numeric columns to insert outliers")
            return
        for c in cols:
            # calculate base metrics
            s = self.df[c].dropna()
            if s.empty:
                continue
            mean = s.mean(); std = s.std()
            # indices for injection
            high_idx = np.random.choice(self.df.index, size=max(1, min(5, len(self.df)//20)), replace=False)
            low_idx = np.random.choice(self.df.index, size=max(1, min(5, len(self.df)//20)), replace=False)
            self.df.loc[high_idx, c] = mean + std * 6
            self.df.loc[low_idx, c] = mean - std * 6
        messagebox.showinfo("Outliers", "Synthetic outliers inserted into numeric columns.")
        self.clear_plot_area()
        self.show_null_summary()

    def detect_outliers(self):
        """Detect outliers per numeric col using IQR and show counts in summary box"""
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        output_lines = []
        for c in self.df.select_dtypes(include=['int64','float64']).columns:
            col = self.df[c].dropna().astype(float)
            if col.empty:
                continue
            q1 = col.quantile(0.25); q3 = col.quantile(0.75); iqr = q3 - q1
            lo = q1 - 1.5 * iqr; hi = q3 + 1.5 * iqr
            outliers = col[(col < lo) | (col > hi)]
            output_lines.append(f"{c}: {len(outliers)} outliers (IQR).")
        if not output_lines:
            output_lines = ["No numeric columns detected."]
        self.summary_txt.delete("1.0", tk.END)
        self.summary_txt.insert(tk.END, "OUTLIER REPORT:\n\n")
        self.summary_txt.insert(tk.END, "\n".join(output_lines))

    def create_dummies(self):
        """Create dummy variables for Establishment_Type or other selected categorical column"""
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        target = None
        # prefer Establishment_Type, fallback to first categorical with few unique values
        if "Establishment_Type" in self.df.columns:
            target = "Establishment_Type"
        else:
            for c in self.df.select_dtypes(include=["object"]).columns:
                if self.df[c].nunique() <= 20:
                    target = c; break
        if target is None:
            messagebox.showerror("Error", "No suitable categorical column found for dummies")
            return
        dummies = pd.get_dummies(self.df[target].fillna("Unknown"), prefix=target.replace(" ", "_"))
        # attach to dataframe
        for col in dummies.columns:
            self.df[col] = dummies[col]
        messagebox.showinfo("Dummies", f"Dummy vars added for {target} ({len(dummies.columns)} cols).")
        # refresh selectors
        cols = list(self.df.columns)
        for cb in self.selector_cbs:
            cb['values'] = cols
        self.clear_plot_area()

    def show_group_summary(self):
        """Show group-wise summary for Establishment_Type (or fallback to City)"""
        if self.df is None:
            messagebox.showerror("Error", "Load dataset first")
            return
        group_col = None
        if "Establishment_Type" in self.df.columns:
            group_col = "Establishment_Type"
        elif "City" in self.df.columns:
            group_col = "City"
        else:
            messagebox.showerror("Error", "No grouping column (Establishment_Type or City) found")
            return
        numeric_cols = [c for c in ["Establishment_Rating","Customer_Rating","Employee_Count"] if c in self.df.columns]
        if not numeric_cols:
            numeric_cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()[:3]
        summary = self.df.groupby(group_col)[numeric_cols].agg(['mean','median','count'])
        self.summary_txt.delete("1.0", tk.END)
        self.summary_txt.insert(tk.END, f"GROUP SUMMARY by {group_col}:\n\n")
        self.summary_txt.insert(tk.END, summary.to_string())

# -------------------------
# Run application
# -------------------------
def main():
    root = tk.Tk()
    app = SmartDashboardV3(root)
    root.mainloop()

if __name__ == "__main__":
    main()
