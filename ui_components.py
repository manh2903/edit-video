import tkinter as tk
from tkinter import ttk


class VideoListPanel:
    """Panel quản lý danh sách video"""
    
    def __init__(self, parent, add_callback=None, remove_callback=None, 
                 clear_callback=None, select_callback=None):
        self.parent = parent
        self.add_callback = add_callback
        self.remove_callback = remove_callback
        self.clear_callback = clear_callback
        self.select_callback = select_callback
        
        self.create_widgets()
    
    def create_widgets(self):
        # Video list controls
        list_controls = tk.Frame(self.parent)
        list_controls.pack(fill='x', pady=5)
        
        tk.Button(list_controls, text='Thêm Video', 
                 command=self.add_callback).pack(side='left', padx=2)
        tk.Button(list_controls, text='Xóa Video', 
                 command=self.remove_callback).pack(side='left', padx=2)
        tk.Button(list_controls, text='Xóa Tất Cả', 
                 command=self.clear_callback).pack(side='left', padx=2)
        
        # Video listbox
        tk.Label(self.parent, text='Danh sách Video:').pack(anchor='w', padx=5)
        list_frame = tk.Frame(self.parent)
        list_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.listbox = tk.Listbox(list_frame)
        scrollbar = tk.Scrollbar(list_frame, orient='vertical', command=self.listbox.yview)
        self.listbox.config(yscrollcommand=scrollbar.set)
        self.listbox.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        if self.select_callback:
            self.listbox.bind('<<ListboxSelect>>', self.select_callback)


class BatchOperationsPanel:
    """Panel các thao tác hàng loạt"""
    
    def __init__(self, parent, apply_current_callback=None, apply_all_callback=None,
                 import_text_callback=None, apply_texts_callback=None, export_callback=None):
        self.parent = parent
        self.apply_current_callback = apply_current_callback
        self.apply_all_callback = apply_all_callback
        self.import_text_callback = import_text_callback
        self.apply_texts_callback = apply_texts_callback
        self.export_callback = export_callback
        
        self.create_widgets()
    
    def create_widgets(self):
        # Batch operations
        batch_frame = tk.LabelFrame(self.parent, text='Chỉnh Sửa Hàng Loạt')
        batch_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Button(batch_frame, text='Áp Dụng Cài Đặt Cho Video Hiện Tại', 
                 command=self.apply_current_callback).pack(fill='x', pady=2)
        tk.Button(batch_frame, text='Áp Dụng Cài Đặt Cho Tất Cả', 
                 command=self.apply_all_callback).pack(fill='x', pady=2)
        

        self.cut_seconds_var = tk.DoubleVar(value=1.0)
        self.cut_mode_var = tk.StringVar(value='Cắt đầu')
        tk.Label(batch_frame, text='Số giây cắt:').pack(fill='x')
        tk.Entry(batch_frame, textvariable=self.cut_seconds_var).pack(fill='x')
        tk.Label(batch_frame, text='Kiểu cắt:').pack(fill='x')
        cut_mode_combo = ttk.Combobox(batch_frame, textvariable=self.cut_mode_var, values=['Cắt đầu', 'Cắt cuối', 'Random'], state='readonly')
        cut_mode_combo.pack(fill='x')
        self.cut_btn = tk.Button(batch_frame, text='Cắt Video Hàng Loạt')
        self.cut_btn.pack(fill='x', pady=2)
        
        # Text content import
        text_import_frame = tk.LabelFrame(self.parent, text='Import Nội Dung Text')
        text_import_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Button(text_import_frame, text='Import File TXT', 
                 command=self.import_text_callback).pack(fill='x', pady=2)
        tk.Button(text_import_frame, text='Áp Dụng Text Theo Thứ Tự', 
                 command=self.apply_texts_callback).pack(fill='x', pady=2)
        
        tk.Label(text_import_frame, text='Text đã import:').pack(anchor='w')
        self.imported_texts_listbox = tk.Listbox(text_import_frame, height=4)
        self.imported_texts_listbox.pack(fill='x', pady=2)
        
        # Export
        export_frame = tk.LabelFrame(self.parent, text='Xuất Video')
        export_frame.pack(fill='x', padx=5, pady=5)
        tk.Button(export_frame, text='Xuất Tất Cả Video', 
                 command=self.export_callback).pack(fill='x', pady=2)


class PreviewPanel:
    """Panel xem trước video"""
    
    def __init__(self, parent, canvas_width=400, canvas_height=600):
        self.parent = parent
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        self.create_widgets()
    
    def create_widgets(self):
        # Top controls
        top_frame = tk.Frame(self.parent)
        top_frame.pack(fill='x', pady=5)
        
        self.export_btn = tk.Button(top_frame, text='Xuất Video Hiện Tại')
        self.export_btn.pack(side='left', padx=5)
        
        # Progress bar
        progress_frame = tk.Frame(top_frame)
        progress_frame.pack(side='right', fill='x', expand=True, padx=10)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var)
        self.progress_bar.pack(side='top', fill='x')
        
        self.progress_text = tk.StringVar(value='Sẵn sàng')
        self.progress_label = tk.Label(progress_frame, textvariable=self.progress_text, 
                                     font=('Arial', 8))
        self.progress_label.pack(side='top')
        
        # Video info
        info_frame = tk.Frame(self.parent)
        info_frame.pack(fill='x', pady=5)
        self.info_label = tk.Label(info_frame, text='Chưa chọn video', font=('Arial', 10))
        self.info_label.pack()
        
        # Aspect ratio presets
        ratio_frame = tk.LabelFrame(self.parent, text='Tỷ lệ khung hình')
        ratio_frame.pack(fill='x', padx=5, pady=2)
        
        ratio_buttons = tk.Frame(ratio_frame)
        ratio_buttons.pack(fill='x', pady=2)
        
        self.ratio_callbacks = {}
        
        # Preview area
        preview_frame = tk.LabelFrame(self.parent, text='Xem Trước Video')
        preview_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Canvas container
        canvas_container = tk.Frame(preview_frame, bg='black')
        canvas_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(canvas_container, 
                               width=self.canvas_width, 
                               height=self.canvas_height, 
                               bg='black',
                               highlightthickness=0)
        self.canvas.pack(expand=True)
    
    def add_ratio_button(self, text, callback):
        """Thêm nút tỷ lệ khung hình"""
        ratio_buttons = self.parent.winfo_children()[2].winfo_children()[0]  # ratio_buttons frame
        tk.Button(ratio_buttons, text=text, command=callback).pack(side='left', padx=2)
    
    def update_canvas_size(self, width, height):
        """Cập nhật kích thước canvas"""
        self.canvas_width = width
        self.canvas_height = height
        self.canvas.config(width=width, height=height)


class ControlsPanel:
    """Panel điều khiển chỉnh sửa"""
    
    def __init__(self, parent):
        self.parent = parent
        self.create_scrollable_frame()
        self.create_widgets()
    
    def create_scrollable_frame(self):
        # Scrollable controls
        self.ctrl_canvas = tk.Canvas(self.parent)
        self.ctrl_scrollbar = ttk.Scrollbar(self.parent, orient="vertical", 
                                           command=self.ctrl_canvas.yview)
        self.scrollable_frame = ttk.Frame(self.ctrl_canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.ctrl_canvas.configure(scrollregion=self.ctrl_canvas.bbox("all"))
        )
        
        self.ctrl_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.ctrl_canvas.configure(yscrollcommand=self.ctrl_scrollbar.set)
        
        self.ctrl_canvas.pack(side="left", fill="both", expand=True)
        self.ctrl_scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel
        def _on_mousewheel(event):
            self.ctrl_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.ctrl_canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    def create_widgets(self):
        # Video Effects
        self.effects_frame = tk.LabelFrame(self.scrollable_frame, text='Hiệu Ứng Video')
        self.effects_frame.pack(fill='x', padx=5, pady=5)
        
        # Size controls
        self.size_frame = tk.LabelFrame(self.scrollable_frame, text='Kích Thước')
        self.size_frame.pack(fill='x', padx=5, pady=5)
        
        # Text controls
        self.text_frame = tk.LabelFrame(self.scrollable_frame, text='Chèn Nhiều Đoạn Chữ')
        self.text_frame.pack(fill='x', padx=5, pady=5)
        
        # Trim controls
        self.trim_frame = tk.LabelFrame(self.scrollable_frame, text='Cắt Video (Trim)')
        self.trim_frame.pack(fill='x', padx=5, pady=5)
        
        # Preview controls
        self.preview_frame = tk.LabelFrame(self.scrollable_frame, text='Tua nhanh xem trước')
        self.preview_frame.pack(fill='x', padx=5, pady=5)


class EffectsControls:
    """Điều khiển hiệu ứng video"""
    
    def __init__(self, parent_frame, brightness_var, contrast_var, rotation_var, change_callback):
        self.parent = parent_frame
        self.brightness_var = brightness_var
        self.contrast_var = contrast_var
        self.rotation_var = rotation_var
        self.change_callback = change_callback
        
        self.create_widgets()
    
    def create_widgets(self):
        tk.Label(self.parent, text='Độ sáng').pack(anchor='w')
        self.brightness_scale = tk.Scale(self.parent, from_=0.1, to=3, resolution=0.1, 
                                        orient='horizontal', variable=self.brightness_var, 
                                        command=lambda e: self.change_callback())
        self.brightness_scale.pack(fill='x')
        
        tk.Label(self.parent, text='Tương phản').pack(anchor='w')
        self.contrast_scale = tk.Scale(self.parent, from_=0.1, to=3, resolution=0.1, 
                                      orient='horizontal', variable=self.contrast_var, 
                                      command=lambda e: self.change_callback())
        self.contrast_scale.pack(fill='x')
        
        tk.Label(self.parent, text='Xoay').pack(anchor='w')
        self.rotation_combo = ttk.Combobox(self.parent, values=[0, 90, 180, 270], 
                                          textvariable=self.rotation_var, state='readonly', width=10)
        self.rotation_combo.pack(fill='x')
        self.rotation_combo.bind('<<ComboboxSelected>>', lambda e: self.change_callback())


class TextControls:
    """Điều khiển text overlay"""
    
    def __init__(self, parent_frame, fonts_list):
        self.parent = parent_frame
        self.fonts_list = fonts_list
        self.create_widgets()
    
    def create_widgets(self):
        # Text segments listbox
        tk.Label(self.parent, text='Các đoạn text:').pack(anchor='w')
        self.texts_listbox = tk.Listbox(self.parent, height=3)
        self.texts_listbox.pack(fill='x')
        
        # Control buttons
        btn_frame = tk.Frame(self.parent)
        btn_frame.pack(fill='x', pady=2)
        self.add_btn = tk.Button(btn_frame, text='Thêm đoạn')
        self.add_btn.pack(side='left', padx=2)
        self.delete_btn = tk.Button(btn_frame, text='Xóa đoạn')
        self.delete_btn.pack(side='left', padx=2)
        
        # Text editing
        tk.Label(self.parent, text='Nội dung').pack(anchor='w')
        self.text_widget = tk.Text(self.parent, height=3, wrap='word')
        self.text_widget.pack(fill='x')
        
        tk.Label(self.parent, text='Font chữ').pack(anchor='w')
        self.font_combo = ttk.Combobox(self.parent, values=self.fonts_list, state='readonly')
        self.font_combo.pack(fill='x')
        
        tk.Label(self.parent, text='Cỡ chữ').pack(anchor='w')
        self.font_size_entry = tk.Entry(self.parent)
        self.font_size_entry.pack(fill='x')
        
        # Color buttons
        color_frame = tk.Frame(self.parent)
        color_frame.pack(fill='x', pady=5)
        self.font_color_btn = tk.Button(color_frame, text='Màu chữ')
        self.font_color_btn.pack(side='left', fill='x', expand=True, padx=(0,2))
        self.bg_color_btn = tk.Button(color_frame, text='Màu nền')
        self.bg_color_btn.pack(side='left', fill='x', expand=True, padx=(2,0))


class PreviewControls:
    """Điều khiển preview và phát video"""
    
    def __init__(self, parent_frame, time_var, speed_var):
        self.parent = parent_frame
        self.time_var = time_var
        self.speed_var = speed_var
        self.create_widgets()
    
    def create_widgets(self):
        # Preview slider
        self.preview_slider = tk.Scale(self.parent, from_=0, to=0, orient='horizontal', 
                                      resolution=0.1, variable=self.time_var)
        self.preview_slider.pack(fill='x')
        
        self.preview_time_label = tk.Label(self.parent, text='0.0s')
        self.preview_time_label.pack(anchor='e')
        
        # Play/Pause buttons
        playpause_frame = tk.Frame(self.parent)
        playpause_frame.pack(fill='x', pady=2)
        
        self.play_btn = tk.Button(playpause_frame, text='▶ Xem thử')
        self.play_btn.pack(side='left', padx=2)
        
        self.pause_btn = tk.Button(playpause_frame, text='⏸ Dừng', state='disabled')
        self.pause_btn.pack(side='left', padx=2)
        
        # Speed control
        tk.Label(playpause_frame, text='Tốc độ:').pack(side='left', padx=(10,0))
        self.speed_combo = ttk.Combobox(playpause_frame, values=[0.25, 0.5, 1.0, 1.5, 2.0], 
                                       textvariable=self.speed_var, width=4, state='readonly')
        self.speed_combo.pack(side='left')
        self.speed_combo.set(1.0)