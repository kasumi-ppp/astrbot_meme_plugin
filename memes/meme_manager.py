import os
import random
from typing import Dict, List, Optional
from astrbot.api import logger


class MemeManager:
    """表情包管理器"""
    
    def __init__(self, memes_dir: str):
        self.memes_dir: str = memes_dir
    
    def get_meme_image_path(self, category: str) -> Optional[str]:
        """获取表情包图片路径，随机选择一张"""
        category_dir = os.path.join(self.memes_dir, category)
        if os.path.exists(category_dir):
            try:
                image_files: List[str] = []
                # 遍历目录下的所有图片文件
                for file in os.listdir(category_dir):
                    if file.lower().endswith(
                        (".png", ".jpg", ".jpeg", ".gif", ".webp")
                    ):
                        image_files.append(os.path.join(category_dir, file))
                # 随机选择一张图片
                if image_files:
                    return random.choice(image_files)
            except Exception as e:
                logger.error(f"读取表情包目录失败: {e}")
        return None
    
    def generate_meme_list(self, memes_data: Dict[str, str]) -> str:
        """生成表情包列表"""
        meme_list: List[str] = []
        for category, description in memes_data.items():
            meme_list.append(f"- [{category}]：{description}")
        return "\n".join(meme_list)