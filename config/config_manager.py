import os
import json
from typing import Dict
from astrbot.api.star import StarTools
from astrbot.api import logger


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, plugin_dir: str):
        self.plugin_dir: str = plugin_dir
        self.data_dir: str = None
        self.memes_dir: str = None
        self.memes_data_file: str = None
        
    def setup_default_config(self) -> None:
        """设置默认配置"""
        try:
            # 初始化路径
            self.data_dir = str(StarTools.get_data_dir())  # 使用框架推荐的方法获取数据目录
            # 直接使用archive目录作为表情包目录（静态资源）
            self.memes_dir = os.path.join(self.plugin_dir, "archive")
            self.memes_data_file = os.path.join(self.data_dir, "memes_data.json")
            
            # 创建数据目录
            os.makedirs(self.data_dir, exist_ok=True)

            # 创建配置文件
            if not os.path.exists(self.memes_data_file):
                # 从archive目录获取表情包分类
                memes_data: Dict[str, str] = {}
                archive_dir = os.path.join(self.plugin_dir, "archive")
                if os.path.exists(archive_dir):
                    for category in os.listdir(archive_dir):
                        category_dir = os.path.join(archive_dir, category)
                        if os.path.isdir(category_dir):
                            memes_data[category] = f"用于{category}相关场景"
                else:
                    logger.error("archive目录不存在，无法创建配置")
                
                # 写入配置文件
                with open(self.memes_data_file, "w", encoding="utf-8") as f:
                    json.dump(memes_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"设置默认配置失败: {e}")
    
    def load_memes_data(self) -> Dict[str, str]:
        """加载表情包数据"""
        memes_data: Dict[str, str] = {}
        try:
            # 确保路径已初始化
            if self.data_dir is None:
                self.data_dir = str(StarTools.get_data_dir())  # 使用框架推荐的方法获取数据目录
                # 直接使用archive目录作为表情包目录（静态资源）
                self.memes_dir = os.path.join(self.plugin_dir, "archive")
                self.memes_data_file = os.path.join(self.data_dir, "memes_data.json")
                
            if os.path.exists(self.memes_data_file):
                with open(self.memes_data_file, "r", encoding="utf-8") as f:
                    memes_data = json.load(f)
                logger.info(f"已加载 {len(memes_data)} 个表情包分类")
            else:
                logger.warning("表情包数据文件不存在，使用空配置")
        except json.JSONDecodeError as e:
            logger.error(f"表情包数据文件格式错误: {e}")
        except Exception as e:
            logger.error(f"加载表情包数据失败: {e}")
        return memes_data