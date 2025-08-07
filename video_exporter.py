from moviepy.editor import VideoFileClip
import os
from video_processor import VideoProcessor


class VideoExporter:
    """Lớp xuất video với các hiệu ứng đã áp dụng"""
    
    def __init__(self, font_dir='fonts'):
        self.processor = VideoProcessor(font_dir)
        self.progress_callback = None
        self.status_callback = None
    
    def set_callbacks(self, progress_callback=None, status_callback=None):
        """Đặt callback functions để cập nhật tiến trình"""
        self.progress_callback = progress_callback
        self.status_callback = status_callback
    
    def update_progress(self, value):
        """Cập nhật tiến trình"""
        if self.progress_callback:
            self.progress_callback(value)
    
    def update_status(self, message):
        """Cập nhật trạng thái"""
        if self.status_callback:
            self.status_callback(message)
    
    def export_video(self, video_item, output_path):
        """Xuất một video đơn lẻ"""
        clip = None
        processed_clip = None
        
        try:
            self.update_status(f'Đang xuất: {video_item.name}')
            self.update_progress(0)
            
            # Tải video
            clip = VideoFileClip(video_item.path)
            settings = video_item.settings
            
            # Cắt video nếu cần
            trim_start = settings.get('trim_start', 0.0)
            trim_end = settings.get('trim_end', 0.0)
            if trim_end > trim_start and trim_end <= clip.duration:
                clip = clip.subclip(trim_start, trim_end)
            
            self.update_progress(20)
            
            # Áp dụng tất cả hiệu ứng
            def apply_effects(frame):
                return self.processor.apply_all_effects(frame, settings)
            
            processed_clip = clip.fl_image(apply_effects)
            
            self.update_progress(60)
            
            # Xuất video
            processed_clip.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True,
                verbose=False,
                logger=None
            )
            
            self.update_progress(100)
            self.update_status('Hoàn thành!')
            return True
            
        except Exception as e:
            self.update_progress(0)
            self.update_status('Lỗi!')
            raise e
        finally:
            if clip:
                clip.close()
            if processed_clip and processed_clip != clip:
                processed_clip.close()
    
    def batch_export(self, video_items, output_folder):
        """Xuất nhiều video hàng loạt"""
        try:
            total_videos = len(video_items)
            successful_exports = 0
            
            for i, video_item in enumerate(video_items):
                self.update_status(f'Đang xuất {i+1}/{total_videos}: {video_item.name}')
                self.update_progress((i / total_videos) * 100)
                
                # Tạo tên file đầu ra
                name, ext = os.path.splitext(video_item.name)
                output_path = os.path.join(output_folder, f"{name}_edited{ext}")
                
                # Đảm bảo tên file duy nhất
                counter = 1
                while os.path.exists(output_path):
                    output_path = os.path.join(output_folder, f"{name}_edited_{counter}{ext}")
                    counter += 1
                
                # Xuất video
                try:
                    self.export_video_sync(video_item, output_path)
                    successful_exports += 1
                except Exception as e:
                    print(f"Lỗi khi xuất {video_item.name}: {e}")
                    continue
                
                self.update_progress(((i + 1) / total_videos) * 100)
            
            self.update_status(f'Hoàn thành! Đã xuất {successful_exports}/{total_videos} video')
            return successful_exports
            
        except Exception as e:
            self.update_progress(0)
            self.update_status('Lỗi trong quá trình batch export!')
            raise e
    
    def export_video_sync(self, video_item, output_path):
        """Xuất video đồng bộ (cho batch processing)"""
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
            
            # Áp dụng hiệu ứng
            def apply_effects(frame):
                return self.processor.apply_all_effects(frame, settings)
            
            processed_clip = clip.fl_image(apply_effects)
            
            # Xuất video
            processed_clip.write_videofile(
                output_path,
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