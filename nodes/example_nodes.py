"""Örnek ComfyUI custom node'ları.

Her node sınıfı ComfyUI'ye şu dört şeyi söyler:
  INPUT_TYPES  -> hangi girişleri alır (classmethod, dict döner)
  RETURN_TYPES -> hangi tiplerde çıkış verir (tuple)
  FUNCTION     -> çalıştırılacak metodun adı
  CATEGORY     -> sağ tık menüsünde nerede görüneceği

Metot her zaman bir tuple döndürür; uzunluğu RETURN_TYPES ile aynı olmalı.
"""

import json
import urllib.request


class TextConcat:
    """En basit node: iki metni birleştirir. Prompt'ları parça parça kurmak için."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text_a": ("STRING", {"multiline": True, "default": ""}),
                "text_b": ("STRING", {"multiline": True, "default": ""}),
                "separator": ("STRING", {"default": ", "}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "run"
    CATEGORY = "tradier/text"

    def run(self, text_a, text_b, separator):
        parts = [p for p in (text_a.strip(), text_b.strip()) if p]
        return (separator.join(parts),)


class HttpJsonGet:
    """Bir node'un içinden dış API çağırmanın örneği.

    URL'den JSON çeker ve `json_path` ile (ör. "data.items.0.name") bir alan seçer.
    İleride Tradier gibi bir servisin node'larına temel olabilir.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "url": ("STRING", {"default": "https://api.github.com/zen"}),
                "json_path": ("STRING", {"default": ""}),
                "timeout": ("INT", {"default": 10, "min": 1, "max": 120}),
            },
            "optional": {
                "auth_header": ("STRING", {"default": ""}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("result",)
    FUNCTION = "run"
    CATEGORY = "tradier/api"

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # NaN != NaN olduğu için ComfyUI her kuyrukta node'u yeniden çalıştırır
        # (yani sonuç cache'lenmez; canlı veri için gerekli).
        return float("nan")

    def run(self, url, json_path, timeout, auth_header=""):
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        if auth_header:
            req.add_header("Authorization", auth_header)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return (body,)  # JSON değilse ham metni döndür
        value = pick_path(data, json_path)
        return (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False),)


def pick_path(data, path):
    """"a.b.0.c" gibi noktalı yolu dict/list içinde takip eder."""
    if not path:
        return data
    for key in path.split("."):
        if isinstance(data, list):
            data = data[int(key)]
        else:
            data = data[key]
    return data


NODE_CLASS_MAPPINGS = {
    "TradierTextConcat": TextConcat,
    "TradierHttpJsonGet": HttpJsonGet,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TradierTextConcat": "Text Concat",
    "TradierHttpJsonGet": "HTTP JSON GET",
}
