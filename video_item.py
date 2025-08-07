import cv2
import os


class VideoItem:
    """Lớp quản lý thông tin và cài đặt cho từng video"""
    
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
        """Tải thông tin video (FPS, độ phân giải, thời lượng)"""
        try:
            cap = cv2.VideoCapture(self.path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration = frame_count / fps if fps > 0 else 0
            
            self.video_info = {
                'fps': fps, 
                'frame_count': frame_count, 
                'size': (width, height), 
                'duration': duration
            }
            
            # Cập nhật settings mặc định
            self.settings['resize_w'] = width
            self.settings['resize_h'] = height
            self.settings['trim_start'] = 0.0
            self.settings['trim_end'] = duration
            
            cap.release()
        except Exception as e:
            print(f"Lỗi khi tải thông tin video {self.path}: {e}")
            self.video_info = None