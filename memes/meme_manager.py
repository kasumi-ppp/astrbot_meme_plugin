import os
import random
from typing import Dict, List, Optional
from astrbot.api import logger


class MemeManager:
    """表情包管理器"""
    
    def __init__(self, memes_dir: str):
        self.memes_dir: str = memes_dir
        self._image_cache: Dict[str, List[str]] = {}  # 缓存分类对应的图片路径
    
    def get_meme_image_path(self, category: str) -> Optional[str]:
        """获取表情包图片路径，随机选择一张"""
        category_dir = os.path.join(self.memes_dir, category)
        if os.path.exists(category_dir):
            try:
                # 检查缓存中是否有该分类的图片列表
                if category not in self._image_cache:
                    # 缓存未命中，扫描目录并缓存
                    image_files: List[str] = []
                    for file in os.listdir(category_dir):
                        if file.lower().endswith(
                            (".png", ".jpg", ".jpeg", ".gif", ".webp")
                        ):
                            image_files.append(os.path.join(category_dir, file))
                    self._image_cache[category] = image_files
                    logger.info(f"已缓存分类 '{category}' 的图片列表，共 {len(image_files)} 张图片")
                
                # 从缓存中获取图片列表
                image_files = self._image_cache[category]
                if image_files:
                    return random.choice(image_files)
            except Exception as e:
                logger.error(f"读取表情包目录失败: {e}")
                # 清空该分类的缓存，下次调用时重新扫描
                if category in self._image_cache:
                    del self._image_cache[category]
        return None
    
    def clear_cache(self) -> None:
        """清空图片缓存"""
        self._image_cache.clear()
        logger.info("已清空表情包图片缓存")
    
    def generate_meme_list(self, memes_data: Dict[str, str]) -> str:
        """生成表情包列表"""
        meme_list: List[str] = []
        for category, description in memes_data.items():
            meme_list.append(f"- [{category}]：{description}")
        return "\n".join(meme_list)