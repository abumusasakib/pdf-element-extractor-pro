import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pdfplumber
from PIL import Image, ImageTk
import os
import threading
from extract_header_footer import extract_header_footer, save_angled_seal

class PDFExtractorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Element Extractor Pro")
        self.root.geometry("1100x900")
        
        self.pdf_path = tk.StringVar()
        self.output_dir = tk.StringVar(value="extracted_data")
        self.header_height = tk.IntVar(value=18)
        self.footer_height = tk.IntVar(value=9)
        self.extract_seal_auto = tk.BooleanVar(value=True)
        self.extract_sig_auto = tk.BooleanVar(value=True)
        self.zoom_level = 1.0
        
        # Navigation
        self.current_page_idx = 0
        self.total_pages = 0
        
        # Selection Mode: Seal vs Signature
        self.sel_mode = tk.StringVar(value="seal")
        # Point Storage: { page_idx: { 'seal': [], 'signature': [] } }
        self.point_data = {} 
        self.colors = {'seal': 'red', 'signature': 'green'}
        
        # Traces for real-time highlighting
        self.header_height.trace_add("write", lambda *args: self.redraw_points())
        self.footer_height.trace_add("write", lambda *args: self.redraw_points())

        # Interactive Selection State
        self.original_img = None 
        self.pdf_obj = None
        
        self.create_widgets()
        self.setup_bindings()

    def setup_bindings(self):
        # Navigation
        self.root.bind("<Left>", lambda e: self.prev_page())
        self.root.bind("<Right>", lambda e: self.next_page())
        self.root.bind("<Prior>", lambda e: self.prev_page()) # PageUp
        self.root.bind("<Next>", lambda e: self.next_page())  # PageDown
        
        # Zooming
        self.root.bind("<plus>", lambda e: self.zoom_in())
        self.root.bind("<equal>", lambda e: self.zoom_in())
        self.root.bind("<minus>", lambda e: self.zoom_out())
        self.root.bind("f", lambda e: self.fit_page())
        
        # Modes
        self.root.bind("1", lambda e: self.sel_mode.set("seal"))
        self.root.bind("2", lambda e: self.sel_mode.set("signature"))
        
        # Actions
        self.root.bind("<Delete>", lambda e: self.reset_selection())
        self.root.bind("<Escape>", lambda e: self.clear_all())
        self.root.bind("<Control-Return>", lambda e: self.run_extraction())
        
        # Mouse Wheel Zoom
        self.canvas.bind("<Control-MouseWheel>", self.on_mousewheel)

    def create_widgets(self):
        # Top Frame: File Selection
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(side=tk.TOP, fill=tk.X)
        
        ttk.Label(top_frame, text="PDF File:").grid(row=0, column=0, sticky="w")
        ttk.Entry(top_frame, textvariable=self.pdf_path, width=80).grid(row=0, column=1, padx=5)
        ttk.Button(top_frame, text="Browse", command=self.browse_pdf).grid(row=0, column=2)
        
        ttk.Label(top_frame, text="Output Folder:").grid(row=1, column=0, sticky="w")
        ttk.Entry(top_frame, textvariable=self.output_dir, width=80).grid(row=1, column=1, padx=5)
        ttk.Button(top_frame, text="Browse", command=self.browse_output).grid(row=1, column=2)

        # Middle Content: Sidebar + Viewer
        content_frame = ttk.Frame(self.root, padding="10")
        content_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # Sidebar: Controls
        sidebar = ttk.LabelFrame(content_frame, text="Controls", padding="10")
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        
        # Navigation
        nav_frame = ttk.LabelFrame(sidebar, text="Navigation (Left/Right)", padding="5")
        nav_frame.pack(fill=tk.X, pady=5)
        ttk.Button(nav_frame, text="<", width=3, command=self.prev_page).pack(side=tk.LEFT, padx=2)
        self.page_label = ttk.Label(nav_frame, text="Page 0 / 0")
        self.page_label.pack(side=tk.LEFT, padx=5, expand=True)
        ttk.Button(nav_frame, text=">", width=3, command=self.next_page).pack(side=tk.LEFT, padx=2)

        # Selection Mode
        ttk.Label(sidebar, text="--- Selection Mode ---").pack(pady=5)
        mode_frame = ttk.Frame(sidebar)
        mode_frame.pack(fill=tk.X, pady=5)
        ttk.Radiobutton(mode_frame, text="Seal (3 pts) [1]", variable=self.sel_mode, value="seal").pack(anchor="w")
        ttk.Radiobutton(mode_frame, text="Signature (2 pts) [2]", variable=self.sel_mode, value="signature").pack(anchor="w")

        # Zoom Controls
        zoom_frame = ttk.Frame(sidebar)
        zoom_frame.pack(fill=tk.X, pady=5)
        ttk.Button(zoom_frame, text="-", width=3, command=self.zoom_out).pack(side=tk.LEFT, padx=2)
        ttk.Button(zoom_frame, text="+", width=3, command=self.zoom_in).pack(side=tk.LEFT, padx=2)
        ttk.Button(zoom_frame, text="Fit (F)", width=6, command=self.fit_page).pack(side=tk.LEFT, padx=2)
        self.zoom_label = ttk.Label(sidebar, text="Zoom: 100%")
        self.zoom_label.pack()

        # Heights
        ttk.Label(sidebar, text="Header Height %:").pack(pady=5)
        ttk.Spinbox(sidebar, from_=0, to=100, increment=1, textvariable=self.header_height).pack()
        ttk.Label(sidebar, text="Footer Height %:").pack(pady=5)
        ttk.Spinbox(sidebar, from_=0, to=100, increment=1, textvariable=self.footer_height).pack()
        
        ttk.Checkbutton(sidebar, text="Auto Seal Detection", variable=self.extract_seal_auto).pack(pady=5)
        ttk.Checkbutton(sidebar, text="Auto Signature Detection", variable=self.extract_sig_auto).pack(pady=5)
        
        ttk.Button(sidebar, text="Reset Selection [Del]", command=self.reset_selection).pack(pady=5)
        ttk.Button(sidebar, text="Clear All [Esc]", command=self.clear_all).pack(pady=5)
        
        self.run_btn = ttk.Button(sidebar, text="RUN EXTRACTION (Ctrl+Enter)", command=self.run_extraction)
        self.run_btn.pack(pady=20, fill=tk.X)
        
        # Main Area: PDF Viewer
        viewer_container = ttk.LabelFrame(content_frame, text="PDF Viewer (Page 1)")
        viewer_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        
        self.canvas = tk.Canvas(viewer_container, background="gray")
        self.h_scroll = ttk.Scrollbar(viewer_container, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.v_scroll = ttk.Scrollbar(viewer_container, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.h_scroll.set, yscrollcommand=self.v_scroll.set)
        self.v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        # self.root.bind("f", lambda e: self.fit_page()) # Removed as per instruction
        # self.canvas.bind("<Control-MouseWheel>", self.on_mouse_zoom) # Removed as per instruction

        # Bottom Area: Log
        log_frame = ttk.LabelFrame(self.root, text="Log Output", padding="10")
        log_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.log_text = tk.Text(log_frame, height=8, state=tk.DISABLED)
        self.log_text.pack(fill=tk.X)

    def log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def browse_pdf(self):
        filename = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if filename:
            self.pdf_path.set(filename)
            self.load_pdf()

    def browse_output(self):
        directory = filedialog.askdirectory()
        if directory:
            self.output_dir.set(directory)

    def load_pdf(self):
        try:
            self.pdf_obj = pdfplumber.open(self.pdf_path.get())
            self.total_pages = len(self.pdf_obj.pages)
            self.current_page_idx = 0
            self.point_data = {}
            self.load_current_page()
            self.log(f"Loaded: {self.pdf_path.get()} ({self.total_pages} pages)")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load PDF: {e}")

    def load_current_page(self):
        if not self.pdf_obj: return
        page = self.pdf_obj.pages[self.current_page_idx]
        self.original_img = page.to_image(resolution=72).original
        self.page_label.config(text=f"Page {self.current_page_idx + 1} / {self.total_pages}")
        
        # Ensure point_data entry for this page exists
        if self.current_page_idx not in self.point_data:
            self.point_data[self.current_page_idx] = {'seal': [], 'signature': []}
            
        self.fit_page()

    def prev_page(self):
        if self.current_page_idx > 0:
            self.current_page_idx -= 1
            self.load_current_page()

    def next_page(self):
        if self.current_page_idx < self.total_pages - 1:
            self.current_page_idx += 1
            self.load_current_page()

    def fit_page(self):
        if not self.original_img: return
        self.canvas.update_idletasks()
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if cw < 10: cw, ch = 800, 700
        pw, ph = self.original_img.size
        self.zoom_level = min((cw - 20) / pw, (ch - 20) / ph)
        self.zoom_label.config(text=f"Zoom: {int(self.zoom_level * 100)}%")
        self.update_canvas_image()

    def adjust_zoom(self, delta):
        self.zoom_level = max(0.2, min(5.0, self.zoom_level + delta))
        self.zoom_label.config(text=f"Zoom: {int(self.zoom_level * 100)}%")
        self.update_canvas_image()

    def zoom_in(self):
        self.adjust_zoom(0.1)

    def zoom_out(self):
        self.adjust_zoom(-0.1)

    def on_mousewheel(self, event):
        self.adjust_zoom(0.1 if event.delta > 0 else -0.1)

    def update_canvas_image(self):
        if not self.original_img: return
        w, h = self.original_img.size
        new_size = (int(w * self.zoom_level), int(h * self.zoom_level))
        self.display_img = self.original_img.resize(new_size, Image.LANCZOS)
        self.tk_image = ImageTk.PhotoImage(self.display_img)
        
        self.canvas.delete("all")
        
        # Center the image if canvas is larger
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.offset_x = max(0, (cw - new_size[0]) // 2)
        self.offset_y = max(0, (ch - new_size[1]) // 2)
        
        self.canvas.create_image(self.offset_x, self.offset_y, anchor=tk.NW, image=self.tk_image)
        self.canvas.config(scrollregion=(0, 0, max(cw, new_size[0]), max(ch, new_size[1])))
        self.redraw_points()

    def redraw_points(self):
        self.canvas.delete("marker")
        self.canvas.delete("selection")
        self.canvas.delete("region_highlight")
        
        if self.original_img:
            # Highlight Header/Footer regions
            try:
                h_pct = self.header_height.get() / 100.0
                f_pct = self.footer_height.get() / 100.0
                pw, ph = self.original_img.size
                cw, ch = pw * self.zoom_level, ph * self.zoom_level
                
                # Region Highlight (adjusted for offset)
                off_x, off_y = getattr(self, 'offset_x', 0), getattr(self, 'offset_y', 0)
                self.canvas.create_rectangle(off_x, off_y, off_x + cw, off_y + ch * h_pct, 
                                             fill="blue", stipple="gray25", outline="blue", tags="region_highlight")
                self.canvas.create_rectangle(off_x, off_y + ch * (1 - f_pct), off_x + cw, off_y + ch, 
                                             fill="blue", stipple="gray25", outline="blue", tags="region_highlight")
            except: pass 

        if self.current_page_idx not in self.point_data:
            return

        off_x, off_y = getattr(self, 'offset_x', 0), getattr(self, 'offset_y', 0)
        for mode in ['seal', 'signature']:
            pts = self.point_data[self.current_page_idx][mode]
            color = self.colors[mode]
            canvas_pts = []
            for x, y in pts:
                cx, cy = x * self.zoom_level + off_x, y * self.zoom_level + off_y
                canvas_pts.append((cx, cy))
                self.canvas.create_oval(cx-3, cy-3, cx+3, cy+3, fill=color, tags="marker")
            
            if mode == 'seal':
                if len(canvas_pts) >= 2:
                    self.canvas.create_line(canvas_pts[0], canvas_pts[1], fill=color, tags="selection")
                if len(canvas_pts) == 3:
                    p1, p2, p3 = canvas_pts
                    p4 = (p2[0] + p3[0] - p1[0], p2[1] + p3[1] - p1[1])
                    self.canvas.create_polygon(p1, p2, p4, p3, outline=color, fill="", tags="selection")
            else: # signature (rectangle)
                if len(canvas_pts) == 2:
                    p1, p2 = canvas_pts
                    self.canvas.create_rectangle(p1[0], p1[1], p2[0], p2[1], outline=color, tags="selection")

    def on_canvas_click(self, event):
        if not self.original_img: return
        mode = self.sel_mode.get()
        max_pts = 3 if mode == 'seal' else 2
        
        if self.current_page_idx not in self.point_data:
            self.point_data[self.current_page_idx] = {'seal': [], 'signature': []}

        pts = self.point_data[self.current_page_idx][mode]
        
        if len(pts) < max_pts:
            cx = self.canvas.canvasx(event.x)
            cy = self.canvas.canvasy(event.y)
            
            # Boundary check
            off_x, off_y = getattr(self, 'offset_x', 0), getattr(self, 'offset_y', 0)
            target_x = cx - off_x
            target_y = cy - off_y
            
            w, h = self.original_img.size
            img_w, img_h = w * self.zoom_level, h * self.zoom_level
            
            if target_x < 0 or target_x > img_w or target_y < 0 or target_y > img_h:
                return # Clicked outside image area
            
            pdf_x, pdf_y = target_x / self.zoom_level, target_y / self.zoom_level
            pts.append((pdf_x, pdf_y))
            self.log(f"Page {self.current_page_idx+1}: {mode.capitalize()} point {len(pts)} at {pdf_x:.1f}, {pdf_y:.1f}")
            self.redraw_points()

    def reset_selection(self):
        if self.current_page_idx in self.point_data:
            self.point_data[self.current_page_idx][self.sel_mode.get()] = []
            self.redraw_points()
            self.log(f"Reset {self.sel_mode.get()} for current page.")

    def clear_all(self):
        self.point_data = {}
        self.redraw_points()
        self.log("Cleared all selections for all pages.")

    def run_extraction(self):
        if not self.pdf_path.get():
            messagebox.showwarning("Warning", "Please select a PDF file.")
            return
        self.run_btn.config(state=tk.DISABLED)
        threading.Thread(target=self.extraction_worker, daemon=True).start()

    def extraction_worker(self):
        try:
            def gui_log(msg): self.root.after(0, lambda: self.log(msg))
            
            extract_header_footer(
                self.pdf_path.get(),
                output_dir=self.output_dir.get(),
                header_height_pct=self.header_height.get() / 100.0,
                footer_height_pct=self.footer_height.get() / 100.0,
                extract_seal_objects=self.extract_seal_auto.get(),
                extract_signature_objects=self.extract_sig_auto.get(),
                log_callback=gui_log
            )
            
            for page_idx, data in self.point_data.items():
                page_obj = self.pdf_obj.pages[page_idx]
                for mode in ['seal', 'signature']:
                    pts = data[mode]
                    if mode == 'seal' and len(pts) == 3:
                        out_path = os.path.join(self.output_dir.get(), f"seal_angled_p{page_idx+1}.png")
                        save_angled_seal(page_obj, pts[0], pts[1], pts[2], out_path)
                        gui_log(f"Saved angled seal: {out_path}")
                    elif mode == 'signature' and len(pts) == 2:
                        p1, p2_rect = pts
                        p2 = (p2_rect[0], p1[1])
                        p3 = (p1[0], p2_rect[1])
                        out_path = os.path.join(self.output_dir.get(), f"signature_rect_p{page_idx+1}.png")
                        save_angled_seal(page_obj, p1, p2, p3, out_path)
                        gui_log(f"Saved signature rectangle: {out_path}")

            gui_log("--- EXTRACTION COMPLETE ---")
            self.root.after(0, lambda: messagebox.showinfo("Success", "Extraction completed successfully!"))
        except Exception as e:
            gui_log(f"Batch Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.run_btn.config(state=tk.NORMAL))

if __name__ == "__main__":
    root = tk.Tk()
    app = PDFExtractorApp(root)
    root.mainloop()
