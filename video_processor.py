import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os


class VideoProcessor:
    """Lớp xử lý video và áp dụng các hiệu ứng"""
    
    def __init__(self, font_dir='fonts'):
        self.font_dir = font_dir
    
    def get_frame_at_time(self, video_path, time_sec):
        """Lấy frame tại thời điểm chỉ định"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_number = int(time_sec * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        cap.release()
        return frame if ret else None
    
    def apply_brightness_contrast(self, frame, brightness=1.0, contrast=1.0):
        """Áp dụng điều chỉnh độ sáng và tương phản"""
        frame = frame.astype(np.float32) * brightness
        frame = (frame - 128) * contrast + 128
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        return frame
    
    def apply_rotation(self, frame, rotation):
        """Áp dụng xoay frame"""
        if rotation == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif rotation == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif rotation == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return frame
    
    def apply_resize(self, frame, width, height):
        """Áp dụng thay đổi kích thước"""
        if width > 0 and height > 0:
            frame = cv2.resize(frame, (width, height))
        return frame
    
    def load_font(self, font_name, font_size):
        """Tải font chữ"""
        font_path = os.path.join(self.font_dir, f"{font_name.lower()}.ttf")
        font = None
        
        if os.path.exists(font_path):
            try:
                font = ImageFont.truetype(font_path, font_size)
            except Exception as e:
                print(f"Không thể tải font {font_path}: {e}")
        
        if font is None:
            try:
                if os.name == 'nt':
                    font = ImageFont.truetype("arial.ttf", font_size)
                else:
                    font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
        
        return font
    
    def apply_text_overlay(self, frame, texts_settings):
        """Áp dụng overlay text lên frame"""
        if not texts_settings:
            return frame
            
        img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        
        for text_setting in texts_settings:
            text = text_setting['text'].strip()
            if not text:
                continue
            
            # Lấy thông tin text
            font_name = text_setting['font_name']
            font_size = text_setting['font_size']
            font_color = text_setting['font_color']
            bg_color = text_setting['bg_color']
            x_ratio, y_ratio = text_setting['text_pos']
            
            # Tải font
            font = self.load_font(font_name, font_size)
            
            # Tính kích thước text
            try:
                bbox = draw.textbbox((0, 0), text, font=font)
                text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            except:
                text_w, text_h = draw.textsize(text, font=font)
            
            # Tính vị trí text
            w, h = img_pil.size
            x = int(x_ratio * w)
            y = int(y_ratio * h)
            
            # Điều chỉnh vị trí để text không bị cắt
            x = max(text_w//2, min(w-text_w//2, x))
            y = max(text_h//2, min(h-text_h//2, y))
            x = x - text_w//2
            y = y - text_h//2
            x = max(10, min(w - text_w - 10, x))
            y = max(5, min(h - text_h - 5, y))
            
            # Vẽ nền text
            padding = 10
            try:
                draw.rectangle([x-padding, y-5, x+text_w+padding, y+text_h+5], fill=bg_color)
            except:
                draw.rectangle([x-padding, y-5, x+text_w+padding, y+text_h+5], fill='#000000')
            
            # Vẽ text
            try:
                draw.text((x, y), text, font=font, fill=font_color)
            except:
                draw.text((x, y), text, font=font, fill='#ffffff')
        
        frame_with_text = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        return frame_with_text
    
    def apply_all_effects(self, frame, settings):
        """Áp dụng tất cả hiệu ứng lên frame"""
        # Brightness & contrast
        frame = self.apply_brightness_contrast(
            frame, 
            settings.get('brightness', 1.0), 
            settings.get('contrast', 1.0)
        )
        
        # Rotation
        frame = self.apply_rotation(frame, settings.get('rotation', 0))
        
        # Resize
        frame = self.apply_resize(
            frame, 
            settings.get('resize_w', 0), 
            settings.get('resize_h', 0)
        )
        
        # Text overlay
        frame = self.apply_text_overlay(frame, settings.get('texts', []))
        
        return frame