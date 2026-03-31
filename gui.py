"""
smart_dashboard_cyberblue.py
Single-window dark dashboard (cyber-blue accent).
Integrates Module2 (summary), Module3 (food dataset plots) and Module5 (Basemap geoplots).
User loads files; app auto-detects dataset and exposes appropriate plots.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns

# Optional nicer ttk theme
try:
    import ttkbootstrap as tb
    from ttkbootstrap import Style
    USE_BOOTSTRAP = True
except Exception:
    USE_BOOTSTRAP = False

# Basemap import is optional and may fail if not installed
try:
    from mpl_toolkits.basemap import Basemap
    HAS_BASEMAP = True
except Exception:
    HAS_BASEMAP = False

# AutoViz optional
try:
    from autoviz.AutoViz_Class import AutoViz_Class
    HAS_AUTOVIZ = True
except Exception:
    HAS_AUTOVIZ = False

# Dark styling
plt.style.use("dark_background")
sns.set_style("darkgrid")

# Map filename to internal module hints
GOIBIO_FILENAME_KEY = "global-data-on-sustainable-energy (1)".lower()

def detect_module_from_df(df, filename):
    """Return 'module2','module3','module5' or 'unknown' based on filename/columns."""
    fn = (filename or "").lower()
    cols = set([c.lower() for c in (df.columns if isinstance(df, pd.DataFrame) else [])])

    if GOIBIO_FILENAME_KEY in fn or "renewable energy share in the total final energy consumption (%)".lower() in cols or "entity" in cols and "longitude" in cols:
        return "module5"
    if "diet" in fn or "diet" in cols:
        return "module2"
    # module3 uses many food dataset columns
    module3_signals = {"cuisine","hygiene_rating","average_meal_cost","customer rating","food type"}
    if any(s in cols for s in module3_signals) or "food dataset" in fn or "food" in fn:
        return "module3"
    return "unknown"

# ---------------- Module 3 plotting (wraps your notebook plots) ----------------
def plot_module3(df, key, params, ax):
    """
    key - string identifier for the chosen plot.
    Returns True if plotted, else False.
    """
    try:
        c = lambda col: col in df.columns
        if key == "avg_hygiene_by_cuisine":
            if not (c("cuisine") and c("hygiene_rating")): raise ValueError("Missing required cols")
            avg = df.groupby("cuisine")["hygiene_rating"].mean().sort_index()
            ax.plot(avg.index, avg.values, marker='o', linewidth=2)
            ax.set_xticklabels(avg.index, rotation=45, fontsize=9)
            ax.set_title("Average Hygiene Rating Across Cuisines")
            ax.set_ylabel("Hygiene Rating")
            return True

        if key == "avg_cost_vs_years":
            if not (c("years_in_operation") and c("average_meal_cost")): raise ValueError("Missing required cols")
            avg = df.groupby("years_in_operation")["average_meal_cost"].mean().sort_index()
            ax.plot(avg.index, avg.values, marker='o', linestyle='--')
            ax.set_title("Average Meal Cost vs Years in Operation")
            ax.set_xlabel("Years in Operation")
            return True

        if key == "items_sold_by_food_type":
            if not (c("food type") and c("number_of_items_sold")): raise ValueError("Missing required cols")
            s = df.groupby("food type")["number_of_items_sold"].sum().sort_values()
            s.plot(kind="bar", ax=ax)
            ax.set_ylabel("No. of Items Sold")
            ax.set_title("Items Sold by Food Type")
            return True

        if key == "rating_by_establishment":
            if not (c("establishment type") and c("customer rating")): raise ValueError("Missing required cols")
            s = df.groupby("establishment type")["customer rating"].mean().sort_values()
            s.plot(kind="bar", ax=ax)
            ax.set_ylabel("Customer Rating")
            ax.set_title("Average Customer Rating by Establishment")
            return True

        if key == "scatter_cost_vs_rating":
            if not (c("average_meal_cost") and c("customer rating")): raise ValueError("Missing required cols")
            ax.scatter(df["average_meal_cost"], df["customer rating"], alpha=0.8)
            ax.set_xlabel("Average Meal Cost"); ax.set_ylabel("Customer Rating")
            ax.set_title("Meal Cost vs Customer Rating")
            return True

        if key == "waste_vs_water":
            if not (c("waste_generated_in_kg") and c("daily_water_usage")): raise ValueError("Missing required cols")
            ax.scatter(df["waste_generated_in_kg"], df["daily_water_usage"], alpha=0.8)
            ax.set_xlabel("Waste Generated (kg)"); ax.set_ylabel("Daily Water Usage (L)")
            ax.set_title("Waste Generated vs Water Usage")
            return True

        if key == "bubble_cost_rating_by_monthly":
            if not all(x in df.columns for x in ("average_meal_cost","customer rating","monthly_customers")):
                raise ValueError("Missing required cols")
            sizes = (df["monthly_customers"].fillna(0)/10).clip(lower=5)
            ax.scatter(df["average_meal_cost"], df["customer rating"], s=sizes, alpha=0.6)
            ax.set_xlabel("Average Meal Cost"); ax.set_ylabel("Customer Rating")
            ax.set_title("Meal Cost vs Rating (Bubble = Monthly Customers)")
            return True

        if key == "payment_mode_pie":
            if not c("payment mode"): raise ValueError("Missing required cols")
            counts = df["payment mode"].fillna("Unknown").value_counts()
            ax.pie(counts, labels=counts.index, autopct="%1.1f%%", startangle=90)
            ax.set_title("Payment Mode Distribution")
            return True

        if key == "delivery_availability_pie":
            if not c("delivery_available"): raise ValueError("Missing required cols")
            counts = df["delivery_available"].fillna("Unknown").value_counts()
            ax.pie(counts, labels=counts.index, autopct="%1.1f%%")
            ax.set_title("Delivery Availability")
            return True

        if key == "customer_rating_hist":
            if not c("customer rating"): raise ValueError("Missing required cols")
            ax.hist(df["customer rating"].dropna(), bins=12)
            ax.set_title("Customer Rating Distribution")
            return True

        if key == "waste_hist":
            if not c("waste_generated_in_kg"): raise ValueError("Missing required cols")
            ax.hist(df["waste_generated_in_kg"].dropna(), bins=12)
            ax.set_title("Waste Generated Distribution")
            return True

        if key == "scatter_cost_rating_colored_by_cuisine":
            if not all(x in df.columns for x in ("average_meal_cost","customer rating","cuisine")):
                raise ValueError("Missing required cols")
            sns.scatterplot(x="average_meal_cost", y="customer rating", hue="cuisine", data=df, ax=ax, palette="tab10")
            ax.set_title("Meal Cost vs Customer Rating by Cuisine")
            return True

        if key == "cumsum_waste_water_items_area":
            needed = ["waste_generated_in_kg","daily_water_usage","number_of_items_sold"]
            if not all(x in df.columns for x in needed): raise ValueError("Missing required cols")
            csum = df[needed].cumsum()
            csum.plot.area(ax=ax, alpha=0.6)
            ax.set_title("Cumulative Sum: Waste, Water, Items Sold")
            return True

        if key == "kde_customer_rating":
            if not c("customer rating"): raise ValueError("Missing required cols")
            sns.kdeplot(df["customer rating"].dropna(), fill=True, ax=ax)
            ax.set_title("Density of Customer Ratings")
            return True

        if key == "contour_cost_vs_rating":
            if not all(x in df.columns for x in ("average_meal_cost","customer rating")): raise ValueError("Missing required cols")
            sns.kdeplot(x=df["average_meal_cost"].dropna(), y=df["customer rating"].dropna(), cmap="mako", fill=True, thresh=0.05, ax=ax)
            ax.set_title("Contour: Meal Cost vs Rating")
            return True

        # fallback
        return False

    except Exception:
        raise

# ---------------- Module 2 summary computations ----------------
def compute_module2_summary(df):
    res = {}
    d = df.copy()
    if "payment mode" in d.columns:
        d = d.drop(columns=["payment mode"], errors='ignore')
    if "hygiene_rating" in d.columns and "food safety rating" in d.columns:
        d["overall safety"] = (d["hygiene_rating"] + d["food safety rating"])/2
        res["overall_safety_created"] = True
        res["overall_safety_sample"] = d["overall safety"].dropna().head().to_dict()
    else:
        res["overall_safety_created"] = False
    if "customer rating" in d.columns:
        res["mean_customer_rating"] = float(d["customer rating"].mean())
    if "hygiene_rating" in d.columns and "food safety rating" in d.columns:
        res["covariance_matrix"] = d[["hygiene_rating","food safety rating"]].cov().to_dict()
    if "Waste Generated (kg)" in d.columns:
        res["min_waste"] = float(d["Waste Generated (kg)"].min())
        res["max_waste"] = float(d["Waste Generated (kg)"].max())
    if "average_meal_cost" in d.columns:
        res["mean_meal_cost"] = float(d["average_meal_cost"].mean())
    return res

# ---------------- Module5 (Basemap) plotting functions ----------------
def plot_module5_basemap_scatter(df, which, projection, ax, fig):
    """
    which: option key for different basemap plots (e.g., 'points','renewable_share','top_co2', etc.)
    projection: tuple (proj_name, kwargs)
    ax: matplotlib axis to draw on (Basemap will use fig and ax)
    """
    if not HAS_BASEMAP:
        raise RuntimeError("Basemap not installed in this environment.")
    proj_name, proj_kwargs = projection
    # create Basemap on the given axis / figure
    # Basemap can accept ax parameter in modern mpl-basemap
    m = Basemap(projection=proj_name, **proj_kwargs, ax=ax)
    m.drawcoastlines(); m.drawcountries()
    # ensure longitude and latitude columns exist
    lon_col = next((c for c in df.columns if "lon" in c.lower()), None)
    lat_col = next((c for c in df.columns if "lat" in c.lower()), None)
    if lon_col is None or lat_col is None:
        raise ValueError("Dataset missing Longitude/Latitude columns")
    lons = df[lon_col].values
    lats = df[lat_col].values

    if which == "points":
        x, y = m(lons, lats)
        m.scatter(x, y, s=18, c='cyan', marker='o', alpha=0.7, edgecolor='k')
        ax.set_title("Entity Locations on World Map")
        return True

    if which == "renewable_share":
        val_col = [c for c in df.columns if "renewable energy share" in c.lower()]
        if not val_col:
            raise ValueError("Renewable energy share column not found")
        cvals = df[val_col[0]].values
        x,y = m(lons, lats)
        sc = m.scatter(x, y, s=30, c=cvals, cmap='Greens', alpha=0.75, edgecolor='k')
        fig.colorbar(sc, ax=ax, orientation='vertical', pad=0.02, label='Renewable Energy Share (%)')
        ax.set_title("Global Renewable Energy Share")
        return True

    if which == "top_co2":
        co2_col = next((c for c in df.columns if "co2" in c.lower()), None)
        if co2_col is None:
            raise ValueError("CO2 emissions column not found")
        top10 = df.groupby('Entity')[co2_col].max().nlargest(10).reset_index()
        merged = top10.merge(df[['Entity', lon_col, lat_col]], on='Entity', how='left')
        x,y = m(merged[lon_col].values, merged[lat_col].values)
        m.scatter(x, y, s=90, c='r', label='Top CO2 Emitters', edgecolor='k')
        ax.legend()
        ax.set_title("Top 10 CO₂ Emitting Countries")
        return True

    if which == "bubble_renewable_ortho":
        val_col = [c for c in df.columns if "renewable energy share" in c.lower()]
        cap_col = [c for c in df.columns if "renewable-electricity-generating-capacity-per-capita".lower() in c.lower()]
        if not val_col:
            raise ValueError("Renewable energy share column not found")
        # different projection: orthographic centered
        x,y = m(lons, lats)
        size = (df[val_col[0]].fillna(0).values * 8).clip(max=500)
        sc = m.scatter(x, y, s=size, c=df[val_col[0]].values, cmap='Greens', alpha=0.7, edgecolor='k')
        fig.colorbar(sc, ax=ax, orientation='vertical', pad=0.02, label='Renewable Share (%)')
        ax.set_title("Renewable Energy Share (Orthographic)")
        return True

    if which == "low_access":
        key = next((c for c in df.columns if "access to electricity" in c.lower()), None)
        if key is None: raise ValueError("Access to electricity column not found")
        low = df[df[key] < 50]
        x,y = m(low[lon_col].values, low[lat_col].values)
        m.scatter(x, y, s=50, c='orange', edgecolor='k')
        ax.set_title("Countries with Access to Electricity < 50%")
        return True

    # default fallback
    return False

# ---------------- GUI ----------------
class CyberBlueDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Dashboard — Cyber Blue Dark")
        self.root.geometry("1200x780")
        # style
        if USE_BOOTSTRAP:
            Style(theme="darkly").master = root
        else:
            style = ttk.Style()
            try:
                style.theme_use("clam")
            except Exception:
                pass

        # Top control frame
        top = ttk.Frame(root)
        top.pack(side="top", fill="x", padx=12, pady=8)

        # Load dataset button + label
        self.load_btn = ttk.Button(top, text="Load Dataset", command=self.load_dataset)
        self.load_btn.pack(side="left", padx=(2,8))

        self.file_label = ttk.Label(top, text="No file loaded", width=60)
        self.file_label.pack(side="left", padx=6)

        # Plot type dropdown
        ttk.Label(top, text="Plot Type:").pack(side="left", padx=(10,4))
        self.plot_var = tk.StringVar()
        self.plot_combo = ttk.Combobox(top, textvariable=self.plot_var, state="readonly", width=45)
        self.plot_combo.pack(side="left")
        self.plot_combo.bind("<<ComboboxSelected>>", lambda e: self.on_plot_change())

        # Dynamic column selectors
        self.col_frame = ttk.Frame(root)
        self.col_frame.pack(side="top", fill="x", padx=12, pady=6)
        self.col_vars = []

        # Buttons row
        btns = ttk.Frame(root)
        btns.pack(side="top", fill="x", padx=12, pady=6)
        self.draw_btn = ttk.Button(btns, text="Generate Plot", command=self.generate_plot)
        self.draw_btn.pack(side="left", padx=4)
        if HAS_AUTOVIZ:
            self.av_btn = ttk.Button(btns, text="AutoViz Report", command=self.run_autoviz)
        else:
            self.av_btn = ttk.Button(btns, text="AutoViz (not installed)", command=lambda: messagebox.showinfo("AutoViz", "AutoViz not installed."))
        self.av_btn.pack(side="left", padx=4)

        # Summary panel
        right = ttk.LabelFrame(root, text="Summary", width=380)
        right.pack(side="right", fill="y", padx=12, pady=8)
        self.summary_text = tk.Text(right, width=45, height=18, bg="#0e0e14", fg="#bfe9ff")
        self.summary_text.pack(padx=6, pady=6)

        # Plot area
        self.plot_area = ttk.Frame(root)
        self.plot_area.pack(side="left", fill="both", expand=True, padx=12, pady=8)

        # internal state
        self.current_df = None
        self.current_file = None
        self.current_module = None

        # allowed plots mapping (labels)
        self.plot_map = {
            "module3": [
                ("avg_hygiene_by_cuisine","Average Hygiene by Cuisine"),
                ("avg_cost_vs_years","Average Meal Cost vs Years"),
                ("items_sold_by_food_type","Items Sold by Food Type (bar)"),
                ("rating_by_establishment","Average Customer Rating by Establishment"),
                ("scatter_cost_vs_rating","Meal Cost vs Customer Rating (scatter)"),
                ("waste_vs_water","Waste vs Water (scatter)"),
                ("bubble_cost_rating_by_monthly","Bubble: Cost vs Rating (Monthly)"),
                ("payment_mode_pie","Payment Mode Distribution (pie)"),
                ("delivery_availability_pie","Delivery Availability (pie)"),
                ("customer_rating_hist","Customer Rating Histogram"),
                ("waste_hist","Waste Generated Histogram"),
                ("scatter_cost_rating_colored_by_cuisine","Scatter by Cuisine (hue)"),
                ("cumsum_waste_water_items_area","Cumsum Area: Waste/Water/Items"),
                ("kde_customer_rating","KDE: Customer Rating"),
                ("contour_cost_vs_rating","Contour: Cost vs Rating")
            ],
            "module2": [
                ("customer_rating_hist","Customer Rating Histogram"),
                ("mean_meal_cost_text","Mean Meal Cost (text)"),
                ("overall_safety_hist","Overall Safety Histogram")
            ],
            "module5": [
                ("points","Map: Entity Points"),
                ("renewable_share","Map: Renewable Energy Share"),
                ("top_co2","Map: Top 10 CO2 Emitters"),
                ("bubble_renewable_ortho","Map: Renewable (Orthographic)"),
                ("low_access","Map: Low Electricity Access")
            ],
            "unknown": [
                ("generic_hist","Generic Histogram"),
                ("corr_heatmap","Correlation Heatmap")
            ]
        }

    # ---------- UI Actions ----------
    def load_dataset(self):
        path = filedialog.askopenfilename(title="Select dataset", filetypes=[("CSV/Excel","*.csv *.xlsx *.xls"),("All","*.*")])
        if not path:
            return
        try:
            if path.lower().endswith((".xls",".xlsx")):
                df = pd.read_excel(path)
            else:
                df = pd.read_csv(path)
        except Exception as e:
            messagebox.showerror("Load error", f"Could not load file:\n{e}")
            return
        self.current_df = df
        self.current_file = os.path.basename(path)
        self.file_label.config(text=self.current_file)
        self.current_module = detect_module_from_df(df, self.current_file)
        # populate plot choices
        choices = self.plot_map.get(self.current_module, self.plot_map["unknown"])
        labels = [lbl for key,lbl in choices]
        self.plot_combo['values'] = labels
        if labels:
            self.plot_combo.current(0)
        # compute summary and show
        summary = compute_module2_summary(df)
        self.show_summary(summary)
        self.on_plot_change()

    def show_summary(self, d):
        self.summary_text.delete("1.0","end")
        if not d:
            self.summary_text.insert("end", "No summary available.")
            return
        for k,v in d.items():
            self.summary_text.insert("end", f"{k}:\n{v}\n\n")

    def on_plot_change(self):
        # update dynamic column selectors based on selection
        for w in self.col_frame.winfo_children():
            w.destroy()
        self.col_vars = []
        sel_label = self.plot_var.get()
        # mapping label to required fields (best-effort)
        label_to_req = {
            "Average Hygiene by Cuisine":["cuisine","hygiene_rating"],
            "Average Meal Cost vs Years":["years_in_operation","average_meal_cost"],
            "Items Sold by Food Type (bar)":["food type","number_of_items_sold"],
            "Average Customer Rating by Establishment":["establishment type","customer rating"],
            "Meal Cost vs Customer Rating (scatter)":["average_meal_cost","customer rating"],
            "Waste vs Water (scatter)":["waste_generated_in_kg","daily_water_usage"],
            "Bubble: Cost vs Rating (Monthly)":["average_meal_cost","customer rating","monthly_customers"],
            "Payment Mode Distribution (pie)":["payment mode"],
            "Delivery Availability (pie)":["delivery_available"],
            "Customer Rating Histogram":["customer rating"],
            "Waste Generated Histogram":["waste_generated_in_kg"],
            "Scatter by Cuisine (hue)":["average_meal_cost","customer rating","cuisine"],
            "Cumsum Area: Waste/Water/Items":["waste_generated_in_kg","daily_water_usage","number_of_items_sold"],
            "KDE: Customer Rating":["customer rating"],
            "Contour: Cost vs Rating":["average_meal_cost","customer rating"],
            # module5 generic (no selectors required)
            "Map: Entity Points":[],
            "Map: Renewable Energy Share":[],
            "Map: Top 10 CO2 Emitters":[],
            "Map: Renewable (Orthographic)":[],
            "Map: Low Electricity Access":[],
        }
        req = label_to_req.get(sel_label, [])
        cols = list(self.current_df.columns) if self.current_df is not None else []
        if req:
            for i,rc in enumerate(req):
                ttk.Label(self.col_frame, text=f"{rc}:").grid(row=0, column=2*i, padx=4, sticky="w")
                var = tk.StringVar()
                cb = ttk.Combobox(self.col_frame, textvariable=var, values=cols, width=28, state="readonly")
                if rc in cols:
                    var.set(rc)
                cb.grid(row=0, column=2*i+1, padx=4)
                self.col_vars.append(var)
        else:
            # no specific required columns: give optional selectors to let user explore
            ttk.Label(self.col_frame, text="Col 1:").grid(row=0, column=0, padx=4)
            v1 = tk.StringVar(); ttk.Combobox(self.col_frame, textvariable=v1, values=cols, width=30, state="readonly").grid(row=0,column=1,padx=4)
            ttk.Label(self.col_frame, text="Col 2:").grid(row=0, column=2, padx=4)
            v2 = tk.StringVar(); ttk.Combobox(self.col_frame, textvariable=v2, values=cols, width=30, state="readonly").grid(row=0,column=3,padx=4)
            self.col_vars = [v1,v2]

    def clear_plot_area(self):
        for w in self.plot_area.winfo_children():
            w.destroy()

    def generate_plot(self):
        if self.current_df is None:
            messagebox.showwarning("No dataset", "Please load a dataset first.")
            return
        sel_label = self.plot_var.get()
        choices = self.plot_map.get(self.current_module, self.plot_map["unknown"])
        key = None
        for k,lbl in choices:
            if lbl == sel_label:
                key = k; break
        if key is None:
            # try unknown mapping
            for k,lbl in self.plot_map["unknown"]:
                if lbl == sel_label:
                    key = k; break
        params = [v.get() for v in self.col_vars]
        self.clear_plot_area()

        # create figure
        fig = plt.Figure(figsize=(10,6), dpi=110)
        ax = fig.add_subplot(111)

        plotted = False
        try:
            if self.current_module == "module3":
                plotted = plot_module3(self.current_df, key, params, ax)
                if not plotted:
                    # handle faceted plots or fallbacks
                    if key == "cumsum_waste_water_items_area":
                        plotted = True  # handled previously in module3
                    else:
                        # generic fallback to first numeric histogram
                        nums = self.current_df.select_dtypes(include=np.number).columns.tolist()
                        if nums:
                            ax.hist(self.current_df[nums[0]].dropna(), bins=12)
                            ax.set_title(f"Histogram: {nums[0]}")
                            plotted = True
            elif self.current_module == "module2":
                # module2 mainly summary; provide simple plots
                if key == "customer_rating_hist":
                    if "customer rating" in self.current_df.columns:
                        ax.hist(self.current_df["customer rating"].dropna(), bins=12)
                        ax.set_title("Customer Rating Distribution")
                        plotted = True
                elif key == "mean_meal_cost_text":
                    mean_cost = self.current_df["average_meal_cost"].mean() if "average_meal_cost" in self.current_df.columns else None
                    ax.axis("off")
                    ax.text(0.5,0.5, f"Mean meal cost: {mean_cost:.2f}" if mean_cost is not None else "average_meal_cost missing", ha="center", va="center", fontsize=16)
                    plotted = True
                elif key == "overall_safety_hist":
                    if "overall safety" not in self.current_df.columns and "hygiene_rating" in self.current_df.columns and "food safety rating" in self.current_df.columns:
                        self.current_df["overall safety"] = (self.current_df["hygiene_rating"] + self.current_df["food safety rating"]) / 2
                    if "overall safety" in self.current_df.columns:
                        ax.hist(self.current_df["overall safety"].dropna(), bins=12)
                        ax.set_title("Overall Safety Distribution")
                        plotted = True
            elif self.current_module == "module5":
                # module5 Basemap options
                if not HAS_BASEMAP:
                    raise RuntimeError("Basemap is not installed; cannot produce map plots.")
                # choose projection/kwargs per map key
                if key == "points":
                    # cylindrical
                    plotted = plot_module5_basemap_scatter(self.current_df, "points", ("cyl", {"resolution":'c'}), ax, fig)
                elif key == "renewable_share":
                    plotted = plot_module5_basemap_scatter(self.current_df, "renewable_share", ("cyl", {"resolution":'c'}), ax, fig)
                elif key == "top_co2":
                    plotted = plot_module5_basemap_scatter(self.current_df, "top_co2", ("cyl", {"resolution":'c'}), ax, fig)
                elif key == "bubble_renewable_ortho":
                    plotted = plot_module5_basemap_scatter(self.current_df, "bubble_renewable_ortho", ("ortho", {"lon_0":0, "lat_0":20}), ax, fig)
                elif key == "low_access":
                    plotted = plot_module5_basemap_scatter(self.current_df, "low_access", ("cyl", {"resolution":'c'}), ax, fig)
                else:
                    plotted = False
            else:
                # unknown dataset fallback
                if key == "corr_heatmap":
                    corr = self.current_df.corr()
                    sns.heatmap(corr, ax=ax, annot=True, cmap="coolwarm")
                    ax.set_title("Correlation Heatmap")
                    plotted = True
                else:
                    nums = self.current_df.select_dtypes(include=np.number).columns.tolist()
                    if nums:
                        ax.hist(self.current_df[nums[0]].dropna(), bins=12)
                        ax.set_title(f"Histogram: {nums[0]}")
                        plotted = True

        except Exception as e:
            messagebox.showerror("Plot error", str(e))
            plotted = False

        if plotted:
            canvas = FigureCanvasTkAgg(fig, master=self.plot_area)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            # nice tight layout
            try:
                fig.tight_layout()
            except Exception:
                pass
        else:
            messagebox.showinfo("No plot", "Could not create the requested plot (check summary/errors).")

    def run_autoviz(self):
        if not HAS_AUTOVIZ:
            messagebox.showinfo("AutoViz", "AutoViz not installed.")
            return
        if self.current_df is None:
            messagebox.showwarning("No dataset", "Load dataset first.")
            return
        try:
            AV = AutoViz_Class()
            AV.AutoViz("", dfte=self.current_df, chart_format="html", save_plot_dir="autoviz_output", verbose=0)
            messagebox.showinfo("AutoViz", "AutoViz report generated in ./autoviz_output (if supported).")
        except Exception as e:
            messagebox.showerror("AutoViz error", str(e))

# ---------------- Run ----------------
def main():
    root = tk.Tk()
    app = CyberBlueDashboard(root)
    root.mainloop()

if __name__ == "__main__":
    main()
