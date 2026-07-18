#!/usr/bin/env python3
"""glm_client — 把工作委派給 NVIDIA 免費 GLM-5.2 的輕量 CLI / 函式庫。

用途：讓 Claude Code / 任何 agent 把「大量但不需要主模型親自做」的子任務
（摘要、翻譯、產生樣板碼、批次分類、草稿）丟給 NVIDIA NIM 上免費的
GLM-5.2，只把精簡結果收回來，藉此省下主模型的 token。

NVIDIA NIM 是 OpenAI 相容端點，所以這裡只用標準函式庫（urllib），
不需要安裝 openai 套件，任何有 Python 3 的環境都能跑。

環境變數：
  NVIDIA_API_KEY   必填。到 https://build.nvidia.com 註冊免費取得（nvapi-... 開頭）。
  GLM_MODEL        選填。預設 z-ai/glm-5.2。
  GLM_BASE_URL     選填。預設 https://integrate.api.nvidia.com/v1

CLI 範例：
  # 直接問
  python glm_client.py "用三句話解釋什麼是 latent diffusion"

  # 把檔案內容當上下文（stdin），prompt 說明要它做什麼
  cat big_file.py | python glm_client.py --system "你是資深工程師" \
      "幫這份程式碼寫一段 100 字的中文摘要"

  # 指定參數
  python glm_client.py -m z-ai/glm-5.2 -t 0.2 --max-tokens 800 "..."
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_MODEL = os.getenv("GLM_MODEL", "z-ai/glm-5.2")
DEFAULT_BASE_URL = os.getenv("GLM_BASE_URL", "https://integrate.api.nvidia.com/v1")


class GLMError(RuntimeError):
    """呼叫 GLM 端點失敗時丟出。"""


def ask(
    prompt: str,
    *,
    system: str | None = None,
    context: str | None = None,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    temperature: float = 0.3,
    max_tokens: int = 1024,
    api_key: str | None = None,
    timeout: int = 120,
) -> str:
    """送一次 chat completion 給 GLM，回傳純文字結果。

    context 若有值，會接在使用者訊息前面當作背景資料。
    """
    api_key = api_key or os.getenv("NVIDIA_API_KEY")
    if not api_key:
        raise GLMError(
            "NVIDIA_API_KEY 未設定。到 https://build.nvidia.com 註冊免費 key（nvapi-... 開頭），"
            "然後 export NVIDIA_API_KEY=..."
        )

    user_content = prompt if not context else f"{context}\n\n---\n\n{prompt}"
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user_content})

    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise GLMError(f"HTTP {exc.code} from GLM 端點: {detail}") from exc
    except urllib.error.URLError as exc:
        raise GLMError(f"連線失敗: {exc.reason}") from exc

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as exc:
        raise GLMError(f"回應格式非預期: {json.dumps(data)[:500]}") from exc


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="glm",
        description="把子任務委派給 NVIDIA 免費 GLM-5.2，省主模型 token。",
    )
    p.add_argument("prompt", nargs="?", help="要問 / 要它做的事。省略則從 stdin 全讀。")
    p.add_argument("-s", "--system", help="system prompt（設定角色 / 規則）")
    p.add_argument("-m", "--model", default=DEFAULT_MODEL, help=f"model id（預設 {DEFAULT_MODEL}）")
    p.add_argument("-t", "--temperature", type=float, default=0.3, help="取樣溫度（預設 0.3）")
    p.add_argument("--max-tokens", type=int, default=1024, help="最大輸出 token（預設 1024）")
    p.add_argument("--base-url", default=DEFAULT_BASE_URL, help="API base URL")
    p.add_argument(
        "--no-stdin",
        action="store_true",
        help="不要讀 stdin（預設：若 stdin 有管線輸入就當成 context）",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    piped = None
    if not args.no_stdin and not sys.stdin.isatty():
        piped = sys.stdin.read().strip() or None

    # prompt 與 stdin 的組合邏輯：
    #   - 有 prompt + 有 stdin -> prompt 是指令，stdin 是 context
    #   - 只有 stdin         -> stdin 當 prompt
    #   - 只有 prompt        -> prompt 當 prompt
    if args.prompt and piped:
        prompt, context = args.prompt, piped
    elif args.prompt:
        prompt, context = args.prompt, None
    elif piped:
        prompt, context = piped, None
    else:
        print("錯誤：沒有 prompt 也沒有 stdin 輸入。", file=sys.stderr)
        return 2

    try:
        out = ask(
            prompt,
            system=args.system,
            context=context,
            model=args.model,
            base_url=args.base_url,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
        )
    except GLMError as exc:
        print(f"[glm] {exc}", file=sys.stderr)
        return 1

    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
