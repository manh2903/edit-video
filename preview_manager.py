import pygame
import tempfile
import os
from moviepy.editor import VideoFileClip
from video_processor import VideoProcessor


class PreviewManager:
    """Lớp quản lý preview video và phát âm thanh"""
    
    def __init__(self, font_dir='fonts'):
        self.processor = VideoProcessor(font_dir)
        self.is_playing = False
        self.play_job = None
        self.audio_file = None
        self.audio_loaded_for = None
        self.playback_speed = 1.0
        
        # Khởi tạo pygame mixer cho audio
        pygame.mixer.init()
    
    def set_playback_speed(self, speed):
        """Đặt tốc độ phát"""
        self.playback_speed = speed
    
    def get_preview_frame(self, video_item, time_sec):
        """Lấy frame preview tại thời điểm chỉ định"""
        if not video_item or not video_item.video_info:
            return None
        
        frame = self.processor.get_frame_at_time(video_item.path, time_sec)
        if frame is None:
            return None
        
        # Áp dụng hiệu ứng
        frame = self.processor.apply_all_effects(frame, video_item.settings)
        return frame
    
    def calculate_fit_scale(self, video_width, video_height, canvas_width, canvas_height):
        """Tính toán scale để fit video vào canvas"""
        canvas_ratio = canvas_width / canvas_height
        video_ratio = video_width / video_height
        
        if video_ratio > canvas_ratio:
            # Video rộng hơn, fit theo width
            scale = canvas_width / video_width
        else:
            # Video cao hơn, fit theo height
            scale = canvas_height / video_height
        
        return scale
    
    def ensure_audio(self, video_item):
        """Đảm bảo audio được trích xuất và sẵn sàng phát"""
        if not video_item:
            return None
            
        if (self.audio_loaded_for == video_item.path and 
            self.audio_file and os.path.exists(self.audio_file)):
            return self.audio_file
        
        # Trích xuất audio ra file tạm
        try:
            clip = VideoFileClip(video_item.path)
            if clip.audio is None:
                clip.close()
                return None
                
            fd, audio_path = tempfile.mkstemp(suffix='.wav')
            os.close(fd)
            clip.audio.write_audiofile(audio_path, verbose=False, logger=None)
            
            # Xóa file audio cũ nếu có
            if self.audio_file and os.path.exists(self.audio_file):
                try:
                    os.unlink(self.audio_file)
                except:
                    pass
            
            self.audio_file = audio_path
            self.audio_loaded_for = video_item.path
            clip.close()
            return self.audio_file
            
        except Exception as e:
            print(f"Không thể trích xuất audio: {e}")
            return None
    
    def start_preview(self, video_item, start_time=0.0, update_callback=None, finish_callback=None):
        """Bắt đầu phát preview"""
        if not video_item or not video_item.video_info:
            return False
        
        self.is_playing = True
        self.current_video = video_item
        self.current_time = start_time
        self.update_callback = update_callback
        self.finish_callback = finish_callback
        
        # Phát audio
        audio_path = self.ensure_audio(video_item)
        if audio_path:
            try:
                pygame.mixer.music.load(audio_path)
                pygame.mixer.music.play(start=start_time)
                pygame.mixer.music.set_volume(1.0)
            except Exception as e:
                print(f"Không thể phát audio: {e}")
        
        return True
    
    def stop_preview(self):
        """Dừng phát preview"""
        self.is_playing = False
        try:
            pygame.mixer.music.stop()
        except:
            pass
        
        if self.play_job and hasattr(self, 'root'):
            self.root.after_cancel(self.play_job)
            self.play_job = None
    
    def update_preview_time(self, video_item, new_time):
        """Cập nhật thời gian preview"""
        self.stop_preview()
        if video_item and video_item.video_info:
            # Đảm bảo thời gian trong phạm vi hợp lệ
            duration = video_item.video_info['duration']
            new_time = max(0.0, min(new_time, duration))
            return new_time
        return 0.0
    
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
    
    def get_video_info_text(self, video_item):
        """Lấy text thông tin video"""
        if not video_item:
            return "Chưa chọn video"
        
        info_text = video_item.name
        if video_item.video_info:
            size = video_item.video_info['size']
            ratio = size[0] / size[1]
            aspect_str = self.get_aspect_ratio_string(ratio)
            duration = video_item.video_info['duration']
            info_text += f" - {size[0]}x{size[1]} ({aspect_str}) - {duration:.1f}s"
        
        return info_text
    
    def cleanup(self):
        """Dọn dẹp tài nguyên"""
        self.stop_preview()
        
        # Xóa file audio tạm
        if self.audio_file and os.path.exists(self.audio_file):
            try:
                os.unlink(self.audio_file)
            except:
                pass
        
        self.audio_file = None
        self.audio_loaded_for = None