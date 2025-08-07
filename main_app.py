import tkinter as tk
from tkinter import filedialog, colorchooser, messagebox
from PIL import Image, ImageTk
import cv2
import numpy as np
import os
import threading
import copy

# Import các module đã tách
from video_item import VideoItem
from video_processor import VideoProcessor
from video_exporter import VideoExporter
from text_manager import TextManager
from preview_manager import PreviewManager
from ui_components import (VideoListPanel, BatchOperationsPanel, PreviewPanel, 
                          ControlsPanel, EffectsControls, TextControls, PreviewControls)

FONT_DIR = os.path.join(os.path.dirname(__file__), 'fonts')


class VideoEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Video Editor - TikTok Optimized')
        self.root.geometry('1500x900')
        
        # Core managers
        self.video_processor = VideoProcessor(FONT_DIR)
        self.video_exporter = VideoExporter(FONT_DIR)
        self.text_manager = TextManager()
        self.preview_manager = PreviewManager(FONT_DIR)
        
        # Data
        self.video_items = []
        self.current_video = None
        self.fonts = self.text_manager.load_fonts(FONT_DIR)
        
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
        self.playback_speed = tk.DoubleVar(value=1.0)
        
        # UI state
        self.selected_text_index = 0
        self.dragging = False
        self.drag_offset = (0, 0)
        self.updating_ui = False
        
        # Canvas settings
        self.canvas_width = 400
        self.canvas_height = 600
        self.preview_scale = 1.0
        self.display_frame_size = (0, 0)
        self.frame = None
        self.frame_imgtk = None
        
        # Setup exporter callbacks
        self.video_exporter.set_callbacks(
            progress_callback=self.update_progress,
            status_callback=self.update_status
        )
        
        self.build_ui()

    def build_ui(self):
        # Main container
        main_container = tk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill='both', expand=True)
        
        # Left panel
        left_panel = tk.Frame(main_container)
        main_container.add(left_panel, width=300)
        
        # Video list panel
        self.video_list_panel = VideoListPanel(
            left_panel,
            add_callback=self.add_videos,
            remove_callback=self.remove_video,
            clear_callback=self.clear_videos,
            select_callback=self.on_video_select
        )
        
        # Batch operations panel
        self.batch_panel = BatchOperationsPanel(
            left_panel,
            apply_current_callback=self.apply_to_current,
            apply_all_callback=self.apply_to_all,
            import_text_callback=self.import_text_file,
            apply_texts_callback=self.apply_texts_sequentially,
            export_callback=self.batch_export
        )
        # Kết nối nút cắt video hàng loạt với hàm xử lý
        self.batch_panel.cut_btn.config(command=self.batch_cut_videos)
        
        # Center panel - Preview
        center_panel = tk.Frame(main_container)
        main_container.add(center_panel, width=450)
        
        self.preview_panel = PreviewPanel(center_panel, self.canvas_width, self.canvas_height)
        self.preview_panel.export_btn.config(command=self.export_current_video)
        
        # Add ratio buttons
        self.preview_panel.add_ratio_button('TikTok (9:16)', lambda: self.set_canvas_ratio(9, 16))
        self.preview_panel.add_ratio_button('Instagram (4:5)', lambda: self.set_canvas_ratio(4, 5))
        self.preview_panel.add_ratio_button('YouTube (16:9)', lambda: self.set_canvas_ratio(16, 9))
        self.preview_panel.add_ratio_button('Vuông (1:1)', lambda: self.set_canvas_ratio(1, 1))
        self.preview_panel.add_ratio_button('Tự động', self.set_auto_ratio)
        
        # Bind canvas events
        self.preview_panel.canvas.bind('<Button-1>', self.start_drag)
        self.preview_panel.canvas.bind('<B1-Motion>', self.do_drag)
        self.preview_panel.canvas.bind('<ButtonRelease-1>', self.stop_drag)
        
        # Right panel - Controls
        right_panel = tk.Frame(main_container)
        main_container.add(right_panel, width=400)
        
        self.controls_panel = ControlsPanel(right_panel)
        self.build_controls()

    def build_controls(self):
        # Effects controls
        self.effects_controls = EffectsControls(
            self.controls_panel.effects_frame,
            self.brightness, self.contrast, self.rotation,
            self.on_setting_change
        )
        
        # Size controls
        self.build_size_controls()
        
        # Text controls
        self.text_controls = TextControls(
            self.controls_panel.text_frame,
            self.fonts
        )
        self.setup_text_controls()
        
        # Trim controls
        self.build_trim_controls()
        
        # Preview controls
        self.preview_controls = PreviewControls(
            self.controls_panel.preview_frame,
            self.preview_time, self.playback_speed
        )
        self.setup_preview_controls()

    def build_size_controls(self):
        tk.Label(self.controls_panel.size_frame, text='Chiều rộng (px)').pack(anchor='w')
        self.resize_w_entry = tk.Entry(self.controls_panel.size_frame, textvariable=self.resize_w)
        self.resize_w_entry.pack(fill='x')
        
        tk.Label(self.controls_panel.size_frame, text='Chiều cao (px)').pack(anchor='w')
        self.resize_h_entry = tk.Entry(self.controls_panel.size_frame, textvariable=self.resize_h)
        self.resize_h_entry.pack(fill='x')
        
        # Bind events
        self.resize_w.trace_add('write', lambda *a: self.on_setting_change())
        self.resize_h.trace_add('write', lambda *a: self.on_setting_change())

    def setup_text_controls(self):
        # Bind events
        self.text_controls.texts_listbox.bind('<<ListboxSelect>>', self.on_text_select)
        self.text_controls.add_btn.config(command=self.add_text_segment)
        self.text_controls.delete_btn.config(command=self.delete_text_segment)
        self.text_controls.text_widget.bind('<KeyRelease>', lambda e: self.on_text_change())
        self.text_controls.font_combo.bind('<<ComboboxSelected>>', lambda e: self.on_text_change())
        self.text_controls.font_size_entry.bind('<KeyRelease>', lambda e: self.on_text_change())
        self.text_controls.font_color_btn.config(command=self.choose_font_color)
        self.text_controls.bg_color_btn.config(command=self.choose_bg_color)

    def build_trim_controls(self):
        tk.Label(self.controls_panel.trim_frame, text='Bắt đầu (giây)').pack(anchor='w')
        self.trim_start_entry = tk.Entry(self.controls_panel.trim_frame, textvariable=self.trim_start_var)
        self.trim_start_entry.pack(fill='x')
        
        tk.Label(self.controls_panel.trim_frame, text='Kết thúc (giây)').pack(anchor='w')
        self.trim_end_entry = tk.Entry(self.controls_panel.trim_frame, textvariable=self.trim_end_var)
        self.trim_end_entry.pack(fill='x')
        
        self.trim_start_var.trace_add('write', lambda *a: self.on_trim_change())
        self.trim_end_var.trace_add('write', lambda *a: self.on_trim_change())

    def setup_preview_controls(self):
        self.preview_controls.preview_slider.config(command=self.on_preview_time_change)
        self.preview_controls.play_btn.config(command=self.play_preview)
        self.preview_controls.pause_btn.config(command=self.pause_preview)
        self.preview_controls.speed_combo.bind('<<ComboboxSelected>>', lambda e: self.on_speed_change())

    def update_progress(self, value):
        """Callback để cập nhật progress bar"""
        self.preview_panel.progress_var.set(value)
        self.root.update_idletasks()

    def update_status(self, message):
        """Callback để cập nhật status"""
        self.preview_panel.progress_text.set(message)
        self.root.update_idletasks()

    def add_videos(self):
        paths = filedialog.askopenfilenames(
            title='Chọn Video',
            filetypes=[('Video files', '*.mp4 *.avi *.mov *.mkv *.wmv *.flv')]
        )
        for path in paths:
            if path not in [item.path for item in self.video_items]:
                video_item = VideoItem(path)
                if video_item.video_info:
                    self.video_items.append(video_item)
                    self.video_list_panel.listbox.insert('end', video_item.name)
        
        if self.video_items and not self.current_video:
            self.video_list_panel.listbox.selection_set(0)
            self.on_video_select(None)

    def remove_video(self):
        selection = self.video_list_panel.listbox.curselection()
        if selection:
            index = selection[0]
            self.video_list_panel.listbox.delete(index)
            del self.video_items[index]
            if self.video_items:
                new_index = min(index, len(self.video_items) - 1)
                self.video_list_panel.listbox.selection_set(new_index)
                self.on_video_select(None)
            else:
                self.current_video = None
                self.update_preview()

    def clear_videos(self):
        if messagebox.askyesno('Xác nhận', 'Xóa tất cả video khỏi danh sách?'):
            self.video_items.clear()
            self.video_list_panel.listbox.delete(0, 'end')
            self.current_video = None
            self.update_preview()

    def on_video_select(self, event):
        if self.current_video and not self.updating_ui:
            self.save_current_settings()
        
        selection = self.video_list_panel.listbox.curselection()
        if selection and self.video_items:
            index = selection[0]
            self.current_video = self.video_items[index]
            self.load_video_settings()
            self.update_preview()
            self.pause_preview()

    def load_video_settings(self):
        if not self.current_video:
            return
            
        self.updating_ui = True
        
        try:
            settings = self.current_video.settings
            
            # Update UI values
            self.brightness.set(settings['brightness'])
            self.contrast.set(settings['contrast'])
            self.rotation.set(settings['rotation'])
            self.resize_w.set(settings['resize_w'])
            self.resize_h.set(settings['resize_h'])
            self.trim_start_var.set(settings.get('trim_start', 0.0))
            
            duration = self.current_video.video_info['duration'] if self.current_video.video_info else 0.0
            trim_end = settings.get('trim_end', 0.0)
            if trim_end == 0.0:
                self.trim_end_var.set(duration)
            else:
                self.trim_end_var.set(trim_end)
            
            # Text settings
            self.selected_text_index = 0
            self.update_texts_listbox()
            self.load_text_settings()
            
            # Preview slider
            if self.current_video.video_info:
                self.preview_controls.preview_slider.config(to=duration)
                self.preview_time.set(0.0)
            
            # Update info
            info_text = self.preview_manager.get_video_info_text(self.current_video)
            self.preview_panel.info_label.config(text=info_text)
            
        finally:
            self.updating_ui = False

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

    def on_setting_change(self):
        if self.updating_ui:
            return
        self.save_current_settings()
        self.update_preview()

    def on_trim_change(self):
        if self.updating_ui:
            return
        if self.current_video and self.current_video.video_info:
            duration = self.current_video.video_info['duration']
            start = max(0.0, min(self.trim_start_var.get(), duration))
            end = max(start, min(self.trim_end_var.get(), duration))
            self.trim_start_var.set(start)
            self.trim_end_var.set(end)
            self.save_current_settings()
            self.update_preview()

    def set_canvas_ratio(self, width_ratio, height_ratio):
        """Đặt tỷ lệ canvas theo preset"""
        max_width = 400
        max_height = 600
        
        if width_ratio >= height_ratio:
            self.canvas_width = max_width
            self.canvas_height = int((max_width * height_ratio) / width_ratio)
        else:
            self.canvas_height = max_height
            self.canvas_width = int((max_height * width_ratio) / height_ratio)
        
        self.canvas_width = max(200, self.canvas_width)
        self.canvas_height = max(200, self.canvas_height)
        
        self.preview_panel.update_canvas_size(self.canvas_width, self.canvas_height)
        self.update_preview()

    def set_auto_ratio(self):
        """Tự động đặt tỷ lệ theo video hiện tại"""
        if not self.current_video or not self.current_video.video_info:
            messagebox.showwarning('Cảnh báo', 'Chưa chọn video!')
            return
        
        video_width, video_height = self.current_video.video_info['size']
        video_ratio = video_width / video_height
        
        max_dimension = 600
        if video_ratio >= 1:
            self.canvas_width = max_dimension
            self.canvas_height = int(max_dimension / video_ratio)
        else:
            self.canvas_height = max_dimension
            self.canvas_width = int(max_dimension * video_ratio)
        
        self.canvas_width = max(200, self.canvas_width)
        self.canvas_height = max(200, self.canvas_height)
        
        self.preview_panel.update_canvas_size(self.canvas_width, self.canvas_height)
        self.update_preview()

    def update_preview(self):
        canvas = self.preview_panel.canvas
        
        if not self.current_video:
            canvas.delete('all')
            canvas.create_text(self.canvas_width//2, self.canvas_height//2, 
                              text='Chưa chọn video', fill='white', font=('Arial', 16))
            return
        
        frame = self.preview_manager.get_preview_frame(self.current_video, self.preview_time.get())
        if frame is None:
            return
        
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Calculate scale and resize
        h, w, _ = frame.shape
        scale = self.preview_manager.calculate_fit_scale(w, h, self.canvas_width, self.canvas_height)
        
        display_w = int(w * scale)
        display_h = int(h * scale)
        frame_resized = cv2.resize(frame, (display_w, display_h))
        
        self.preview_scale = scale
        self.display_frame_size = (display_w, display_h)
        self.frame = frame_resized
        
        # Display on canvas
        img = Image.fromarray(frame_resized)
        self.frame_imgtk = ImageTk.PhotoImage(img)
        canvas.delete('all')
        
        canvas_center_x = self.canvas_width // 2
        canvas_center_y = self.canvas_height // 2
        canvas.create_image(canvas_center_x, canvas_center_y, image=self.frame_imgtk)
        
        self.draw_text_drag_area()

    def draw_text_drag_area(self):
        if not hasattr(self, 'frame') or self.frame is None:
            return
            
        canvas = self.preview_panel.canvas
        settings = self.current_video.settings
        texts = settings.get('texts', [])
        
        for idx, t in enumerate(texts):
            text = t['text'].strip()
            if not text:
                continue
                
            # Calculate text position on canvas
            font_size = int(t['font_size'] * self.preview_scale)
            text_pos = t['text_pos']
            
            display_w, display_h = self.display_frame_size
            text_x_on_frame = int(text_pos[0] * display_w)
            text_y_on_frame = int(text_pos[1] * display_h)
            
            canvas_center_x = self.canvas_width // 2
            canvas_center_y = self.canvas_height // 2
            frame_left = canvas_center_x - display_w // 2
            frame_top = canvas_center_y - display_h // 2
            
            canvas_x = frame_left + text_x_on_frame
            canvas_y = frame_top + text_y_on_frame
            
            # Draw drag rectangle
            padding = 10
            text_w = len(text) * font_size // 2  # Rough estimate
            text_h = font_size
            
            x0 = canvas_x - text_w//2 - padding
            y0 = canvas_y - text_h//2 - 5
            x1 = canvas_x + text_w//2 + padding
            y1 = canvas_y + text_h//2 + 5
            
            color = 'red' if idx == self.selected_text_index else 'orange'
            canvas.create_rectangle(x0, y0, x1, y1, outline=color, width=2, tags='drag_area')

    def start_drag(self, event):
        if not self.current_video or not hasattr(self, 'frame') or self.frame is None:
            return
            
        texts = self.current_video.settings['texts']
        if self.selected_text_index >= len(texts):
            return
            
        t = texts[self.selected_text_index]
        
        # Calculate text position on canvas
        display_w, display_h = self.display_frame_size
        text_x_on_frame = int(t['text_pos'][0] * display_w)
        text_y_on_frame = int(t['text_pos'][1] * display_h)
        
        canvas_center_x = self.canvas_width // 2
        canvas_center_y = self.canvas_height // 2
        frame_left = canvas_center_x - display_w // 2
        frame_top = canvas_center_y - display_h // 2
        
        canvas_text_x = frame_left + text_x_on_frame
        canvas_text_y = frame_top + text_y_on_frame
        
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
        
        display_w, display_h = self.display_frame_size
        canvas_center_x = self.canvas_width // 2
        canvas_center_y = self.canvas_height // 2
        frame_left = canvas_center_x - display_w // 2
        frame_top = canvas_center_y - display_h // 2
        
        frame_x = event.x - frame_left - self.drag_offset[0]
        frame_y = event.y - frame_top - self.drag_offset[1]
        
        new_x_ratio = max(0, min(1, frame_x / display_w))
        new_y_ratio = max(0, min(1, frame_y / display_h))
        
        t['text_pos'][0] = new_x_ratio
        t['text_pos'][1] = new_y_ratio
        self.text_pos = t['text_pos'].copy()
        
        self.update_preview()

    def stop_drag(self, event):
        self.dragging = False

    def on_preview_time_change(self, val):
        self.pause_preview()
        self.preview_controls.preview_time_label.config(text=f'{float(val):.1f}s')
        self.update_preview()

    def play_preview(self):
        if not self.current_video or not self.current_video.video_info:
            return
        
        self.preview_controls.play_btn.config(state='disabled')
        self.preview_controls.pause_btn.config(state='normal')
        
        # Use preview manager
        if self.preview_manager.start_preview(self.current_video, self.preview_time.get()):
            self._play_next_frame()

    def _play_next_frame(self):
        if not self.preview_manager.is_playing:
            return
            
        duration = self.current_video.video_info['duration']
        fps = self.current_video.video_info['fps']
        cur_time = self.preview_time.get()
        speed = self.playback_speed.get()
        
        next_time = cur_time + (1.0 / fps) * speed
        if next_time > duration:
            self.pause_preview()
            return
            
        self.preview_time.set(next_time)
        self.update_preview()
        
        step = (1.0 / max(fps, 10)) * (1.0 / speed)
        self.play_job = self.root.after(int(1000 * step), self._play_next_frame)

    def pause_preview(self):
        self.preview_manager.stop_preview()
        self.preview_controls.play_btn.config(state='normal')
        self.preview_controls.pause_btn.config(state='disabled')
        
        if hasattr(self, 'play_job') and self.play_job:
            self.root.after_cancel(self.play_job)
            self.play_job = None

    def on_speed_change(self):
        speed = self.playback_speed.get()
        self.preview_manager.set_playback_speed(speed)
        if self.preview_manager.is_playing:
            self.pause_preview()
            self.play_preview()

    # Text management methods
    def add_text_segment(self):
        if not self.current_video:
            return
        self.save_current_text_settings()
        self.text_manager.add_text_segment(self.current_video, '', self.fonts[0] if self.fonts else 'arial')
        self.selected_text_index = len(self.current_video.settings['texts']) - 1
        self.update_texts_listbox()
        self.load_text_settings()
        self.on_setting_change()

    def delete_text_segment(self):
        if not self.current_video:
            return
        if not self.text_manager.remove_text_segment(self.current_video, self.selected_text_index):
            messagebox.showwarning('Cảnh báo', 'Phải có ít nhất 1 đoạn text!')
            return
        self.selected_text_index = max(0, self.selected_text_index - 1)
        self.update_texts_listbox()
        self.load_text_settings()
        self.on_setting_change()

    def update_texts_listbox(self):
        if not self.current_video:
            return
        listbox = self.text_controls.texts_listbox
        listbox.delete(0, 'end')
        for i, t in enumerate(self.current_video.settings['texts']):
            preview = self.text_manager.get_text_preview(t['text'])
            listbox.insert('end', f"{i+1}: {preview}")
        listbox.selection_clear(0, 'end')
        listbox.selection_set(self.selected_text_index)

    def on_text_select(self, event):
        if self.updating_ui:
            return
        idxs = self.text_controls.texts_listbox.curselection()
        if idxs:
            self.save_current_text_settings()
            self.selected_text_index = idxs[0]
            self.load_text_settings()
            self.on_setting_change()

    def load_text_settings(self):
        if not self.current_video:
            return
            
        old_updating = self.updating_ui
        self.updating_ui = True
        
        try:
            texts = self.current_video.settings['texts']
            if self.selected_text_index >= len(texts):
                self.selected_text_index = 0
                
            t = texts[self.selected_text_index]
            
            self.text_controls.text_widget.delete('1.0', 'end')
            self.text_controls.text_widget.insert('1.0', t['text'])
            self.text_controls.font_combo.set(t['font_name'])
            self.text_controls.font_size_entry.delete(0, 'end')
            self.text_controls.font_size_entry.insert(0, str(t['font_size']))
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
        t['text'] = self.text_controls.text_widget.get('1.0', 'end-1c').replace('\\n', '\n')
        t['font_name'] = self.text_controls.font_combo.get()
        try:
            t['font_size'] = int(self.text_controls.font_size_entry.get())
        except:
            t['font_size'] = 48
        t['font_color'] = self.font_color
        t['bg_color'] = self.bg_color
        t['text_pos'] = self.text_pos.copy()

    def on_text_change(self):
        if self.updating_ui:
            return
        raw = self.text_controls.text_widget.get('1.0', 'end-1c')
        self.text.set(raw.replace('\\n', '\n'))
        self.save_current_text_settings()
        self.save_current_settings()
        self.update_preview()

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

    # Batch operations
    def apply_to_current(self):
        self.save_current_settings()
        messagebox.showinfo('Thông báo', 'Đã áp dụng cài đặt cho video hiện tại!')

    def apply_to_all(self):
        if not self.current_video:
            messagebox.showwarning('Cảnh báo', 'Vui lòng chọn video để lấy cài đặt mẫu!')
            return
        if messagebox.askyesno('Xác nhận', 'Áp dụng cài đặt hiện tại cho tất cả video?'):
            self.save_current_settings()
            current_settings = copy.deepcopy(self.current_video.settings)
            for video_item in self.video_items:
                if video_item != self.current_video:
                    if video_item.video_info:
                        current_settings['resize_w'] = video_item.video_info['size'][0]
                        current_settings['resize_h'] = video_item.video_info['size'][1]
                        if current_settings['trim_end'] == self.current_video.video_info['duration']:
                            current_settings['trim_end'] = video_item.video_info['duration']
                        if current_settings['trim_start'] > current_settings['trim_end']:
                            current_settings['trim_start'] = 0.0
                    video_item.settings = copy.deepcopy(current_settings)
            messagebox.showinfo('Thông báo', 'Đã áp dụng cài đặt cho tất cả video!')

    # Text import/export
    def import_text_file(self):
        file_path = filedialog.askopenfilename(
            title='Chọn file TXT chứa nội dung',
            filetypes=[('Text files', '*.txt'), ('All files', '*.*')]
        )
        
        if not file_path:
            return
            
        try:
            count = self.text_manager.import_from_file(file_path)
            self.update_imported_texts_listbox()
            messagebox.showinfo('Thành công', f'Đã import {count} đoạn text từ file!')
        except Exception as e:
            messagebox.showerror('Lỗi', str(e))

    def update_imported_texts_listbox(self):
        listbox = self.batch_panel.imported_texts_listbox
        listbox.delete(0, 'end')
        for i, text in enumerate(self.text_manager.get_imported_texts()):
            preview = self.text_manager.get_text_preview(text)
            listbox.insert('end', f"{i+1}: {preview}")

    def apply_texts_sequentially(self):
        imported_texts = self.text_manager.get_imported_texts()
        if not imported_texts:
            messagebox.showwarning('Cảnh báo', 'Chưa import text nào!')
            return
            
        if not self.video_items:
            messagebox.showwarning('Cảnh báo', 'Chưa có video nào!')
            return
        
        confirm_msg = f"""Áp dụng text cho video:
- Số lượng video: {len(self.video_items)}
- Số lượng text: {len(imported_texts)}

Tiếp tục?"""
        
        if not messagebox.askyesno('Xác nhận áp dụng text', confirm_msg):
            return
        
        self.save_current_settings()
        applied_count = self.text_manager.apply_texts_to_videos(self.video_items)
        
        if self.current_video:
            self.load_video_settings()
            self.update_preview()
        
        messagebox.showinfo('Thành công', f'Đã áp dụng text cho {applied_count} video!')

    # Export methods
    def export_current_video(self):
        if not self.current_video:
            messagebox.showerror('Lỗi', 'Chưa chọn video!')
            return
        
        self.save_current_settings()
        
        save_path = filedialog.asksaveasfilename(
            defaultextension='.mp4',
            filetypes=[('MP4 Video', '*.mp4')]
        )
        if save_path:
            threading.Thread(target=self._export_video_thread, 
                           args=(self.current_video, save_path), daemon=True).start()

    def batch_export(self):
        if not self.video_items:
            messagebox.showerror('Lỗi', 'Không có video nào để xuất!')
            return
        
        self.save_current_settings()
        
        folder = filedialog.askdirectory(title='Chọn thư mục lưu video')
        if folder:
            threading.Thread(target=self._batch_export_thread, args=(folder,), daemon=True).start()

    def _export_video_thread(self, video_item, save_path):
        try:
            self.video_exporter.export_video(video_item, save_path)
            messagebox.showinfo('Thành công', f'Đã xuất video: {os.path.basename(save_path)}')
        except Exception as e:
            messagebox.showerror('Lỗi', f'Lỗi khi xuất video: {e}')

    def _batch_export_thread(self, folder):
        try:
            successful = self.video_exporter.batch_export(self.video_items, folder)
            messagebox.showinfo('Thành công', f'Đã xuất {successful}/{len(self.video_items)} video thành công!')
        except Exception as e:
            messagebox.showerror('Lỗi', f'Lỗi khi xuất video hàng loạt: {e}')

    def batch_cut_videos(self):
        import random
        cut_seconds = self.batch_panel.cut_seconds_var.get()
        cut_mode = self.batch_panel.cut_mode_var.get()
        count = 0
        for video_item in self.video_items:
            duration = video_item.video_info['duration']
            if cut_seconds >= duration:
                continue  # Không cắt nếu thời lượng nhỏ hơn
            if cut_mode == 'Cắt đầu':
                video_item.settings['trim_start'] = cut_seconds
                video_item.settings['trim_end'] = duration
            elif cut_mode == 'Cắt cuối':
                video_item.settings['trim_start'] = 0
                video_item.settings['trim_end'] = duration - cut_seconds
            elif cut_mode == 'Random':
                start = random.uniform(0, duration - cut_seconds)
                video_item.settings['trim_start'] = start
                video_item.settings['trim_end'] = start + cut_seconds
            count += 1
        messagebox.showinfo('Thành công', f'Đã cắt {count} video theo yêu cầu!')
        if self.current_video:
            self.load_video_settings()
            self.update_preview()


if __name__ == '__main__':
    root = tk.Tk()
    app = VideoEditorApp(root)
    root.mainloop()