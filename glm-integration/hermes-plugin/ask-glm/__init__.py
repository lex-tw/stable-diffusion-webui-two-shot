"""ask-glm plugin — 註冊 ask_glm 工具。

把 NVIDIA 免費 GLM-5.2 當成一件「武器」讓冒險者呼叫，
用來委派省魔力（token）的子任務。
"""

import logging

from . import schemas, tools

logger = logging.getLogger(__name__)


def register(ctx):
    """Hermes 啟動時呼叫，把工具接上去。"""
    ctx.register_tool(
        name="ask_glm",
        toolset="ask-glm",
        schema=schemas.ASK_GLM,
        handler=tools.ask_glm,
    )
    logger.info("ask-glm plugin 已註冊，委派模型：%s", tools.MODEL)
