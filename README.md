# comfyui_tradier

ComfyUI'yi öğrenmek ve üzerine API'ler tasarlamak için çalışma alanı. İki tarafı kapsıyor:

| Taraf | Ne işe yarar | Dosya |
|---|---|---|
| **Custom node** | ComfyUI'nin içine kendi kutucuklarını (node) eklemek | `nodes/example_nodes.py` |
| **Sunucu API'si** | Dışarıdan (script, web uygulaması, bot) workflow çalıştırmak | `client/comfy_client.py` |

```
comfyui_tradier/
├── __init__.py              # ComfyUI'nin okuduğu giriş noktası
├── nodes/example_nodes.py   # örnek node'lar: TextConcat, HttpJsonGet
├── client/comfy_client.py   # ComfyUI HTTP API istemcisi + CLI
├── workflows/               # API formatında workflow JSON'ları
└── tests/                   # ComfyUI kurmadan çalışan testler
```

## 1. ComfyUI'nin temel fikri

- Bir **workflow**, node'lardan oluşan bir graftır. Her node bir iş yapar (model yükle, prompt'u kodla, örnekle, kaydet).
- Node'lar birbirine **tipli** bağlantılarla bağlanır: `MODEL`, `CLIP`, `VAE`, `CONDITIONING`, `LATENT`, `IMAGE`, `STRING`, `INT`...
- Workflow'u kuyruğa eklediğinde ComfyUI yalnızca **değişen** node'ları yeniden çalıştırır (cache).

Klasik txt2img zinciri (`workflows/basic_txt2img_api.json`):

```
CheckpointLoader(4) ─MODEL──────────────► KSampler(3) ─LATENT─► VAEDecode(8) ─IMAGE─► SaveImage(9)
        ├─CLIP─► CLIPTextEncode(6) +  ──►     ▲   ▲                  ▲
        ├─CLIP─► CLIPTextEncode(7) −  ──►─────┘   │                  │
        └─VAE────────────────────────────────────────────────────────┘
EmptyLatentImage(5) ─LATENT───────────────────────┘
```

## 2. Custom node yazmak

Bir node sınıfı şunları tanımlar (bkz. `nodes/example_nodes.py`):

```python
class TextConcat:
    @classmethod
    def INPUT_TYPES(cls):            # girişler ve widget ayarları
        return {"required": {"text_a": ("STRING", {"multiline": True})}}
    RETURN_TYPES = ("STRING",)        # çıkış tipleri
    FUNCTION = "run"                  # çağrılacak metot
    CATEGORY = "tradier/text"         # menüdeki yer
    def run(self, text_a):
        return (text_a,)              # HER ZAMAN tuple
```

Sonra `NODE_CLASS_MAPPINGS` içinde kaydedilir. `IS_CHANGED` ile cache davranışı kontrol edilir: `HttpJsonGet` NaN döndürerek her seferinde yeniden çalışır (canlı veri için gerekli).

**ComfyUI'ye yüklemek:**

```bash
cd ComfyUI/custom_nodes
```

```bash
git clone https://github.com/berepesheni-crypto/comfyui_tradier.git
```

ComfyUI'yi yeniden başlat, sağ tık → *Add Node* → **tradier** altında node'ları gör.

## 3. ComfyUI sunucu API'si

ComfyUI çalışırken (varsayılan `http://127.0.0.1:8188`) şu uçları sunar:

| Uç | Amaç |
|---|---|
| `POST /prompt` | `{"prompt": workflow, "client_id": "..."}` → `{"prompt_id": "..."}` |
| `GET /history/{prompt_id}` | biten işin çıktıları |
| `GET /view?filename=&subfolder=&type=output` | çıktı görselini indir |
| `GET /queue` | çalışan ve bekleyen işler |
| `GET /object_info` | yüklü tüm node'ların giriş ve çıkış tanımları |
| `POST /interrupt` | çalışan işi durdur |
| `WS /ws?clientId=...` | canlı ilerleme olayları |

**API formatı:** ComfyUI arayüzünde *Workflow → Export (API)* ile kaydedilen JSON. Anahtarlar node id'leri, bağlantılar ise `["kaynak_node_id", çıkış_index]` şeklinde yazılır.

**İstemciyi kullanmak:**

```bash
python -m client.comfy_client workflows/basic_txt2img_api.json --set 6.text="a red fox in snow" --set 3.seed=123 --out outputs/
```

`--set NODE.ALAN=DEGER` workflow'daki herhangi bir girişi değiştirir. API tasarımının çekirdeği de bu: workflow'u şablon olarak tutup sadece birkaç alanı dışarı açmak.

Python'dan:

```python
from client.comfy_client import ComfyClient
client = ComfyClient("http://127.0.0.1:8188")
prompt_id, history, files = client.run(workflow, out_dir="outputs")
```

## 4. Testler

ComfyUI kurmadan çalışır (istemci testi sahte bir sunucu kullanır):

```bash
python -m unittest discover -s tests -t .
```

## Sonraki adımlar (öneri)

1. Yerelde ComfyUI kurup `basic_txt2img_api.json`'u istemciyle çalıştırmak
2. Workflow şablonlarını saran kendi REST API'n (ör. FastAPI ile `POST /generate {prompt, seed}`)
3. WebSocket ile canlı ilerleme (`/ws`)
4. Tradier gibi dış servislerin verisini node'lara bağlamak (`HttpJsonGet` bunun ilk adımı)
