"""Tool handlers — ask_glm 被呼叫時實際執行的程式碼。

鐵律：
  1. 簽名永遠是 def handler(args: dict, **kwargs) -> str
  2. 回傳值永遠是 json.dumps(...) 字串
  3. 永遠不 raise，catch 後回傳 error JSON
"""

import json
import os
import urllib.error
import urllib.request

MODEL = os.getenv("GLM_MODEL", "z-ai/glm-5.2")
BASE_URL = os.getenv("GLM_BASE_URL", "https://integrate.api.nvidia.com/v1")


def ask_glm(args: dict, **kwargs) -> str:
    """把子任務委派給 NVIDIA 免費 GLM-5.2。"""
    prompt = (args.get("prompt") or "").strip()
    context = (args.get("context") or "").strip()
    system = (args.get("system") or "").strip()
    max_tokens = args.get("max_tokens") or 1024

    api_key = os.getenv("NVIDIA_API_KEY")
    if not prompt:
        return json.dumps({"error": "請提供 prompt"}, ensure_ascii=False)
    if not api_key:
        return json.dumps(
            {"error": "NVIDIA_API_KEY 未設定，到 https://build.nvidia.com 免費取得"},
            ensure_ascii=False,
        )

    user_content = prompt if not context else f"{context}\n\n---\n\n{prompt}"
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user_content})

    payload = json.dumps(
        {
            "model": MODEL,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": int(max_tokens),
            "stream": False,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE_URL.rstrip('/')}/chat/completions",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage", {})
        return json.dumps(
            {
                "model": MODEL,
                "result": text,
                "usage": usage,
            },
            ensure_ascii=False,
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        return json.dumps({"error": f"HTTP {exc.code}: {detail}"}, ensure_ascii=False)
    except urllib.error.URLError as exc:
        return json.dumps({"error": f"連線失敗: {exc.reason}"}, ensure_ascii=False)
    except (KeyError, IndexError) as exc:
        return json.dumps({"error": f"回應格式非預期: {exc}"}, ensure_ascii=False)
    except Exception as exc:  # noqa: BLE001 - handler 不可 raise
        return json.dumps({"error": f"未預期錯誤: {exc}"}, ensure_ascii=False)
