import os


class TextManager:
    """Lớp quản lý text overlay và import từ file"""
    
    def __init__(self):
        self.imported_texts = []
    
    def load_fonts(self, font_dir='fonts'):
        """Tải danh sách font có sẵn"""
        fonts = []
        if os.path.exists(font_dir):
            for fname in os.listdir(font_dir):
                if fname.lower().endswith('.ttf'):
                    fonts.append(fname[:-4].lower())
        return fonts if fonts else ['arial']
    
    def import_from_file(self, file_path):
        """Import text từ file txt"""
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
            
            if texts:
                self.imported_texts = texts
                return len(texts)
            else:
                return 0
                
        except Exception as e:
            raise Exception(f"Không thể đọc file: {e}")
    
    def get_imported_texts(self):
        """Lấy danh sách text đã import"""
        return self.imported_texts.copy()
    
    def clear_imported_texts(self):
        """Xóa tất cả text đã import"""
        self.imported_texts.clear()
    
    def apply_texts_to_videos(self, video_items):
        """Áp dụng text đã import cho các video theo thứ tự"""
        if not self.imported_texts or not video_items:
            return 0
        
        applied_count = 0
        for i, video_item in enumerate(video_items):
            # Chọn text tương ứng, nếu hết text thì dùng text cuối
            text_index = min(i, len(self.imported_texts) - 1)
            selected_text = self.imported_texts[text_index]
            
            # Áp dụng text cho đoạn text đầu tiên của video
            if video_item.settings['texts']:
                video_item.settings['texts'][0]['text'] = selected_text
                applied_count += 1
        
        return applied_count
    
    def apply_specific_text_to_video(self, video_item, text_index, segment_index=0):
        """Áp dụng text cụ thể cho video"""
        if (text_index >= len(self.imported_texts) or 
            segment_index >= len(video_item.settings['texts'])):
            return False
        
        selected_text = self.imported_texts[text_index]
        video_item.settings['texts'][segment_index]['text'] = selected_text
        return True
    
    def create_default_text_setting(self, text='', font_name='arial'):
        """Tạo cài đặt text mặc định"""
        return {
            'text': text,
            'font_name': font_name,
            'font_size': 48,
            'font_color': '#ffffff',
            'bg_color': '#000000',
            'text_pos': [0.5, 0.8]
        }
    
    def add_text_segment(self, video_item, text='', font_name='arial'):
        """Thêm đoạn text mới cho video"""
        new_text = self.create_default_text_setting(text, font_name)
        video_item.settings['texts'].append(new_text)
        return len(video_item.settings['texts']) - 1
    
    def remove_text_segment(self, video_item, segment_index):
        """Xóa đoạn text khỏi video"""
        texts = video_item.settings['texts']
        if len(texts) <= 1:
            return False  # Phải có ít nhất 1 đoạn text
        
        if 0 <= segment_index < len(texts):
            del texts[segment_index]
            return True
        return False
    
    def get_text_preview(self, text, max_length=30):
        """Tạo preview ngắn gọn của text"""
        preview = text.replace('\n', ' ')[:max_length]
        if len(text) > max_length:
            preview += '...'
        return preview