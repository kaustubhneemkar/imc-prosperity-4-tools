import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

class DataAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Prosperity 4 - Advanced Candlestick Analyzer")
        self.root.geometry("1400x850") # Made larger for more detail
        self.df = None
        
        # --- UI Elements ---
        # Top Frame for File Selection
        frame1 = tk.Frame(root)
        frame1.pack(padx=10, pady=10, fill=tk.X)
        
        tk.Label(frame1, text="CSV File:").pack(side=tk.LEFT)
        self.lbl_file = tk.Label(frame1, text="No file loaded", bg="white", width=60, anchor="w", relief="sunken")
        self.lbl_file.pack(side=tk.LEFT, padx=5)
        
        self.btn_browse = tk.Button(frame1, text="Browse", command=self.load_csv)
        self.btn_browse.pack(side=tk.LEFT)
        
        # Second Frame for Controls
        frame2 = tk.Frame(root)
        frame2.pack(padx=10, pady=5, fill=tk.X)
        
        tk.Label(frame2, text="Product:").pack(side=tk.LEFT)
        self.combo_product = ttk.Combobox(frame2, state="readonly", width=25)
        self.combo_product.pack(side=tk.LEFT, padx=10)
        
        tk.Label(frame2, text="Candle Bucket (ticks):").pack(side=tk.LEFT)
        self.entry_bucket = tk.Entry(frame2, width=8)
        self.entry_bucket.insert(0, "50")
        self.entry_bucket.pack(side=tk.LEFT, padx=10)
        
        self.var_spread = tk.BooleanVar(value=True)
        tk.Checkbutton(frame2, text="Show Bid/Ask Spread", variable=self.var_spread).pack(side=tk.LEFT, padx=5)
        
        self.var_sma = tk.BooleanVar(value=True)
        tk.Checkbutton(frame2, text="Show 20-MA", variable=self.var_sma).pack(side=tk.LEFT, padx=5)

        self.btn_plot_candle = tk.Button(frame2, text="Plot Data", command=self.plot_data, bg="#d9edf7", font=('Arial', 10, 'bold'))
        self.btn_plot_candle.pack(side=tk.LEFT, padx=20)
        
        # Main Content Frame
        paned = tk.PanedWindow(root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left side: Plot (Canvas + Toolbar)
        plot_frame = tk.Frame(paned)
        paned.add(plot_frame, minsize=800)
        
        # We split the plot into two rows: Top for prices, Bottom for order book depth
        self.fig, (self.ax, self.ax_vol) = plt.subplots(2, 1, figsize=(10, 7), gridspec_kw={'height_ratios': [4, 1]}, sharex=True)
        self.fig.tight_layout(pad=3.0)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Navigation Toolbar (Zoom, Pan, Save)
        toolbar_frame = tk.Frame(plot_frame)
        toolbar_frame.pack(fill=tk.X)
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        
        # Right side: Data Table
        table_frame = tk.Frame(paned)
        paned.add(table_frame, minsize=400)
        
        columns = ('Bucket', 'Open', 'High', 'Low', 'Close', 'Tot Depth')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings')
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=65, anchor=tk.CENTER)
            
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def load_csv(self):
        filepath = filedialog.askopenfilename(
            title="Select Prosperity CSV",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if filepath:
            try:
                self.df = pd.read_csv(filepath, sep=';')
                self.lbl_file.config(text=filepath)
                
                if 'product' in self.df.columns:
                    products = self.df['product'].unique().tolist()
                    self.combo_product['values'] = products
                    if products:
                        self.combo_product.current(0)
                        
                tk.messagebox.showinfo("Success", f"Loaded {len(self.df)} rows.")
            except Exception as e:
                messagebox.showerror("Error", f"Could not load CSV:\n{e}")
                
    def plot_data(self):
        if self.df is None: return
        product = self.combo_product.get()
        try:
            bucket_size = int(self.entry_bucket.get())
        except ValueError:
            messagebox.showerror("Error", "Bucket Size must be an integer.")
            return

        prod_df = self.df[self.df['product'] == product].copy()
        prod_df = prod_df.sort_values('timestamp').reset_index(drop=True)
        
        # Calculate Order Book total depth (Level 1 Liquidity)
        if 'bid_volume_1' not in prod_df.columns:
            prod_df['bid_volume_1'] = 0
            prod_df['ask_volume_1'] = 0
            
        prod_df['total_depth'] = prod_df['bid_volume_1'].abs() + prod_df['ask_volume_1'].abs()
        
        prod_df['bucket'] = prod_df.index // bucket_size
        
        ohlc = prod_df.groupby('bucket').agg(
            open=('mid_price', 'first'),
            high=('mid_price', 'max'),
            low=('mid_price', 'min'),
            close=('mid_price', 'last'),
            top_bid=('bid_price_1', 'mean'),
            top_ask=('ask_price_1', 'mean'),
            depth=('total_depth', 'sum')
        ).dropna()
        
        self.ax.clear()
        self.ax_vol.clear()
        for row in self.tree.get_children():
            self.tree.delete(row)
            
        # Draw Candlesticks
        for idx, row in ohlc.iterrows():
            color = 'forestgreen' if row['close'] >= row['open'] else 'crimson'
            self.ax.plot([idx, idx], [row['low'], row['high']], color='black', linewidth=1)
            
            body_bottom = min(row['open'], row['close'])
            body_top = max(row['open'], row['close'])
            body_height = max(body_top - body_bottom, 0.25)
            
            rect = plt.Rectangle((idx - 0.4, body_bottom), 0.8, body_height, color=color, alpha=0.9)
            self.ax.add_patch(rect)
            
            # Populate Data Table
            self.tree.insert('', tk.END, values=(
                idx, 
                f"{row['open']:.1f}", f"{row['high']:.1f}",
                f"{row['low']:.1f}", f"{row['close']:.1f}",
                int(row['depth'])
            ))
            
        # Spread shading
        if self.var_spread.get() and 'top_bid' in ohlc.columns:
            self.ax.plot(ohlc.index, ohlc['top_bid'], color='blue', alpha=0.4, label='Avg Bid')
            self.ax.plot(ohlc.index, ohlc['top_ask'], color='red', alpha=0.4, label='Avg Ask')
            self.ax.fill_between(ohlc.index, ohlc['top_bid'], ohlc['top_ask'], color='gray', alpha=0.15)
            
        # Optional: 20-Bucket Simple Moving Average
        if self.var_sma.get() and len(ohlc) > 20:
            sma20 = ohlc['close'].rolling(window=20).mean()
            self.ax.plot(ohlc.index, sma20, color='orange', linewidth=2.5, label='20-MA')

        # Volume/Depth plot
        self.ax_vol.bar(ohlc.index, ohlc['depth'], color='slategray', alpha=0.8)
        self.ax_vol.set_ylabel("L1 Depth")
        self.ax_vol.set_xlabel(f"Candle Bucket Number")
            
        self.ax.set_title(f"Detailed Analysis: {product} (Bucket Size: {bucket_size} ticks)")
        self.ax.set_ylabel("Price")
        self.ax.grid(True, linestyle="--", alpha=0.4)
        
        # Add legend if requested
        if self.var_spread.get() or self.var_sma.get():
            self.ax.legend(loc='upper right')
        
        self.ax.autoscale_view()
        self.canvas.draw()

if __name__ == "__main__":
    root = tk.Tk()
    app = DataAnalyzerApp(root)
    root.mainloop()
