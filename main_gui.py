"""
smart_data_dashboard_v4.py
Enhanced Smart Data Visualizer (final requested changes)
- Left panel: only buttons (scrollable)
- Summary display placed inside plot frame (hidden when plotting, restored when cleared)
- Normalization & Outlier removal: popup Toplevel windows (Option A)
- Uses fallback dataset: /mnt/data/food dataset.xlsx
"""
import os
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

# sklearn optional
try:
    from sklearn.impute import KNNImputer
    from sklearn.preprocessing import MinMaxScaler, StandardScaler, RobustScaler, MaxAbsScaler
    SKLEARN_AVAILABLE = True
except Exception:
    SKLEARN_AVAILABLE = False

plt.style.use("dark_background")
sns.set_style("darkgrid")

# Use this local uploaded path as fallback (developer: use this path as URL when needed)
FALLBACK_DATA_PATH = "/mnt/data/food dataset.xlsx"

# ---------------- Utility & helpers ----------------
def try_parse_filter(df, q):
    if not q or not q.strip():
        return df.copy()
    try:
        return df.query(q)
    except Exception as e:
        raise ValueError(f"Filter error: {e}")

def detect_outliers_iqr(series):
    s = series.dropna().astype(float)
    if s.empty: return pd.Series(dtype=float)
    q1 = s.quantile(0.25); q3 = s.quantile(0.75); iqr = q3 - q1
    lo = q1 - 1.5 * iqr; hi = q3 + 1.5 * iqr
    return series[(series < lo) | (series > hi)]

def detect_outliers_zscore(series, thresh=3.0):
    s = series.dropna().astype(float)
    if s.empty: return pd.Series(dtype=float)
    z = (s - s.mean()) / (s.std(ddof=0) if s.std(ddof=0)!=0 else 1)
    return series[(z.abs() > thresh)]

def plot_regular(df, plot_type, cols, ax):
    """Simplified regular plots (Line, Bar, Pie, Scatter, Box, Hist, Heatmap)."""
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
        if len(cols) < 2: raise ValueError("Bar plot requires Category and Value columns")
        cat, val = cols[0], cols[1]
        s = df.groupby(cat)[val].sum().sort_values()
        s.plot(kind="bar", ax=ax)
        ax.set_title(f"{val} by {cat}")
        return True
    if plot_type == "Pie Chart":
        if len(cols) < 1: raise ValueError("Pie chart requires one categorical column")
        col = cols[0]
        counts = df[col].fillna("Unknown").value_counts()
        ax.pie(counts, labels=counts.index, autopct="%1.1f%%", startangle=90)
        ax.set_title(f"Distribution of {col}")
        return True
    if plot_type == "Scatter Plot":
        if len(cols) < 2: raise ValueError("Scatter requires X and Y numeric columns")
        xcol, ycol = cols[0], cols[1]
        ax.scatter(df[xcol], df[ycol], alpha=0.8)
        ax.set_xlabel(xcol); ax.set_ylabel(ycol)
        ax.set_title(f"{ycol} vs {xcol}")
        return True
    if plot_type == "Box Plot":
        if len(cols) < 1: raise ValueError("Box plot needs a numeric column")
        col = cols[0]
        sns.boxplot(y=df[col].dropna(), ax=ax)
        ax.set_title(f"Boxplot: {col}")
        return True
    if plot_type == "Histogram":
        if len(cols) < 1:
            nums = df.select_dtypes(include=np.number).columns.tolist()
            if not nums: raise ValueError("No numeric columns")
            col = nums[0]
        else:
            col = cols[0]
        ax.hist(df[col].dropna(), bins=12)
        ax.set_title(f"Histogram: {col}")
        return True
    if plot_type == "Heatmap":
        corr = df.select_dtypes(include=np.number).corr()
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", ax=ax)
        ax.set_title("Correlation Heatmap")
        return True
    return False

# ---------------- GUI Class (final) ----------------
class SmartDashboardV4:
    def __init__(self, root):
        self.root = root
        root.title("Smart Data Visualizer — Cyber Blue (v4)")
        try: root.state('zoomed')
        except Exception: root.attributes('-fullscreen', True)
        style = ttk.Style()
        try: style.theme_use('clam')
        except: pass

        # Top bar
        top = ttk.Frame(root)
        top.pack(side="top", fill="x", padx=10, pady=6)
        ttk.Label(top, text="Smart Data Visualizer", font=("Segoe UI", 16, "bold")).pack(side="left", padx=(6,12))
        ttk.Button(top, text="Load Dataset", command=self.load_dataset).pack(side="left", padx=6)
        self.filename_lbl = ttk.Label(top, text="No file loaded", width=60)
        self.filename_lbl.pack(side="left", padx=6)
        ttk.Label(top, text="Plot Type:").pack(side="left", padx=(12,4))
        self.plot_var = tk.StringVar()
        self.plot_cb = ttk.Combobox(top, textvariable=self.plot_var, state="readonly", width=40)
        self.plot_cb.pack(side="left", padx=6)
        self.plot_cb.bind("<<ComboboxSelected>>", lambda e: self.on_plot_change())
        ttk.Button(top, text="Generate Plot", command=self.generate_plot).pack(side="right", padx=6)
        ttk.Button(top, text="Clear Plot", command=lambda: self.clear_plot_area(restore_summary=True)).pack(side="right", padx=6)

        # Main: left controls (scrollable) + right plot area (summary lives here)
        main = ttk.Frame(root)
        main.pack(fill="both", expand=True, padx=10, pady=8)

        # Scrollable left panel
        left_container = ttk.Frame(main, width=360)
        left_container.pack(side="left", fill="y", padx=(0,10))
        left_container.pack_propagate(False)
        canvas = tk.Canvas(left_container, bg="#071018", highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_container, orient="vertical", command=canvas.yview)
        self.left_inner = ttk.Frame(canvas)
        self.left_inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=self.left_inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        # Column selectors (kept)
        ttk.Label(self.left_inner, text="Column Selection", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(6,4))
        self.selector_frame = ttk.Frame(self.left_inner)
        self.selector_frame.pack(fill="x", pady=4)
        self.selector_vars = []; self.selector_cbs = []
        for i in range(4):
            frm = ttk.Frame(self.selector_frame); frm.grid(row=i, column=0, sticky="w", pady=2)
            ttk.Label(frm, text=f"Col {i+1}:").pack(side="left", padx=(0,6))
            var = tk.StringVar()
            cb = ttk.Combobox(frm, textvariable=var, values=[], width=28, state="readonly")
            cb.pack(side="left")
            self.selector_vars.append(var); self.selector_cbs.append(cb)

        # Filter entry
        ttk.Label(self.left_inner, text="Filter (pandas query):").pack(anchor="w", padx=6, pady=(10,2))
        self.filter_entry = ttk.Entry(self.left_inner, width=36)
        self.filter_entry.pack(padx=6, pady=2)
        ttk.Button(self.left_inner, text="Apply Filter", command=self.apply_filter).pack(padx=6, pady=6)

        # --- LEFT: Data Cleaning & Preprocessing (buttons only) ---
        ttk.Label(self.left_inner, text="Data Cleaning & Preprocessing", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=6, pady=(8,2))
        btn_frame = ttk.Frame(self.left_inner); btn_frame.pack(fill="x", padx=6, pady=(2,8))

        # Buttons (no dropdowns here — they open popups)
        ttk.Button(btn_frame, text="Insert Null Values", command=self.insert_null_values).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Show Null Summary", command=self.show_null_summary).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Fill Null Values", command=self.fill_null_values).grid(row=1, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Normalize Dataset (popup)", command=self.open_normalize_popup).grid(row=1, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Insert Outliers", command=self.insert_outliers).grid(row=2, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Detect Outliers", command=self.detect_outliers).grid(row=2, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Remove Outliers (popup)", command=self.open_remove_outliers_popup).grid(row=3, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Create Dummies", command=self.create_dummies).grid(row=3, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Group & Summary Stats", command=self.show_group_summary).grid(row=4, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(btn_frame, text="Full Summary Statistics", command=self.show_full_summary).grid(row=4, column=1, sticky="ew", padx=3, pady=3)

        # Right: plot_frame (summary shown here by default)
        self.plot_frame = ttk.Frame(main)
        self.plot_frame.pack(side="right", fill="both", expand=True)

        # internal state
        self.df_original = None; self.df = None; self.filename = None
        self.plot_types = ["Line Chart","Bar Plot","Pie Chart","Scatter Plot","Box Plot","Histogram","Heatmap"]
        self.plot_cb['values'] = self.plot_types
        if self.plot_types: self.plot_cb.set(self.plot_types[0])
        self.canvas = None; self.current_fig = None

        # if fallback dataset exists, show a note in left area
        if os.path.exists(FALLBACK_DATA_PATH):
            ttk.Label(self.left_inner, text=f"Fallback dataset available: {FALLBACK_DATA_PATH}", foreground="cyan", wraplength=300).pack(anchor="w", padx=6, pady=(4,8))

    # ------------------ UI actions ------------------
    def load_dataset(self):
        path = filedialog.askopenfilename(title="Select dataset", filetypes=[("CSV/Excel","*.csv *.xlsx *.xls"),("All","*.*")])
        if not path:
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
            messagebox.showerror("Load Error", f"Cannot load file:\n{e}"); return
        self.df_original = df.copy(); self.df = df.copy(); self.filename = os.path.basename(path)
        self.filename_lbl.config(text=self.filename)
        cols = list(self.df.columns)
        for cb in self.selector_cbs: cb['values'] = cols; cb.set("")
        # show full summary in plot area
        self.show_full_summary()

    def apply_filter(self):
        q = self.filter_entry.get().strip()
        try:
            self.df = try_parse_filter(self.df_original, q)
            # update selectors
            cols = list(self.df.columns)
            for cb in self.selector_cbs: cb['values'] = cols
            self.show_full_summary()
        except ValueError as e:
            messagebox.showerror("Filter Error", str(e))

    def clear_plot_area(self, restore_summary=True):
        # remove current plot and widgets in plot frame
        if self.canvas:
            try: self.canvas.get_tk_widget().destroy()
            except: pass
            self.canvas = None; self.current_fig = None
        for w in self.plot_frame.winfo_children(): w.destroy()
        if restore_summary:
            self.show_full_summary()

    def on_plot_change(self):
        # no special behavior; clear plot area when changing selection
        self.clear_plot_area(restore_summary=False)

    def generate_plot(self):
        if self.df is None:
            messagebox.showwarning("No dataset", "Load a dataset first"); return
        sel = self.plot_var.get()
        selected_cols = [v.get() for v in self.selector_vars if v.get()]
        # hide summary before plotting
        self.clear_plot_area(restore_summary=False)
        fig = plt.Figure(figsize=(10,6), dpi=110); ax = fig.add_subplot(111)
        plotted = False
        try:
            plotted = plot_regular(self.df, sel, selected_cols, ax)
        except Exception as e:
            messagebox.showerror("Plot Error", str(e)); plotted = False
        if plotted:
            self.current_fig = fig
            canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
            canvas.draw(); canvas.get_tk_widget().pack(fill="both", expand=True)
            self.canvas = canvas
            try: fig.tight_layout()
            except: pass
        else:
            messagebox.showinfo("No plot", "Could not create requested plot. Check selection or dataset.")
            self.show_full_summary()

    # ---------------- Data cleaning & preprocessing ----------------
    def insert_null_values(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        numeric_cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
        n = min(10, max(1, int(len(self.df) * 0.02)))
        for col in numeric_cols:
            idx = np.random.choice(self.df.index, size=min(n, len(self.df)), replace=False)
            self.df.loc[idx, col] = np.nan
        messagebox.showinfo("Inserted", f"Inserted nulls into {len(numeric_cols)} numeric columns.")
        self.show_null_summary()

    def show_null_summary(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        null_summary = self.df.isnull().sum().sort_values(ascending=False)
        # show inside plot area (replace whatever is there)
        for w in self.plot_frame.winfo_children(): w.destroy()
        frm = ttk.Frame(self.plot_frame); frm.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Label(frm, text="NULL VALUE SUMMARY", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0,8))
        txt = tk.Text(frm, height=20, bg="#071018", fg="#bfe9ff", font=("Courier New", 10))
        txt.pack(fill="both", expand=True)
        txt.insert(tk.END, null_summary.to_string())
        txt.config(state="disabled")

    def fill_null_values(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        df = self.df
        # Establishment_Rating by City median
        if "Establishment_Rating" in df.columns and "City" in df.columns:
            df["Establishment_Rating"] = df.groupby("City")["Establishment_Rating"].transform(lambda x: x.fillna(x.median()))
        # Customer_Rating by type mean
        if "Customer_Rating" in df.columns and "Establishment_Type" in df.columns:
            df["Customer_Rating"] = df.groupby("Establishment_Type")["Customer_Rating"].transform(lambda x: x.fillna(x.mean()))
        # Employee_Count by type mean
        if "Employee_Count" in df.columns and "Establishment_Type" in df.columns:
            df["Employee_Count"] = df.groupby("Establishment_Type")["Employee_Count"].transform(lambda x: x.fillna(x.mean()))
        # Price_Range median
        if "Price_Range" in df.columns:
            df["Price_Range"] = df["Price_Range"].apply(lambda x: np.nan if (pd.isna(x) or (isinstance(x,(int,float)) and x<=0)) else x)
            df["Price_Range"].fillna(df["Price_Range"].median(), inplace=True)
        # other numeric median
        numeric_cols = df.select_dtypes(include=['int64','float64']).columns.tolist()
        for c in numeric_cols:
            if df[c].isnull().any(): df[c].fillna(df[c].median(), inplace=True)
        # categorical: mode
        for c in df.select_dtypes(include=["object"]).columns:
            if df[c].isnull().any():
                try: df[c].fillna(df[c].mode().iloc[0], inplace=True)
                except: df[c].fillna("Unknown", inplace=True)
        messagebox.showinfo("Filled", "Missing values imputed.")
        self.show_null_summary()

    def open_normalize_popup(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        popup = tk.Toplevel(self.root); popup.title("Choose Normalization Method")
        popup.geometry("360x160"); popup.transient(self.root)
        ttk.Label(popup, text="Normalization Method", font=("Segoe UI", 12, "bold")).pack(pady=(10,6))
        method_var = tk.StringVar(value="Min-Max")
        cb = ttk.Combobox(popup, textvariable=method_var, state="readonly",
                           values=["Min-Max","Z-Score (Standard)","Robust (IQR)","Decimal Scaling","MaxAbs"], width=28)
        cb.pack(pady=6)
        def apply_norm():
            method = method_var.get(); popup.destroy(); self.normalize_dataset(method=method)
        ttk.Button(popup, text="Apply", command=apply_norm).pack(pady=8)

    def normalize_dataset(self, method="Min-Max"):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        pref = ["Employee_Count","Establishment_Rating","Customer_Rating","Price_Range"]
        cols = [c for c in pref if c in self.df.columns]
        if not cols:
            cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
            if not cols: messagebox.showerror("Error", "No numeric columns to normalize"); return
        try:
            if method == "Min-Max":
                if SKLEARN_AVAILABLE:
                    scaler = MinMaxScaler(); self.df[cols] = scaler.fit_transform(self.df[cols])
                else:
                    for c in cols:
                        mn = self.df[c].min(); mx = self.df[c].max()
                        if pd.isna(mn) or pd.isna(mx) or mx==mn: self.df[c] = 0.0
                        else: self.df[c] = (self.df[c] - mn) / (mx - mn)
            elif method == "Z-Score (Standard)":
                if SKLEARN_AVAILABLE:
                    scaler = StandardScaler(); self.df[cols] = scaler.fit_transform(self.df[cols])
                else:
                    for c in cols:
                        mean = self.df[c].mean(); std = self.df[c].std()
                        self.df[c] = (self.df[c] - mean) / (std if std!=0 else 1)
            elif method == "Robust (IQR)":
                if SKLEARN_AVAILABLE:
                    scaler = RobustScaler(); self.df[cols] = scaler.fit_transform(self.df[cols])
                else:
                    for c in cols:
                        q1 = self.df[c].quantile(0.25); q3 = self.df[c].quantile(0.75); iqr = q3 - q1
                        self.df[c] = (self.df[c] - self.df[c].median()) / (iqr if iqr!=0 else 1)
            elif method == "Decimal Scaling":
                for c in cols:
                    max_abs = self.df[c].abs().max()
                    j = 0
                    if max_abs == 0 or pd.isna(max_abs):
                        self.df[c] = self.df[c]
                    else:
                        while max_abs >= 1:
                            max_abs /= 10.0; j += 1
                        self.df[c] = self.df[c] / (10**j if j>0 else 1)
            elif method == "MaxAbs":
                if SKLEARN_AVAILABLE:
                    scaler = MaxAbsScaler(); self.df[cols] = scaler.fit_transform(self.df[cols])
                else:
                    for c in cols:
                        max_abs = self.df[c].abs().max()
                        self.df[c] = self.df[c] / (max_abs if max_abs!=0 else 1)
            else:
                messagebox.showerror("Error", f"Unknown normalization method: {method}"); return
            messagebox.showinfo("Normalized", f"Normalized: {', '.join(cols)} using {method}")
            self.show_full_summary()
        except Exception as e:
            messagebox.showerror("Normalization Error", str(e))

    def insert_outliers(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
        if not cols: messagebox.showerror("Error", "No numeric columns"); return
        for c in cols:
            s = self.df[c].dropna()
            if s.empty: continue
            mean = s.mean(); std = s.std()
            hi_n = max(1, min(5, len(self.df)//20))
            lo_n = hi_n
            hi_idx = np.random.choice(self.df.index, size=hi_n, replace=False)
            lo_idx = np.random.choice(self.df.index, size=lo_n, replace=False)
            self.df.loc[hi_idx, c] = mean + std * 6
            self.df.loc[lo_idx, c] = mean - std * 6
        messagebox.showinfo("Outliers", "Synthetic outliers inserted.")
        self.show_full_summary()

    def detect_outliers(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        out_lines = []
        for c in self.df.select_dtypes(include=['int64','float64']).columns:
            col = self.df[c].dropna().astype(float)
            if col.empty: continue
            q1 = col.quantile(0.25); q3 = col.quantile(0.75); iqr = q3 - q1
            lo = q1 - 1.5 * iqr; hi = q3 + 1.5 * iqr
            out_count = col[(col < lo) | (col > hi)].shape[0]
            out_lines.append(f"{c}: {out_count} outliers (IQR)")
        if not out_lines: out_lines = ["No numeric columns detected."]
        # show in plot area
        for w in self.plot_frame.winfo_children(): w.destroy()
        frm = ttk.Frame(self.plot_frame); frm.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Label(frm, text="OUTLIER REPORT (IQR)", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0,8))
        txt = tk.Text(frm, height=20, bg="#071018", fg="#bfe9ff", font=("Courier New", 10))
        txt.pack(fill="both", expand=True)
        txt.insert(tk.END, "\n".join(out_lines)); txt.config(state="disabled")

    def open_remove_outliers_popup(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        popup = tk.Toplevel(self.root); popup.title("Remove Outliers")
        popup.geometry("360x160"); popup.transient(self.root)
        ttk.Label(popup, text="Choose Outlier Removal Method", font=("Segoe UI", 12, "bold")).pack(pady=(10,6))
        method_var = tk.StringVar(value="IQR")
        cb = ttk.Combobox(popup, textvariable=method_var, state="readonly", values=["IQR","Z-Score"], width=28)
        cb.pack(pady=6)
        def apply_remove():
            method = method_var.get(); popup.destroy(); self.remove_outliers(method=method)
        ttk.Button(popup, text="Remove", command=apply_remove).pack(pady=8)

    def remove_outliers(self, method="IQR"):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        numeric_cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()
        if not numeric_cols: messagebox.showerror("Error", "No numeric columns"); return
        init_rows = len(self.df)
        mask = pd.Series(True, index=self.df.index)
        if method == "IQR":
            for c in numeric_cols:
                s = self.df[c].dropna().astype(float)
                if s.empty: continue
                q1 = s.quantile(0.25); q3 = s.quantile(0.75); iqr = q3 - q1
                lo = q1 - 1.5 * iqr; hi = q3 + 1.5 * iqr
                mask &= ~((self.df[c] < lo) | (self.df[c] > hi)).fillna(False)
        elif method == "Z-Score":
            for c in numeric_cols:
                s = self.df[c].dropna().astype(float)
                if s.empty: continue
                z = ((self.df[c] - s.mean()) / (s.std(ddof=0) if s.std(ddof=0)!=0 else 1)).abs()
                mask &= ~(z > 3).fillna(False)
        else:
            messagebox.showerror("Error", f"Unknown method: {method}"); return
        self.df = self.df[mask].copy().reset_index(drop=True)
        removed = init_rows - len(self.df)
        messagebox.showinfo("Removed", f"Removed {removed} rows using {method}")
        self.show_full_summary()

    def create_dummies(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        target = "Establishment_Type" if "Establishment_Type" in self.df.columns else None
        if not target:
            for c in self.df.select_dtypes(include=["object"]).columns:
                if self.df[c].nunique() <= 20:
                    target = c; break
        if not target: messagebox.showerror("Error", "No suitable categorical column for dummies"); return
        dummies = pd.get_dummies(self.df[target].fillna("Unknown"), prefix=target.replace(" ", "_"))
        for col in dummies.columns: self.df[col] = dummies[col]
        messagebox.showinfo("Dummies", f"Dummy vars added for {target} ({len(dummies.columns)} cols).")
        cols = list(self.df.columns)
        for cb in self.selector_cbs: cb['values'] = cols
        self.show_full_summary()

    def show_group_summary(self):
        if self.df is None: messagebox.showerror("Error", "Load dataset first"); return
        group_col = "Establishment_Type" if "Establishment_Type" in self.df.columns else ("City" if "City" in self.df.columns else None)
        if group_col is None: messagebox.showerror("Error", "No grouping column (Establishment_Type or City) found"); return
        numeric_cols = [c for c in ["Establishment_Rating","Customer_Rating","Employee_Count"] if c in self.df.columns]
        if not numeric_cols: numeric_cols = self.df.select_dtypes(include=['int64','float64']).columns.tolist()[:3]
        summary = self.df.groupby(group_col)[numeric_cols].agg(['mean','median','count'])
        # show in plot area
        for w in self.plot_frame.winfo_children(): w.destroy()
        frm = ttk.Frame(self.plot_frame); frm.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Label(frm, text=f"GROUP SUMMARY by {group_col}", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0,8))
        txt = tk.Text(frm, height=25, bg="#071018", fg="#bfe9ff", font=("Courier New", 10)); txt.pack(fill="both", expand=True)
        txt.insert(tk.END, summary.to_string()); txt.config(state="disabled")

    def show_full_summary(self):
        """Show full numeric summary in plot_frame (min,max,mean,avg,Q1,Q3)"""
        for w in self.plot_frame.winfo_children(): w.destroy()
        if self.df is None:
            ttk.Label(self.plot_frame, text="Load dataset to see full summary", font=("Segoe UI", 14)).pack(padx=10, pady=10); return
        numeric_df = self.df.select_dtypes(include=['float64','int64'])
        if numeric_df.empty:
            ttk.Label(self.plot_frame, text="No numeric columns for summary", font=("Segoe UI", 14)).pack(padx=10, pady=10); return
        summary = pd.DataFrame({
            "Min": numeric_df.min(),
            "Max": numeric_df.max(),
            "Mean": numeric_df.mean(),
            "Average": numeric_df.mean(),
            "Q1": numeric_df.quantile(0.25),
            "Q3": numeric_df.quantile(0.75)
        })
        frm = ttk.Frame(self.plot_frame); frm.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Label(frm, text="FULL SUMMARY STATISTICS", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0,8))
        txt = tk.Text(frm, height=25, bg="#071018", fg="#bfe9ff", font=("Courier New", 10)); txt.pack(fill="both", expand=True)
        txt.insert(tk.END, summary.to_string()); txt.config(state="disabled")

# -------------------- Run --------------------
def main():
    root = tk.Tk()
    app = SmartDashboardV4(root)
    root.mainloop()

if __name__ == "__main__":
    main()
