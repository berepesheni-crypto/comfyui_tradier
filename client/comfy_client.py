"""ComfyUI sunucusunun HTTP API'si için küçük bir istemci (sadece standart kütüphane).

Temel akış:
  1. POST /prompt          {"prompt": <API formatında workflow>, "client_id": ...}
                           -> {"prompt_id": "..."}
  2. GET  /history/<id>    iş bitince çıktılar burada görünür
  3. GET  /view?filename=..&subfolder=..&type=output   -> görsel baytları

Diğer faydalı uçlar: GET /queue, GET /object_info (tüm node'ların tanımı),
POST /interrupt, WS /ws?clientId=... (canlı ilerleme).

Komut satırı:
  python -m client.comfy_client workflows/basic_txt2img_api.json \
      --set 6.text="a red fox in snow" --set 3.seed=42 --out outputs/
"""

import argparse
import json
import os
import time
import urllib.parse
import urllib.request
import uuid


class ComfyClient:
    def __init__(self, base_url="http://127.0.0.1:8188", timeout=30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.client_id = str(uuid.uuid4())

    # --- düşük seviye ---------------------------------------------------
    def _request(self, method, path, payload=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"} if data else {},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = resp.read()
        return body

    def _json(self, method, path, payload=None):
        return json.loads(self._request(method, path, payload) or b"{}")

    # --- API uçları -----------------------------------------------------
    def queue_prompt(self, workflow):
        """Workflow'u kuyruğa ekler, prompt_id döner."""
        res = self._json("POST", "/prompt", {"prompt": workflow, "client_id": self.client_id})
        if "error" in res:
            raise RuntimeError(f"ComfyUI reddetti: {res['error']} {res.get('node_errors', '')}")
        return res["prompt_id"]

    def get_history(self, prompt_id):
        return self._json("GET", f"/history/{prompt_id}").get(prompt_id)

    def get_queue(self):
        return self._json("GET", "/queue")

    def object_info(self, node_class=None):
        return self._json("GET", "/object_info" + (f"/{node_class}" if node_class else ""))

    def view(self, filename, subfolder="", folder_type="output"):
        q = urllib.parse.urlencode({"filename": filename, "subfolder": subfolder, "type": folder_type})
        return self._request("GET", f"/view?{q}")

    # --- yüksek seviye --------------------------------------------------
    def wait(self, prompt_id, poll=1.0, max_wait=600):
        """İş bitene kadar /history'yi yoklar."""
        deadline = time.time() + max_wait
        while time.time() < deadline:
            entry = self.get_history(prompt_id)
            if entry:
                status = entry.get("status", {})
                if status.get("status_str") == "error":
                    raise RuntimeError(f"Workflow hata verdi: {status.get('messages')}")
                return entry
            time.sleep(poll)
        raise TimeoutError(f"{prompt_id} {max_wait}s içinde bitmedi")

    def run(self, workflow, out_dir=None, **wait_kwargs):
        """Kuyruğa ekle, bekle, çıktı görsellerini (varsa) indir. Dosya yollarını döner."""
        prompt_id = self.queue_prompt(workflow)
        entry = self.wait(prompt_id, **wait_kwargs)
        saved = []
        for node_id, output in entry.get("outputs", {}).items():
            for img in output.get("images", []):
                if out_dir is None:
                    saved.append(img["filename"])
                    continue
                os.makedirs(out_dir, exist_ok=True)
                path = os.path.join(out_dir, img["filename"])
                with open(path, "wb") as f:
                    f.write(self.view(img["filename"], img.get("subfolder", ""), img.get("type", "output")))
                saved.append(path)
        return prompt_id, entry, saved


def apply_overrides(workflow, overrides):
    """'6.text=kedi' gibi ifadeleri workflow[node_id]['inputs'][alan] üzerine yazar."""
    for item in overrides:
        target, _, raw = item.partition("=")
        node_id, _, field = target.partition(".")
        if node_id not in workflow:
            raise KeyError(f"Workflow'da {node_id} id'li node yok")
        try:
            value = json.loads(raw)  # sayılar / true / listeler
        except json.JSONDecodeError:
            value = raw  # düz metin
        workflow[node_id]["inputs"][field] = value
    return workflow


def main(argv=None):
    p = argparse.ArgumentParser(description="ComfyUI API'ye workflow gönder")
    p.add_argument("workflow", help="API formatında kaydedilmiş workflow JSON dosyası")
    p.add_argument("--url", default=os.environ.get("COMFY_URL", "http://127.0.0.1:8188"))
    p.add_argument("--set", action="append", default=[], metavar="NODE.ALAN=DEGER")
    p.add_argument("--out", default="outputs")
    args = p.parse_args(argv)

    with open(args.workflow, encoding="utf-8") as f:
        workflow = apply_overrides(json.load(f), args.set)

    client = ComfyClient(args.url)
    prompt_id, _, files = client.run(workflow, out_dir=args.out)
    print(f"prompt_id={prompt_id}")
    for path in files:
        print(path)


if __name__ == "__main__":
    main()
