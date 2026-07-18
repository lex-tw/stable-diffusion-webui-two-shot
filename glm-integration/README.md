# GLM-5.2 委派工具（NVIDIA 免費 API）

把 **NVIDIA NIM 上免費的 GLM-5.2** 當成一個可呼叫的工具，讓 agent 把
「大量但不需要主模型親自做」的子任務（摘要、翻譯、產生樣板碼、批次分類、
草稿）丟給它，只收回精簡結果，藉此**省下主模型的 token**。

兩個接法都在這裡：

1. **Claude Code 這邊** → 一支 CLI（`glm`），用 Bash 直接呼叫。
2. **Hermes 那邊** → 一個 Plugin（`ask-glm`），把它註冊成 agent 可呼叫的工具。

底層是同一個 OpenAI 相容端點：

| 項目 | 值 |
|------|-----|
| Base URL | `https://integrate.api.nvidia.com/v1` |
| Model id | `z-ai/glm-5.2` |
| 相容格式 | OpenAI Chat Completions |
| 費用 | 免費（NVIDIA build 帳號有額度） |

---

## 0. 先拿一把免費 key

1. 到 <https://build.nvidia.com> 註冊、驗證 email。
2. 開 [GLM-5.2 頁面](https://build.nvidia.com/z-ai/glm-5.2)，點 **Get API Key**，複製 `nvapi-...`。
3. 設環境變數：

```bash
export NVIDIA_API_KEY=nvapi-xxxxxxxx
```

（或複製 `.env.example` 成 `.env` 填進去。）

---

## 1. Claude Code 這邊：CLI 委派

```bash
# 加進 PATH（或直接用完整路徑）
export PATH="$PWD/glm-integration:$PATH"

# 直接問
glm "用三句話解釋 latent diffusion"

# 把檔案內容當 context，prompt 說明要做什麼 —— 這是最省 token 的用法：
# 大檔內容不進主模型，只有精簡結果回來
cat some_module.py | glm -s "你是資深工程師" "幫這份程式碼寫 100 字中文摘要"

# 參數
glm -m z-ai/glm-5.2 -t 0.2 --max-tokens 800 "..."
```

Claude 在對話中可以直接用 Bash 呼叫 `glm ...`，把批次 / 樣板類工作外包，
自己只保留判斷與整合。純標準函式庫，不需 `pip install`。

---

## 2. Hermes 那邊：Plugin 委派

把 plugin 資料夾放到 Hermes 的 plugins 目錄：

```bash
cp -r glm-integration/hermes-plugin/ask-glm ~/.hermes/plugins/
export NVIDIA_API_KEY=nvapi-xxxxxxxx   # 或寫進 Hermes 的 .env
```

重啟 Hermes 後，冒險者就多了一件武器 `ask_glm`。它會在遇到
「可外包省魔力」的子任務時自己呼叫。手動測試：

```bash
hermes chat --toolsets ask-glm -q "用 ask_glm 把這段話翻成英文：今天天氣很好"
```

Plugin 結構（依 hermes-dev-guide 的三檔式）：

```
ask-glm/
├── plugin.yaml    # 清單：宣告工具 + 需要的 env
├── schemas.py     # LLM 看的工具說明書
├── tools.py       # 實際呼叫 GLM 的 handler
└── __init__.py    # 註冊
```

---

## 檔案總覽

| 檔案 | 用途 |
|------|------|
| `glm_client.py` | 核心 client + CLI（Claude Code 用） |
| `glm` | CLI 入口 shim |
| `hermes-plugin/ask-glm/` | Hermes plugin |
| `.env.example` | key 範本 |

---

## 什麼該委派、什麼不該

**適合外包給 GLM（省 token）：** 摘要、翻譯、格式轉換、產生樣板 / 重複性程式碼、
批次分類與標註、初稿、把長文抽成重點。

**留給主模型：** 需要當前對話深層上下文的判斷、高精度推理、
牽涉安全 / 正確性的關鍵決策、需要你既有記憶的任務。
