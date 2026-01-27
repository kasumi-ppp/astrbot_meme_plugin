import os
import re
from typing import List, Union
from astrbot.api.star import Context, Star, register
from astrbot.api.event import filter
from astrbot.core.message.components import Image, Plain
from astrbot.api.provider import ProviderRequest
from astrbot.api import logger

from .config.config_manager import ConfigManager
from .memes.meme_manager import MemeManager


@register(
    "astrbot_meme_plugin",
    "user",
    "基于archive目录的表情包发送插件",
    "1.0",
)
class MemeSenderPlugin(Star):
    """表情包发送插件"""
    
    # 预编译正则表达式模式
    _MEME_TAG_PATTERN = re.compile(r"(<meme.*?/>|<sticker.*?/>)", re.DOTALL)
    _MEME_NAME_PATTERN = re.compile(r'name="(.*?)"')
    _MEME_REMOVE_PATTERN = re.compile(r"<(meme|sticker)\s*[^>]*\/>")
    
    def __init__(self, context: Context, config=None):
        super().__init__(context)
        # 加载配置
        if config:
            self.config = config
        else:
            self.config = context.get_config()
        # 每条消息最大表情包数量
        self.max_memes_per_message = self.config.get("max_memes_per_message", 1)
        # 是否清理表情包标签
        self.clean_meme_tags = self.config.get("clean_meme_tags", True)
        # 表情包发送频率（存储为0-100的百分比值）
        self.meme_frequency = self.config.get("meme_frequency", 50)

        # 路径设置
        self.plugin_dir = os.path.dirname(os.path.abspath(__file__))
        
        # 初始化组件
        self.config_manager = ConfigManager(self.plugin_dir)
        self.memes_data = {}
        
        # 延迟初始化其他组件，因为需要先加载配置
        self.meme_manager = None

    async def initialize(self):
        """插件初始化方法"""
        try:
            logger.info("开始初始化表情包发送插件...")
            
            # 设置默认配置
            logger.info("正在设置默认配置...")
            self.config_manager.setup_default_config()
            
            # 加载表情包数据
            logger.info("正在加载表情包数据...")
            self.memes_data = self.config_manager.load_memes_data()
            logger.info(f"已加载 {len(self.memes_data)} 个表情包分类")
            
            # 初始化其他组件
            logger.info("正在初始化其他组件...")
            self.meme_manager = MemeManager(self.config_manager.memes_dir)
            logger.info(f"表情包管理器初始化完成，表情包目录: {self.config_manager.memes_dir}")
            
            logger.info(f"表情包发送插件已初始化，发送频率: {self.meme_frequency}%，最大发送数量: {self.max_memes_per_message}")
            logger.info("表情包发送插件初始化成功！")
        except Exception as e:
            logger.error(f"表情包发送插件初始化失败: {e}")
            import traceback
            logger.error(traceback.format_exc())

    async def terminate(self):
        """插件销毁方法"""
        logger.info("表情包发送插件已停止")
    
    def on_config_update(self, config: dict):
        """配置更新事件处理方法"""
        logger.info(f"收到配置更新: {config}")
        
        # 保存旧配置值
        old_max_memes = self.max_memes_per_message
        old_frequency = self.meme_frequency
        
        # 更新插件配置
        if "max_memes_per_message" in config:
            self.max_memes_per_message = config["max_memes_per_message"]
            logger.info(f"更新最大表情包数量: {old_max_memes} → {self.max_memes_per_message}")
        if "meme_frequency" in config:
            self.meme_frequency = config["meme_frequency"]
            logger.info(f"更新表情包发送频率: {old_frequency}% → {self.meme_frequency}%")
        if "clean_meme_tags" in config:
            self.clean_meme_tags = config["clean_meme_tags"]
            logger.info(f"更新清理表情包标签设置: {self.clean_meme_tags}")
        
        logger.info(f"配置更新完成，新配置: 发送频率={self.meme_frequency}%，最大发送数量={self.max_memes_per_message}")

    @property
    def data_dir(self):
        """数据目录"""
        return self.config_manager.data_dir

    @property
    def memes_dir(self):
        """表情包目录"""
        return self.config_manager.memes_dir
    
    @filter.on_llm_request()
    async def on_llm_request(self, event, req: ProviderRequest):
        """向LLM添加表情包使用说明"""
        try:
            # 读取预设提示词
            prompt_file = os.path.join(self.plugin_dir, "llm", "meme_prompt.txt")
            meme_instruction = ""
            
            if os.path.exists(prompt_file):
                try:
                    with open(prompt_file, "r", encoding="utf-8") as f:
                        meme_instruction = f.read()
                except (IOError, UnicodeDecodeError) as e:
                    logger.error(f"读取 meme_prompt.txt 失败: {e}")
                    # 使用默认逻辑生成提示词
            else:
                # 生成表情包列表作为备用
                memes_data = {}
                archive_dir = os.path.join(self.plugin_dir, "archive")
                if os.path.exists(archive_dir):
                    for category in os.listdir(archive_dir):
                        category_dir = os.path.join(archive_dir, category)
                        if os.path.isdir(category_dir):
                            memes_data[category] = f"用于{category}相关场景"
                
                meme_list = self.meme_manager.generate_meme_list(memes_data)
                
                # 将百分比值转换为0-1.0的小数
                frequency = self.meme_frequency / 100.0
                
                # 构建提示词
                meme_instruction = f"""
在回答用户时，你可以使用表情包来增强表达效果。

使用规则：
1. 只能使用提供的表情包分类名称。
2. 使用时插入标签：<meme name="分类名称"/>
3. 每条消息最多使用 {self.max_memes_per_message} 个表情包。
4. 保持回答自然，不要过度使用表情包。
5. 根据上下文选择合适的表情包，使用概率控制在 {int(frequency * 100)}% 以内。

表情包列表：
{meme_list}
"""
            
            req.system_prompt += f"\n\n{meme_instruction}"
        except Exception as e:
            logger.error(f"向LLM添加表情包使用说明失败: {e}")
    
    @filter.on_llm_response()
    async def on_llm_response(self, event, resp):
        """处理LLM响应"""
        event.set_extra("resp", resp)
    
    @filter.on_decorating_result()
    async def on_decorating_result(self, event):
        """处理结果，替换表情包标签为图片"""
        try:
            logger.info("开始处理消息结果，替换表情包标签...")
            
            # 清理标签
            resp = event.get_extra("resp")
            if hasattr(resp, "completion_text") and self.clean_meme_tags:
                logger.info(f"清理标签前的文本: {resp.completion_text}")
                resp.completion_text = self._remove_meme_tags(resp.completion_text)
                logger.info(f"清理标签后的文本: {resp.completion_text}")
            
            # 处理消息组件
            result = event.get_result()
            logger.info(f"处理前的消息结果: {result}")
            if result and hasattr(result, "chain"):
                logger.info(f"处理前的消息链: {result.chain}")
                chain = result.chain
                new_chain = []
                
                for item in chain:
                    if isinstance(item, Plain):
                        logger.info(f"处理文本: {item.text}")
                        components = await self._process_text_with_meme(item.text)
                        logger.info(f"处理后的组件: {components}")
                        new_chain.extend(components)
                    else:
                        new_chain.append(item)
                
                result.chain = new_chain
                logger.info(f"处理后的消息链: {result.chain}")
            else:
                logger.warning("消息结果或消息链为空，跳过处理")
            
            logger.info("消息结果处理完成！")
        except Exception as e:
            logger.error(f"处理消息结果失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    async def _process_text_with_meme(self, text: str) -> List[Union[Plain, Image]]:
        """处理包含表情包标签的文本"""
        import random
        components: List[Union[Plain, Image]] = []
        meme_count = 0
        # 直接使用 self.max_memes_per_message，确保使用最新的配置值
        max_memes = self.max_memes_per_message
        # 将百分比值转换为0-1.0的小数用于随机判定
        frequency = self.meme_frequency / 100.0

        try:
            logger.info(f"开始处理文本，最大表情包数量限制: {max_memes}，发送频率: {self.meme_frequency}% ({frequency})")
            # 分割文本和标签
            parts = self._MEME_TAG_PATTERN.split(text)
            logger.info(f"分割后的文本部分数量: {len(parts)}")

            for part in parts:
                part = part.strip()
                if not part:
                    continue

                # 处理表情包标签
                if self._MEME_TAG_PATTERN.match(part):
                    # 检查是否达到最大表情包数量
                    if meme_count >= max_memes:
                        logger.info(f"已达到最大表情包数量限制 ({max_memes})，跳过当前标签: {part}")
                        continue
                    
                    # 随机概率判定
                    random_value = random.random()
                    if random_value > frequency:
                        logger.info(f"概率判定失败 (当前随机值: {random_value}, 阈值: {frequency})，跳过当前标签: {part}")
                        continue
                        
                    category = None
                    # 提取分类名称
                    name_match = self._MEME_NAME_PATTERN.search(part)
                    if name_match:
                        category = name_match.group(1)

                    # 查找并添加图片
                    if category and self.meme_manager:
                        image_path = self.meme_manager.get_meme_image_path(category)
                        if image_path:
                            components.append(Image.fromFileSystem(image_path))
                            meme_count += 1
                            logger.info(f"添加表情包 {category}，当前计数: {meme_count}/{max_memes}")
                        else:
                            # 尝试使用默认表情包
                            image_path = self.meme_manager.get_meme_image_path("happy")
                            if image_path:
                                components.append(Image.fromFileSystem(image_path))
                                meme_count += 1
                                logger.info(f"添加默认表情包，当前计数: {meme_count}/{max_memes}")
                else:
                    # 添加文本部分
                    components.append(Plain(part))

        except Exception as e:
            logger.error(f"处理表情包标签出错: {e}")
            if text.strip():
                components.append(Plain(text.strip()))

        logger.info(f"文本处理完成，添加了 {meme_count} 个表情包")
        return components
    
    def _remove_meme_tags(self, text: str) -> str:
        """移除文本中的表情包标签"""
        return self._MEME_REMOVE_PATTERN.sub("", text).strip()