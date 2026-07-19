"""Tool schemas — LLM 讀這個來決定要不要呼叫工具。"""

ASK_GLM = {
    "name": "ask_glm",
    "description": (
        "把一個子任務委派給 NVIDIA 免費的 GLM-5.2 模型並收回結果。"
        "當任務是『大量但不需要你親自逐步推理』的工作時使用，例如："
        "摘要一長段文字、翻譯、產生程式碼樣板、批次分類、寫初稿、"
        "整理格式。用它可以省下主模型的 token / 成本。"
        "需要高精度推理或牽涉當前對話深層上下文的任務不要委派。"
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "prompt": {
                "type": "string",
                "description": "要 GLM 做的事（指令）。寫清楚期望的輸出格式。",
            },
            "context": {
                "type": "string",
                "description": "選填。要處理的原始資料 / 背景文字（會附在指令前）。",
            },
            "system": {
                "type": "string",
                "description": "選填。設定 GLM 的角色或規則（system prompt）。",
            },
            "max_tokens": {
                "type": "integer",
                "description": "選填。最大輸出長度，預設 1024。",
            },
        },
        "required": ["prompt"],
    },
}
