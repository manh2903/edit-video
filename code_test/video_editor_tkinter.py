import tkinter as tk
from tkinter import filedialog, colorchooser, ttk, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont
import cv2
import numpy as np
import os
from moviepy.editor import VideoFileClip, CompositeVideoClip, TextClip
import threading
import json
import pygame
import tempfile
import copy

FONT_DIR = os.path.join(os.path.dirname(__file__), 'fonts')

class VideoItem:
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.settings = {
            'brightness': 1.0,
            'contrast': 1.0,
            'rotation': 0,
            'resize_w': 0,
            'resize_h': 0,
            'texts': [
                {
                    'text': '',
                    'font_name': 'arial',
                    'font_size': 48,
                    'font_color': '#ffffff',
                    'bg_color': '#000000',
                    'text_pos': [0.5, 0.8]
                }
            ],
            'trim_start': 0.0,
            'trim_end': 0.0
        }
        self.video_info = None
        self.load_video_info()

    def load_video_info(self):
        try:
            cap = cv2.VideoCapture(self.path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration = frame_count / fps if fps > 0 else 0
            self.video_info = {'fps': fps, 'frame_count': frame_count, 'size': (width, height), 'duration': duration}
            self.settings['resize_w'] = width
            self.settings['resize_h'] = height
            self.settings['trim_start'] = 0.0
            self.settings['trim_end'] = duration
            cap.release()
        except:
            self.video_info = None

class VideoEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Video Editor - TikTok Optimized')
        self.root.geometry('1500x900')  # Tăng kích thước cửa sổ
        self.video_items = []
        self.current_video = None
        self.frame = None
        self.frame_imgtk = None
        self.fonts = self.load_fonts()
        
        # UI Variables
        self.font_name = tk.StringVar(value=self.fonts[0] if self.fonts else 'arial')
        self.font_size = tk.IntVar(value=48)
        self.font_color = '#ffffff'
        self.bg_color = '#000000'
        self.text = tk.StringVar()
        self.text_pos = [0.5, 0.8]
        self.brightness = tk.DoubleVar(value=1.0)
        self.contrast = tk.DoubleVar(value=1.0)
        self.rotation = tk.IntVar(value=0)
        self.resize_w = tk.IntVar(value=0)
        self.resize_h = tk.IntVar(value=0)
        self.trim_start_var = tk.DoubleVar(value=0.0)
        self.trim_end_var = tk.DoubleVar(value=0.0)
        self.preview_time = tk.DoubleVar(value=0.0)
        self.preview_slider = None
        self.is_playing = False
        self.play_job = None
        self.audio_file = None
        self.audio_loaded_for = None
        self.audio_channel = None
        self.playback_speed = tk.DoubleVar(value=1.0)
        pygame.mixer.init()
        
        # Text management
        self.selected_text_index = 0
        
        # Drag & Drop
        self.dragging = False
        self.drag_offset = (0, 0)
        
        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress_text = tk.StringVar(value='Sẵn sàng')
        
        # Flag để tránh loop khi update UI
        self.updating_ui = False
        
        # Imported texts storage
        self.imported_texts = []
        
        # Canvas size variables - hỗ trợ nhiều tỷ lệ
        self.canvas_width = 400  # Tăng kích thước canvas
        self.canvas_height = 600  # Tỷ lệ 2:3 phù hợp TikTok
        self.preview_scale = 1.0
        
        self.build_ui()

    def load_fonts(self):
        fonts = []
        if os.path.exists(FONT_DIR):
            for fname in os.listdir(FONT_DIR):
                if fname.lower().endswith('.ttf'):
                    fonts.append(fname[:-4].lower())
        return fonts if fonts else ['arial']

    def build_ui(self):
        # Main container
        main_container = tk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill='both', expand=True)
        
        # Left panel - Video list
        left_panel = tk.Frame(main_container)
        main_container.add(left_panel, width=300)
        
        # Video list controls
        list_controls = tk.Frame(left_panel)
        list_controls.pack(fill='x', pady=5)
        tk.Button(list_controls, text='Thêm Video', command=self.add_videos).pack(side='left', padx=2)
        tk.Button(list_controls, text='Xóa Video', command=self.remove_video).pack(side='left', padx=2)
        tk.Button(list_controls, text='Xóa Tất Cả', command=self.clear_videos).pack(side='left', padx=2)
        
        # Video listbox
        tk.Label(left_panel, text='Danh sách Video:').pack(anchor='w', padx=5)
        list_frame = tk.Frame(left_panel)
        list_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.video_listbox = tk.Listbox(list_frame)
        list_scrollbar = tk.Scrollbar(list_frame, orient='vertical', command=self.video_listbox.yview)
        self.video_listbox.config(yscrollcommand=list_scrollbar.set)
        self.video_listbox.pack(side='left', fill='both', expand=True)
        list_scrollbar.pack(side='right', fill='y')
        self.video_listbox.bind('<<ListboxSelect>>', self.on_video_select)
        
        # Batch operations
        batch_frame = tk.LabelFrame(left_panel, text='Chỉnh Sửa Hàng Loạt')
        batch_frame.pack(fill='x', padx=5, pady=5)
        tk.Button(batch_frame, text='Áp Dụng Cài Đặt Cho Video Hiện Tại', command=self.apply_to_current).pack(fill='x', pady=2)
        tk.Button(batch_frame, text='Áp Dụng Cài Đặt Cho Tất Cả', command=self.apply_to_all).pack(fill='x', pady=2)
        # tk.Button(batch_frame, text='Lưu Cài Đặt Mẫu', command=self.save_template).pack(fill='x', pady=2)
        # tk.Button(batch_frame, text='Tải Cài Đặt Mẫu', command=self.load_template).pack(fill='x', pady=2)
        
        # Text content import
        text_import_frame = tk.LabelFrame(left_panel, text='Import Nội Dung Text')
        text_import_frame.pack(fill='x', padx=5, pady=5)
        tk.Button(text_import_frame, text='Import File TXT', command=self.import_text_file).pack(fill='x', pady=2)
        tk.Button(text_import_frame, text='Áp Dụng Text Theo Thứ Tự', command=self.apply_texts_sequentially).pack(fill='x', pady=2)
        tk.Label(text_import_frame, text='Text đã import:').pack(anchor='w')
        self.imported_texts_listbox = tk.Listbox(text_import_frame, height=4)
        self.imported_texts_listbox.pack(fill='x', pady=2)
        
        # Export
        export_frame = tk.LabelFrame(left_panel, text='Xuất Video')
        export_frame.pack(fill='x', padx=5, pady=5)
        tk.Button(export_frame, text='Xuất Tất Cả Video', command=self.batch_export).pack(fill='x', pady=2)
        
        # Center panel - Preview
        center_panel = tk.Frame(main_container)
        main_container.add(center_panel, width=450)  # Tăng width cho preview
        
        # Top controls
        top_frame = tk.Frame(center_panel)
        top_frame.pack(fill='x', pady=5)
        
        tk.Button(top_frame, text='Xuất Video Hiện Tại', command=self.export_current_video).pack(side='left', padx=5)
        
        # Progress bar
        progress_frame = tk.Frame(top_frame)
        progress_frame.pack(side='right', fill='x', expand=True, padx=10)
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var)
        self.progress_bar.pack(side='top', fill='x')
        self.progress_label = tk.Label(progress_frame, textvariable=self.progress_text, font=('Arial', 8))
        self.progress_label.pack(side='top')
        
        # Video info và aspect ratio controls
        info_frame = tk.Frame(center_panel)
        info_frame.pack(fill='x', pady=5)
        self.info_label = tk.Label(info_frame, text='Chưa chọn video', font=('Arial', 10))
        self.info_label.pack()
        
        # Aspect ratio presets
        ratio_frame = tk.LabelFrame(center_panel, text='Tỷ lệ khung hình')
        ratio_frame.pack(fill='x', padx=5, pady=2)
        
        ratio_buttons = tk.Frame(ratio_frame)
        ratio_buttons.pack(fill='x', pady=2)
        
        tk.Button(ratio_buttons, text='TikTok (9:16)', 
                 command=lambda: self.set_canvas_ratio(9, 16)).pack(side='left', padx=2)
        tk.Button(ratio_buttons, text='Instagram (4:5)', 
                 command=lambda: self.set_canvas_ratio(4, 5)).pack(side='left', padx=2)
        tk.Button(ratio_buttons, text='YouTube (16:9)', 
                 command=lambda: self.set_canvas_ratio(16, 9)).pack(side='left', padx=2)
        tk.Button(ratio_buttons, text='Vuông (1:1)', 
                 command=lambda: self.set_canvas_ratio(1, 1)).pack(side='left', padx=2)
        tk.Button(ratio_buttons, text='Tự động', 
                 command=self.set_auto_ratio).pack(side='left', padx=2)
        
        # Preview area
        preview_frame = tk.LabelFrame(center_panel, text='Xem Trước Video')
        preview_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Canvas container để center canvas
        canvas_container = tk.Frame(preview_frame, bg='black')
        canvas_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(canvas_container, 
                               width=self.canvas_width, 
                               height=self.canvas_height, 
                               bg='black',
                               highlightthickness=0)
        self.canvas.pack(expand=True)
        
        self.canvas.bind('<Button-1>', self.start_drag)
        self.canvas.bind('<B1-Motion>', self.do_drag)
        self.canvas.bind('<ButtonRelease-1>', self.stop_drag)
        
        # Right panel - Controls
        right_panel = tk.Frame(main_container)
        main_container.add(right_panel, width=400)  # Tăng width cho controls
        
        # Scrollable controls
        ctrl_canvas = tk.Canvas(right_panel)
        ctrl_scrollbar = ttk.Scrollbar(right_panel, orient="vertical", command=ctrl_canvas.yview)
        scrollable_frame = ttk.Frame(ctrl_canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: ctrl_canvas.configure(scrollregion=ctrl_canvas.bbox("all"))
        )
        
        ctrl_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        ctrl_canvas.configure(yscrollcommand=ctrl_scrollbar.set)
        
        ctrl_canvas.pack(side="left", fill="both", expand=True)
        ctrl_scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel to scroll
        def _on_mousewheel(event):
            ctrl_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        ctrl_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        self.build_controls(scrollable_frame)

    def set_canvas_ratio(self, width_ratio, height_ratio):
        """Đặt tỷ lệ canvas theo preset"""
        # Tính toán kích thước canvas dựa trên tỷ lệ
        max_width = 400
        max_height = 600
        
        # Tính kích thước dựa trên tỷ lệ
        if width_ratio >= height_ratio:  # Landscape hoặc vuông
            self.canvas_width = max_width
            self.canvas_height = int((max_width * height_ratio) / width_ratio)
        else:  # Portrait
            self.canvas_height = max_height
            self.canvas_width = int((max_height * width_ratio) / height_ratio)
        
        # Đảm bảo kích thước tối thiểu
        self.canvas_width = max(200, self.canvas_width)
        self.canvas_height = max(200, self.canvas_height)
        
        # Cập nhật canvas
        self.canvas.config(width=self.canvas_width, height=self.canvas_height)
        self.update_preview()

    def set_auto_ratio(self):
        """Tự động đặt tỷ lệ theo video hiện tại"""
        if not self.current_video or not self.current_video.video_info:
            messagebox.showwarning('Cảnh báo', 'Chưa chọn video!')
            return
        
        video_width, video_height = self.current_video.video_info['size']
        
        # Tính tỷ lệ video
        video_ratio = video_width / video_height
        
        # Đặt kích thước canvas theo tỷ lệ video
        max_dimension = 600
        if video_ratio >= 1:  # Landscape
            self.canvas_width = max_dimension
            self.canvas_height = int(max_dimension / video_ratio)
        else:  # Portrait
            self.canvas_height = max_dimension
            self.canvas_width = int(max_dimension * video_ratio)
        
        # Đảm bảo kích thước tối thiểu
        self.canvas_width = max(200, self.canvas_width)
        self.canvas_height = max(200, self.canvas_height)
        
        self.canvas.config(width=self.canvas_width, height=self.canvas_height)
        self.update_preview()

    def calculate_fit_scale(self, video_width, video_height):
        """Tính toán scale để fit video vào canvas"""
        canvas_ratio = self.canvas_width / self.canvas_height
        video_ratio = video_width / video_height
        
        if video_ratio > canvas_ratio:
            # Video rộng hơn, fit theo width
            scale = self.canvas_width / video_width
        else:
            # Video cao hơn, fit theo height
            scale = self.canvas_height / video_height
        
        return scale

    def build_controls(self, parent):
        # Video Effects
        effects_frame = tk.LabelFrame(parent, text='Hiệu Ứng Video')
        effects_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Label(effects_frame, text='Độ sáng').pack(anchor='w')
        self.brightness_scale = tk.Scale(effects_frame, from_=0.1, to=3, resolution=0.1, orient='horizontal', 
                variable=self.brightness, command=lambda e: self.on_setting_change())
        self.brightness_scale.pack(fill='x')
        
        tk.Label(effects_frame, text='Tương phản').pack(anchor='w')
        self.contrast_scale = tk.Scale(effects_frame, from_=0.1, to=3, resolution=0.1, orient='horizontal', 
                variable=self.contrast, command=lambda e: self.on_setting_change())
        self.contrast_scale.pack(fill='x')
        
        tk.Label(effects_frame, text='Xoay').pack(anchor='w')
        self.rotation_combo = ttk.Combobox(effects_frame, values=[0, 90, 180, 270], 
                                     textvariable=self.rotation, state='readonly', width=10)
        self.rotation_combo.pack(fill='x')
        self.rotation_combo.bind('<<ComboboxSelected>>', lambda e: self.on_setting_change())
        
        # Size
        size_frame = tk.LabelFrame(parent, text='Kích Thước')
        size_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Label(size_frame, text='Chiều rộng (px)').pack(anchor='w')
        self.resize_w_entry = tk.Entry(size_frame, textvariable=self.resize_w)
        self.resize_w_entry.pack(fill='x')
        tk.Label(size_frame, text='Chiều cao (px)').pack(anchor='w')
        self.resize_h_entry = tk.Entry(size_frame, textvariable=self.resize_h)
        self.resize_h_entry.pack(fill='x')
        
        # Text Overlay
        text_frame = tk.LabelFrame(parent, text='Chèn Nhiều Đoạn Chữ')
        text_frame.pack(fill='x', padx=5, pady=5)
        # Listbox chọn đoạn text
        tk.Label(text_frame, text='Các đoạn text:').pack(anchor='w')
        self.texts_listbox = tk.Listbox(text_frame, height=3)
        self.texts_listbox.pack(fill='x')
        self.texts_listbox.bind('<<ListboxSelect>>', self.on_text_select)
        btn_frame = tk.Frame(text_frame)
        btn_frame.pack(fill='x', pady=2)
        tk.Button(btn_frame, text='Thêm đoạn', command=self.add_text_segment).pack(side='left', padx=2)
        tk.Button(btn_frame, text='Xóa đoạn', command=self.delete_text_segment).pack(side='left', padx=2)
        # Trường chỉnh sửa đoạn text
        tk.Label(text_frame, text='Nội dung').pack(anchor='w')
        self.text_widget = tk.Text(text_frame, height=3, wrap='word')
        self.text_widget.pack(fill='x')
        self.text_widget.bind('<KeyRelease>', lambda e: self.on_text_change())
        tk.Label(text_frame, text='Font chữ').pack(anchor='w')
        self.font_combo = ttk.Combobox(text_frame, values=self.fonts, state='readonly')
        self.font_combo.pack(fill='x')
        self.font_combo.bind('<<ComboboxSelected>>', lambda e: self.on_text_change())
        tk.Label(text_frame, text='Cỡ chữ').pack(anchor='w')
        self.font_size_entry = tk.Entry(text_frame)
        self.font_size_entry.pack(fill='x')
        self.font_size_entry.bind('<KeyRelease>', lambda e: self.on_text_change())
        color_frame = tk.Frame(text_frame)
        color_frame.pack(fill='x', pady=5)
        tk.Button(color_frame, text='Màu chữ', command=self.choose_font_color).pack(side='left', fill='x', expand=True, padx=(0,2))
        tk.Button(color_frame, text='Màu nền', command=self.choose_bg_color).pack(side='left', fill='x', expand=True, padx=(2,0))
        
        # Quick apply imported text
        if hasattr(self, 'imported_texts_listbox'):  # Kiểm tra xem đã tạo listbox chưa
            quick_apply_frame = tk.Frame(text_frame)
            quick_apply_frame.pack(fill='x', pady=2)
            tk.Button(quick_apply_frame, text='Áp Text Đã Chọn', command=self.apply_specific_text_to_video).pack(fill='x')
        
        # Trim controls
        trim_frame = tk.LabelFrame(parent, text='Cắt Video (Trim)')
        trim_frame.pack(fill='x', padx=5, pady=5)
        tk.Label(trim_frame, text='Bắt đầu (giây)').pack(anchor='w')
        self.trim_start_entry = tk.Entry(trim_frame, textvariable=self.trim_start_var)
        self.trim_start_entry.pack(fill='x')
        tk.Label(trim_frame, text='Kết thúc (giây)').pack(anchor='w')
        self.trim_end_entry = tk.Entry(trim_frame, textvariable=self.trim_end_var)
        self.trim_end_entry.pack(fill='x')
        self.trim_start_var.trace_add('write', lambda *a: self.on_trim_change())
        self.trim_end_var.trace_add('write', lambda *a: self.on_trim_change())
        
        # Preview slider
        preview_frame = tk.LabelFrame(parent, text='Tua nhanh xem trước')
        preview_frame.pack(fill='x', padx=5, pady=5)
        self.preview_slider = tk.Scale(preview_frame, from_=0, to=0, orient='horizontal', resolution=0.1, variable=self.preview_time, command=self.on_preview_time_change)
        self.preview_slider.pack(fill='x')
        self.preview_time_label = tk.Label(preview_frame, text='0.0s')
        self.preview_time_label.pack(anchor='e')
        # Play/Pause buttons
        playpause_frame = tk.Frame(preview_frame)
        playpause_frame.pack(fill='x', pady=2)
        self.play_btn = tk.Button(playpause_frame, text='▶ Xem thử', command=self.play_preview)
        self.play_btn.pack(side='left', padx=2)
        self.pause_btn = tk.Button(playpause_frame, text='⏸ Dừng', command=self.pause_preview, state='disabled')
        self.pause_btn.pack(side='left', padx=2)
        # Playback speed
        tk.Label(playpause_frame, text='Tốc độ:').pack(side='left', padx=(10,0))
        self.speed_combo = ttk.Combobox(playpause_frame, values=[0.25, 0.5, 1.0, 1.5, 2.0], textvariable=self.playback_speed, width=4, state='readonly')
        self.speed_combo.pack(side='left')
        self.speed_combo.set(1.0)
        self.speed_combo.bind('<<ComboboxSelected>>', lambda e: self.on_speed_change())
        
        # Bind events
        for var in [self.text, self.font_size, self.resize_w, self.resize_h]:
            var.trace_add('write', lambda *a: self.on_setting_change())

    def add_videos(self):
        paths = filedialog.askopenfilenames(
            title='Chọn Video',
            filetypes=[('Video files', '*.mp4 *.avi *.mov *.mkv *.wmv *.flv')]
        )
        for path in paths:
            if path not in [item.path for item in self.video_items]:
                video_item = VideoItem(path)
                if video_item.video_info:  # Only add if video loads successfully
                    self.video_items.append(video_item)
                    self.video_listbox.insert('end', video_item.name)
        
        if self.video_items and not self.current_video:
            self.video_listbox.selection_set(0)
            self.on_video_select(None)

    def remove_video(self):
        selection = self.video_listbox.curselection()
        if selection:
            index = selection[0]
            self.video_listbox.delete(index)
            del self.video_items[index]
            if self.video_items:
                new_index = min(index, len(self.video_items) - 1)
                self.video_listbox.selection_set(new_index)
                self.on_video_select(None)
            else:
                self.current_video = None
                self.update_preview()

    def clear_videos(self):
        if messagebox.askyesno('Xác nhận', 'Xóa tất cả video khỏi danh sách?'):
            self.video_items.clear()
            self.video_listbox.delete(0, 'end')
            self.current_video = None
            self.update_preview()

    def on_video_select(self, event):
        # Lưu settings hiện tại trước khi chuyển video
        if self.current_video and not self.updating_ui:
            self.save_current_settings()
        
        selection = self.video_listbox.curselection()
        if selection and self.video_items:
            index = selection[0]
            self.current_video = self.video_items[index]
            self.load_video_settings()  # Này sẽ set updating_ui = True
            self.update_preview()
            self.pause_preview()
            # reset audio
            self.audio_loaded_for = None
            self.audio_file = None

    def on_preview_time_change(self, val):
        self.pause_preview()
        try:
            pygame.mixer.music.stop()
        except:
            pass
        self.preview_time_label.config(text=f'{float(val):.1f}s')
        self.update_preview()

    def on_text_change(self):
        if self.updating_ui:
            return
        # Lấy text từ widget, thay \n thành \n thực sự
        raw = self.text_widget.get('1.0', 'end-1c')
        self.text.set(raw.replace('\\n', '\n'))
        self.save_current_text_settings()
        self.save_current_settings()
        self.update_preview()

    def save_current_settings(self):
        if self.current_video and not self.updating_ui:
            self.save_current_text_settings()
            self.current_video.settings.update({
                'brightness': self.brightness.get(),
                'contrast': self.contrast.get(),
                'rotation': self.rotation.get(),
                'resize_w': self.resize_w.get(),
                'resize_h': self.resize_h.get(),
                'trim_start': self.trim_start_var.get(),
                'trim_end': self.trim_end_var.get(),
            })

    def load_video_settings(self):
        if not self.current_video:
            return
            
        # Đặt flag để tránh trigger các event khi update UI
        self.updating_ui = True
        
        try:
            settings = self.current_video.settings
            
            # Cập nhật các giá trị UI
            self.brightness.set(settings['brightness'])
            self.contrast.set(settings['contrast'])
            self.rotation.set(settings['rotation'])
            self.resize_w.set(settings['resize_w'])
            self.resize_h.set(settings['resize_h'])
            self.trim_start_var.set(settings.get('trim_start', 0.0))
            
            # Xử lý trim_end
            duration = self.current_video.video_info['duration'] if self.current_video and self.current_video.video_info else 0.0
            trim_end = settings.get('trim_end', 0.0)
            if trim_end == 0.0:
                self.trim_end_var.set(duration)
            else:
                self.trim_end_var.set(trim_end)
            
            # Text settings
            self.selected_text_index = 0
            self.update_texts_listbox()
            self.load_text_settings()
            
            # Cập nhật slider preview
            if self.current_video.video_info:
                self.preview_slider.config(to=duration)
                self.preview_time.set(0.0)
            
            # Cập nhật info label với thông tin chi tiết
            info_text = f"{self.current_video.name}"
            if self.current_video.video_info:
                size = self.current_video.video_info['size']
                ratio = size[0] / size[1]
                aspect_str = self.get_aspect_ratio_string(ratio)
                info_text += f" - {size[0]}x{size[1]} ({aspect_str}) - {duration:.1f}s"
            self.info_label.config(text=info_text)
            
        finally:
            # Luôn reset flag
            self.updating_ui = False

    def get_aspect_ratio_string(self, ratio):
        """Chuyển đổi tỷ lệ thành chuỗi mô tả"""
        if abs(ratio - 16/9) < 0.1:
            return "16:9"
        elif abs(ratio - 9/16) < 0.1:
            return "9:16"
        elif abs(ratio - 4/5) < 0.1:
            return "4:5"
        elif abs(ratio - 1) < 0.1:
            return "1:1"
        elif abs(ratio - 4/3) < 0.1:
            return "4:3"
        elif abs(ratio - 3/4) < 0.1:
            return "3:4"
        else:
            return f"{ratio:.2f}:1"

    def on_setting_change(self):
        if self.updating_ui:
            return
        # Lưu settings khi có thay đổi trên UI
        self.save_current_settings()
        self.update_preview()

    def on_trim_change(self):
        if self.updating_ui:
            return
        # Đảm bảo trim_end > trim_start và không vượt quá duration
        if self.current_video and self.current_video.video_info:
            duration = self.current_video.video_info['duration']
            start = max(0.0, min(self.trim_start_var.get(), duration))
            end = max(start, min(self.trim_end_var.get(), duration))
            self.trim_start_var.set(start)
            self.trim_end_var.set(end)
            self.save_current_settings()
            self.update_preview()

    def apply_to_all(self):
        if not self.current_video:
            messagebox.showwarning('Cảnh báo', 'Vui lòng chọn video để lấy cài đặt mẫu!')
            return
        if messagebox.askyesno('Xác nhận', 'Áp dụng cài đặt hiện tại cho tất cả video?'):
            # Lưu settings hiện tại trước
            self.save_current_settings()
            current_settings = copy.deepcopy(self.current_video.settings)
            for video_item in self.video_items:
                if video_item != self.current_video:
                    # Giữ nguyên kích thước gốc của từng video nếu khác
                    if video_item.video_info:
                        current_settings['resize_w'] = video_item.video_info['size'][0]
                        current_settings['resize_h'] = video_item.video_info['size'][1]
                        if current_settings['trim_end'] == self.current_video.video_info['duration']:
                            current_settings['trim_end'] = video_item.video_info['duration']
                        if current_settings['trim_start'] > current_settings['trim_end']:
                            current_settings['trim_start'] = 0.0
                    video_item.settings = copy.deepcopy(current_settings)
            messagebox.showinfo('Thông báo', 'Đã áp dụng cài đặt cho tất cả video!')

    def apply_to_current(self):
        self.save_current_settings()
        messagebox.showinfo('Thông báo', 'Đã áp dụng cài đặt cho video hiện tại!')

    def save_template(self):
        if not self.current_video:
            messagebox.showwarning('Cảnh báo', 'Vui lòng chọn video để lưu cài đặt!')
            return
        
        # Lưu settings hiện tại trước
        self.save_current_settings()
        
        path = filedialog.asksaveasfilename(
            defaultextension='.json',
            filetypes=[('JSON files', '*.json')]
        )
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(self.current_video.settings, f, indent=2, ensure_ascii=False)
                messagebox.showinfo('Thành công', 'Đã lưu cài đặt mẫu!')
            except Exception as e:
                messagebox.showerror('Lỗi', f'Không thể lưu file: {e}')

    def load_template(self):
        path = filedialog.askopenfilename(filetypes=[('JSON files', '*.json')])
        if path:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                
                if messagebox.askyesno('Xác nhận', 'Áp dụng cài đặt mẫu cho tất cả video?'):
                    for video_item in self.video_items:
                        video_item.settings.update(settings)
                    if self.current_video:
                        self.load_video_settings()
                        self.update_preview()
                    messagebox.showinfo('Thành công', 'Đã tải và áp dụng cài đặt mẫu!')
            except Exception as e:
                messagebox.showerror('Lỗi', f'Không thể tải file: {e}')

    def get_preview_frame(self):
        if not self.current_video or not self.current_video.video_info:
            return None
        cap = cv2.VideoCapture(self.current_video.path)
        # Lấy frame tại thời điểm preview_time
        time_sec = self.preview_time.get()
        fps = self.current_video.video_info['fps']
        frame_number = int(time_sec * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        cap.release()
        return frame if ret else None

    def apply_effects(self, frame, settings):
        # Brightness & contrast
        brightness = settings['brightness']
        contrast = settings['contrast']
        frame = frame.astype(np.float32) * brightness
        frame = (frame - 128) * contrast + 128
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        
        # Rotation
        rot = settings['rotation']
        if rot == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif rot == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif rot == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        
        # Resize
        w, h = settings['resize_w'], settings['resize_h']
        if w > 0 and h > 0:
            frame = cv2.resize(frame, (w, h))
        
        # Text overlay
        frame = self.apply_text_overlay(frame, settings)
        return frame

    def apply_text_overlay(self, frame, settings):
        texts = settings.get('texts', [])
        if not texts:
            return frame
        img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        for t in texts:
            text = t['text'].strip()
            if not text:
                continue
            font_name = t['font_name']
            font_size = t['font_size']
            font_color = t['font_color']
            bg_color = t['bg_color']
            x_ratio, y_ratio = t['text_pos']
            font_path = os.path.join(FONT_DIR, f"{font_name.lower()}.ttf")
            font = None
            if os.path.exists(font_path):
                try:
                    font = ImageFont.truetype(font_path, font_size)
                except Exception as e:
                    print(f"Could not load font {font_path}: {e}")
            if font is None:
                try:
                    if os.name == 'nt':
                        font = ImageFont.truetype("arial.ttf", font_size)
                    else:
                        font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", font_size)
                except:
                    font = ImageFont.load_default()
            try:
                bbox = draw.textbbox((0, 0), text, font=font)
                text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            except:
                text_w, text_h = draw.textsize(text, font=font)
            w, h = img_pil.size
            x = int(x_ratio * w)
            y = int(y_ratio * h)
            x = max(text_w//2, min(w-text_w//2, x))
            y = max(text_h//2, min(h-text_h//2, y))
            x = x - text_w//2
            y = y - text_h//2
            x = max(10, min(w - text_w - 10, x))
            y = max(5, min(h - text_h - 5, y))
            padding = 10
            try:
                draw.rectangle([x-padding, y-5, x+text_w+padding, y+text_h+5], fill=bg_color)
            except:
                draw.rectangle([x-padding, y-5, x+text_w+padding, y+text_h+5], fill='#000000')
            try:
                draw.text((x, y), text, font=font, fill=font_color)
            except:
                draw.text((x, y), text, font=font, fill='#ffffff')
        frame_with_text = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        return frame_with_text

    def update_preview(self):
        if not self.current_video:
            self.canvas.delete('all')
            self.canvas.create_text(self.canvas_width//2, self.canvas_height//2, 
                                  text='Chưa chọn video', fill='white', font=('Arial', 16))
            return
        
        frame = self.get_preview_frame()
        if frame is None:
            return
        
        # Áp dụng effects
        frame = self.apply_effects(frame, self.current_video.settings)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Tính toán scale để fit vào canvas
        h, w, _ = frame.shape
        scale = self.calculate_fit_scale(w, h)
        
        # Resize frame theo scale
        display_w = int(w * scale)
        display_h = int(h * scale)
        frame_resized = cv2.resize(frame, (display_w, display_h))
        
        # Lưu thông tin để sử dụng cho drag
        self.preview_scale = scale
        self.display_frame_size = (display_w, display_h)
        self.frame = frame_resized
        
        # Hiển thị trên canvas
        img = Image.fromarray(frame_resized)
        self.frame_imgtk = ImageTk.PhotoImage(img)
        self.canvas.delete('all')
        
        # Center image trong canvas
        canvas_center_x = self.canvas_width // 2
        canvas_center_y = self.canvas_height // 2
        self.canvas.create_image(canvas_center_x, canvas_center_y, image=self.frame_imgtk)
        
        # Vẽ khung drag cho text
        self.draw_text_drag_area()

    def draw_text_drag_area(self):
        if not hasattr(self, 'frame') or self.frame is None:
            return
            
        settings = self.current_video.settings
        texts = settings.get('texts', [])
        
        for idx, t in enumerate(texts):
            text = t['text'].strip()
            if not text:
                continue
                
            # Lấy thông tin text
            font_name = t['font_name']
            font_size = t['font_size']
            text_pos = t['text_pos']
            
            # Load font để tính kích thước
            font_path = os.path.join(FONT_DIR, f"{font_name.lower()}.ttf")
            if not os.path.exists(font_path):
                font_path = os.path.join(FONT_DIR, "arial.ttf")
            try:
                font = ImageFont.truetype(font_path, int(font_size * self.preview_scale))
            except:
                font = ImageFont.load_default()
            
            # Tạo image tạm để tính kích thước text
            temp_img = Image.fromarray(self.frame)
            draw = ImageDraw.Draw(temp_img)
            
            try:
                bbox = draw.textbbox((0, 0), text, font=font)
                text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            except:
                text_w, text_h = draw.textsize(text, font=font)
            
            # Tính vị trí text trên canvas
            display_w, display_h = self.display_frame_size
            text_x_on_frame = int(text_pos[0] * display_w)
            text_y_on_frame = int(text_pos[1] * display_h)
            
            # Convert sang tọa độ canvas
            canvas_center_x = self.canvas_width // 2
            canvas_center_y = self.canvas_height // 2
            frame_left = canvas_center_x - display_w // 2
            frame_top = canvas_center_y - display_h // 2
            
            canvas_x = frame_left + text_x_on_frame
            canvas_y = frame_top + text_y_on_frame
            
            # Vẽ khung drag
            padding = 10
            x0 = canvas_x - text_w//2 - padding
            y0 = canvas_y - text_h//2 - 5
            x1 = canvas_x + text_w//2 + padding
            y1 = canvas_y + text_h//2 + 5
            
            color = 'red' if idx == self.selected_text_index else 'orange'
            self.canvas.create_rectangle(x0, y0, x1, y1, outline=color, width=2, tags='drag_area')

    def choose_font_color(self):
        color = colorchooser.askcolor(title='Chọn màu chữ', initialcolor=self.font_color)
        if color[1]:
            self.font_color = color[1]
            self.on_setting_change()

    def choose_bg_color(self):
        color = colorchooser.askcolor(title='Chọn màu nền', initialcolor=self.bg_color)
        if color[1]:
            self.bg_color = color[1]
            self.on_setting_change()

    def start_drag(self, event):
        if not self.current_video or not hasattr(self, 'frame') or self.frame is None:
            return
            
        # Kéo đoạn text đang chọn
        texts = self.current_video.settings['texts']
        if self.selected_text_index >= len(texts):
            return
            
        t = texts[self.selected_text_index]
        
        # Tính tọa độ text trên canvas
        display_w, display_h = self.display_frame_size
        text_x_on_frame = int(t['text_pos'][0] * display_w)
        text_y_on_frame = int(t['text_pos'][1] * display_h)
        
        canvas_center_x = self.canvas_width // 2
        canvas_center_y = self.canvas_height // 2
        frame_left = canvas_center_x - display_w // 2
        frame_top = canvas_center_y - display_h // 2
        
        canvas_text_x = frame_left + text_x_on_frame
        canvas_text_y = frame_top + text_y_on_frame
        
        # Kiểm tra click có gần text không
        if abs(event.x - canvas_text_x) <= 50 and abs(event.y - canvas_text_y) <= 30:
            self.dragging = True
            self.drag_offset = (event.x - canvas_text_x, event.y - canvas_text_y)

    def do_drag(self, event):
        if not self.dragging or not self.current_video or not hasattr(self, 'display_frame_size'):
            return
            
        texts = self.current_video.settings['texts']
        if self.selected_text_index >= len(texts):
            return
            
        t = texts[self.selected_text_index]
        
        # Tính tọa độ mới
        display_w, display_h = self.display_frame_size
        canvas_center_x = self.canvas_width // 2
        canvas_center_y = self.canvas_height // 2
        frame_left = canvas_center_x - display_w // 2
        frame_top = canvas_center_y - display_h // 2
        
        # Tọa độ text trên frame
        frame_x = event.x - frame_left - self.drag_offset[0]
        frame_y = event.y - frame_top - self.drag_offset[1]
        
        # Convert sang tỷ lệ 0-1
        new_x_ratio = max(0, min(1, frame_x / display_w))
        new_y_ratio = max(0, min(1, frame_y / display_h))
        
        t['text_pos'][0] = new_x_ratio
        t['text_pos'][1] = new_y_ratio
        self.text_pos = t['text_pos'].copy()
        
        self.update_preview()

    def stop_drag(self, event):
        self.dragging = False

    def ensure_audio(self):
        if not self.current_video:
            return None
        if self.audio_loaded_for == self.current_video.path and self.audio_file and os.path.exists(self.audio_file):
            return self.audio_file
        # Trích xuất audio ra file tạm
        try:
            clip = VideoFileClip(self.current_video.path)
            fd, audio_path = tempfile.mkstemp(suffix='.wav')
            os.close(fd)
            clip.audio.write_audiofile(audio_path, verbose=False, logger=None)
            self.audio_file = audio_path
            self.audio_loaded_for = self.current_video.path
            clip.close()
            return self.audio_file
        except Exception as e:
            print(f"Không thể trích xuất audio: {e}")
            return None

    def play_preview(self):
        if not self.current_video or not self.current_video.video_info:
            return
        self.is_playing = True
        self.play_btn.config(state='disabled')
        self.pause_btn.config(state='normal')
        # Phát audio
        audio_path = self.ensure_audio()
        if audio_path:
            try:
                pygame.mixer.music.load(audio_path)
                start_time = self.preview_time.get()
                speed = self.playback_speed.get()
                pygame.mixer.music.play(start= start_time)
                pygame.mixer.music.set_volume(1.0)
                # pygame không hỗ trợ thay đổi tốc độ phát trực tiếp, chỉ phát ở tốc độ 1x
            except Exception as e:
                print(f"Không thể phát audio: {e}")
        self._play_next_frame()

    def _play_next_frame(self):
        if not self.is_playing:
            return
        duration = self.current_video.video_info['duration']
        fps = self.current_video.video_info['fps']
        cur_time = self.preview_time.get()
        speed = self.playback_speed.get()
        step = (1.0 / max(fps, 10)) * (1.0 / speed)
        next_time = cur_time + (1.0 / fps) * speed
        if next_time > duration:
            self.pause_preview()
            return
        self.preview_time.set(next_time)
        self.update_preview()
        self.play_job = self.root.after(int(1000 * step), self._play_next_frame)

    def pause_preview(self):
        self.is_playing = False
        self.play_btn.config(state='normal')
        self.pause_btn.config(state='disabled')
        if self.play_job:
            self.root.after_cancel(self.play_job)
            self.play_job = None
        try:
            pygame.mixer.music.stop()
        except:
            pass

    def on_speed_change(self):
        if self.is_playing:
            self.pause_preview()
            self.play_preview()

    def export_current_video(self):
        if not self.current_video:
            messagebox.showerror('Lỗi', 'Chưa chọn video!')
            return
        
        # Lưu settings hiện tại trước khi export
        self.save_current_settings()
        
        save_path = filedialog.asksaveasfilename(
            defaultextension='.mp4',
            filetypes=[('MP4 Video', '*.mp4')]
        )
        if save_path:
            threading.Thread(target=self._export_video, 
                           args=(self.current_video, save_path), daemon=True).start()

    def batch_export(self):
        if not self.video_items:
            messagebox.showerror('Lỗi', 'Không có video nào để xuất!')
            return
        
        # Lưu settings hiện tại trước khi batch export
        self.save_current_settings()
        
        folder = filedialog.askdirectory(title='Chọn thư mục lưu video')
        if folder:
            threading.Thread(target=self._batch_export, args=(folder,), daemon=True).start()

    def _export_video(self, video_item, save_path):
        try:
            self.progress_text.set(f'Đang xuất: {video_item.name}')
            self.progress_var.set(0)
            
            clip = VideoFileClip(video_item.path)
            settings = video_item.settings
            
            # Cắt video nếu cần
            trim_start = settings.get('trim_start', 0.0)
            trim_end = settings.get('trim_end', 0.0)
            if trim_end > trim_start and trim_end <= clip.duration:
                clip = clip.subclip(trim_start, trim_end)
            
            # Apply transformations using fl_image for all effects including text
            def apply_all_effects(frame):
                return self.apply_effects(frame, settings)
            
            processed_clip = clip.fl_image(apply_all_effects)
            
            self.progress_var.set(60)
            
            # Export video
            processed_clip.write_videofile(
                save_path,
                codec='libx264',
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True,
                verbose=False,
                logger=None
            )
            
            self.progress_var.set(100)
            self.progress_text.set('Hoàn thành!')
            messagebox.showinfo('Thành công', f'Đã xuất video: {os.path.basename(save_path)}')
            
        except Exception as e:
            self.progress_var.set(0)
            self.progress_text.set('Lỗi!')
            messagebox.showerror('Lỗi', f'Lỗi khi xuất video: {e}')
        finally:
            try:
                clip.close()
                if 'processed_clip' in locals():
                    processed_clip.close()
            except:
                pass

    def _batch_export(self, folder):
        try:
            total_videos = len(self.video_items)
            for i, video_item in enumerate(self.video_items):
                self.progress_text.set(f'Đang xuất {i+1}/{total_videos}: {video_item.name}')
                self.progress_var.set((i / total_videos) * 100)
                
                # Generate output filename
                name, ext = os.path.splitext(video_item.name)
                output_path = os.path.join(folder, f"{name}_edited{ext}")
                
                # Ensure unique filename
                counter = 1
                while os.path.exists(output_path):
                    output_path = os.path.join(folder, f"{name}_edited_{counter}{ext}")
                    counter += 1
                
                # Export video
                self._export_single_video_sync(video_item, output_path)
                self.progress_var.set(((i + 1) / total_videos) * 100)
            
            self.progress_text.set('Hoàn thành tất cả!')
            messagebox.showinfo('Thành công', f'Đã xuất {total_videos} video thành công!')
            
        except Exception as e:
            self.progress_var.set(0)
            self.progress_text.set('Lỗi!')
            messagebox.showerror('Lỗi', f'Lỗi khi xuất video hàng loạt: {e}')

    def _export_single_video_sync(self, video_item, save_path):
        """Export single video synchronously for batch processing"""
        clip = None
        processed_clip = None
        try:
            clip = VideoFileClip(video_item.path)
            settings = video_item.settings
            
            # Cắt video nếu cần
            trim_start = settings.get('trim_start', 0.0)
            trim_end = settings.get('trim_end', 0.0)
            if trim_end > trim_start and trim_end <= clip.duration:
                clip = clip.subclip(trim_start, trim_end)
            
            # Apply all transformations using fl_image
            def apply_all_effects(frame):
                return self.apply_effects(frame, settings)
            
            processed_clip = clip.fl_image(apply_all_effects)
            
            # Export video
            processed_clip.write_videofile(
                save_path,
                codec='libx264',
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True,
                verbose=False,
                logger=None
            )
            
        finally:
            if clip:
                clip.close()
            if processed_clip and processed_clip != clip:
                processed_clip.close()

    def add_text_segment(self):
        if not self.current_video:
            return
        self.save_current_text_settings()
        self.current_video.settings['texts'].append({
            'text': '',
            'font_name': self.fonts[0] if self.fonts else 'arial',
            'font_size': 48,
            'font_color': '#ffffff',
            'bg_color': '#000000',
            'text_pos': [0.5, 0.8]
        })
        self.selected_text_index = len(self.current_video.settings['texts']) - 1
        self.update_texts_listbox()
        self.load_text_settings()
        self.on_setting_change()

    def delete_text_segment(self):
        if not self.current_video:
            return
        texts = self.current_video.settings['texts']
        if len(texts) <= 1:
            messagebox.showwarning('Cảnh báo', 'Phải có ít nhất 1 đoạn text!')
            return
        idx = self.selected_text_index
        del texts[idx]
        self.selected_text_index = max(0, idx - 1)
        self.update_texts_listbox()
        self.load_text_settings()
        self.on_setting_change()

    def update_texts_listbox(self):
        if not self.current_video:
            return
        self.texts_listbox.delete(0, 'end')
        for i, t in enumerate(self.current_video.settings['texts']):
            preview = t['text'].replace('\n', ' ')[:15]
            self.texts_listbox.insert('end', f"{i+1}: {preview}")
        self.texts_listbox.selection_clear(0, 'end')
        self.texts_listbox.selection_set(self.selected_text_index)

    def on_text_select(self, event):
        if self.updating_ui:
            return
        idxs = self.texts_listbox.curselection()
        if idxs:
            self.save_current_text_settings()
            self.selected_text_index = idxs[0]
            self.load_text_settings()
            self.on_setting_change()

    def load_text_settings(self):
        if not self.current_video:
            return
            
        # Đặt flag để tránh trigger events
        old_updating = self.updating_ui
        self.updating_ui = True
        
        try:
            texts = self.current_video.settings['texts']
            if self.selected_text_index >= len(texts):
                self.selected_text_index = 0
                
            t = texts[self.selected_text_index]
            
            self.text_widget.delete('1.0', 'end')
            self.text_widget.insert('1.0', t['text'])
            self.font_combo.set(t['font_name'])
            self.font_size_entry.delete(0, 'end')
            self.font_size_entry.insert(0, str(t['font_size']))
            self.font_color = t['font_color']
            self.bg_color = t['bg_color']
            self.text_pos = t['text_pos'].copy()
        finally:
            self.updating_ui = old_updating

    def save_current_text_settings(self):
        if not self.current_video or self.updating_ui:
            return
        texts = self.current_video.settings['texts']
        if self.selected_text_index >= len(texts):
            return
            
        t = texts[self.selected_text_index]
        t['text'] = self.text_widget.get('1.0', 'end-1c').replace('\\n', '\n')
        t['font_name'] = self.font_combo.get()
        try:
            t['font_size'] = int(self.font_size_entry.get())
        except:
            t['font_size'] = 48
        t['font_color'] = self.font_color
        t['bg_color'] = self.bg_color
        t['text_pos'] = self.text_pos.copy()

    def import_text_file(self):
        """Import nội dung từ file txt"""
        file_path = filedialog.askopenfilename(
            title='Chọn file TXT chứa nội dung',
            filetypes=[('Text files', '*.txt'), ('All files', '*.*')]
        )
        
        if not file_path:
            return
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Tách nội dung theo dòng trống hoặc dấu phân cách
            texts = []
            current_text = []
            
            for line in content.split('\n'):
                line = line.strip()
                if line == '':
                    if current_text:
                        texts.append('\n'.join(current_text))
                        current_text = []
                elif line.startswith('---') or line.startswith('==='):
                    # Dấu phân cách đặc biệt
                    if current_text:
                        texts.append('\n'.join(current_text))
                        current_text = []
                else:
                    current_text.append(line)
            
            # Thêm đoạn cuối nếu có
            if current_text:
                texts.append('\n'.join(current_text))
            
            # Lọc bỏ text rỗng
            texts = [t.strip() for t in texts if t.strip()]
            
            if not texts:
                messagebox.showwarning('Cảnh báo', 'Không tìm thấy nội dung hợp lệ trong file!')
                return
            
            self.imported_texts = texts
            self.update_imported_texts_listbox()
            
            messagebox.showinfo('Thành công', f'Đã import {len(texts)} đoạn text từ file!')
            
        except Exception as e:
            messagebox.showerror('Lỗi', f'Không thể đọc file: {e}')

    def update_imported_texts_listbox(self):
        """Cập nhật listbox hiển thị các text đã import"""
        self.imported_texts_listbox.delete(0, 'end')
        for i, text in enumerate(self.imported_texts):
            preview = text.replace('\n', ' ')[:30] + ('...' if len(text) > 30 else '')
            self.imported_texts_listbox.insert('end', f"{i+1}: {preview}")

    def apply_texts_sequentially(self):
        """Áp dụng các text đã import cho các video theo thứ tự"""
        if not self.imported_texts:
            messagebox.showwarning('Cảnh báo', 'Chưa import text nào! Vui lòng import file txt trước.')
            return
            
        if not self.video_items:
            messagebox.showwarning('Cảnh báo', 'Chưa có video nào! Vui lòng thêm video trước.')
            return
        
        # Hiển thị dialog xác nhận với thông tin chi tiết
        confirm_msg = f"""Áp dụng text cho video:
- Số lượng video: {len(self.video_items)}
- Số lượng text: {len(self.imported_texts)}

Cách áp dụng:
- Video 1 → Text 1
- Video 2 → Text 2
- ...

Nếu có nhiều video hơn text, các video còn lại sẽ dùng text cuối.
Nếu có nhiều text hơn video, các text thừa sẽ bị bỏ qua.

Tiếp tục?"""
        
        if not messagebox.askyesno('Xác nhận áp dụng text', confirm_msg):
            return
        
        # Lưu settings hiện tại trước khi áp dụng
        self.save_current_settings()
        
        applied_count = 0
        for i, video_item in enumerate(self.video_items):
            # Chọn text tương ứng, nếu hết text thì dùng text cuối
            text_index = min(i, len(self.imported_texts) - 1)
            selected_text = self.imported_texts[text_index]
            
            # Áp dụng text cho đoạn text đầu tiên của video
            if video_item.settings['texts']:
                video_item.settings['texts'][0]['text'] = selected_text
                applied_count += 1
        
        # Cập nhật UI nếu đang xem video
        if self.current_video:
            self.load_video_settings()
            self.update_preview()
        
        messagebox.showinfo('Thành công', f'Đã áp dụng text cho {applied_count} video!')

    def apply_specific_text_to_video(self):
        """Áp dụng text được chọn cho video hiện tại"""
        if not self.current_video:
            messagebox.showwarning('Cảnh báo', 'Chưa chọn video!')
            return
            
        if not self.imported_texts:
            messagebox.showwarning('Cảnh báo', 'Chưa import text nào!')
            return
        
        selection = self.imported_texts_listbox.curselection()
        if not selection:
            messagebox.showwarning('Cảnh báo', 'Vui lòng chọn text muốn áp dụng!')
            return
        
        text_index = selection[0]
        selected_text = self.imported_texts[text_index]
        
        # Áp dụng cho đoạn text đang chọn của video hiện tại
        self.save_current_text_settings()  # Lưu trước
        texts = self.current_video.settings['texts']
        texts[self.selected_text_index]['text'] = selected_text
        
        # Cập nhật UI
        self.load_text_settings()
        self.update_preview()
        
        messagebox.showinfo('Thành công', 'Đã áp dụng text cho video hiện tại!')


if __name__ == '__main__':
    root = tk.Tk()
    app = VideoEditorApp(root)
    root.mainloop()