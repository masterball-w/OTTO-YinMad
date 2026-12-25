#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal local ComfyUI API client: submit a workflow template with prompt/image placeholders and fetch outputs.

Use for the "本地 ComfyUI 使用电棍/山泥若/炫狗形象生成新画面" part of the skill:
  1. Export a workflow in ComfyUI (Settings -> Enable Dev mode -> Save (API Format)) as workflow_api.json.
  2. Put placeholders in string inputs:
       {{PROMPT}}     positive prompt text
       {{NEGATIVE}}   negative prompt text (optional)
       {{SEED}}       integer seed (optional)
       {{IMAGE0}}, {{IMAGE1}} ...  names of uploaded input images (pass --image file0 --image file1)
  3. Start ComfyUI locally (default http://127.0.0.1:8188), e.g. from its install dir:
       python main.py --listen 127.0.0.1 --port 8188
  4. Run:
       python comfy_gen.py --workflow wf.json --prompt "电棍在动物世界纪录片中..." \
           --image ref_otto.png --image scene_bg.png --out-dir work/otto/comfy_out --seed 42

This is deliberately model/workflow-agnostic: any graph that accepts text + image can be driven.
For video models (Wan/Veo/Seedance local workflows) the output may be .webp/.mp4; all outputs are downloaded.
"""
from __future__ import annotations
import argparse, json, mimetypes, os, sys, time, urllib.request, urllib.parse, uuid
from pathlib import Path


def _req(server, path, data=None, headers=None, method=None):
    url = server.rstrip("/") + path
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def upload_image(server, path):
    boundary = "----zcode" + uuid.uuid4().hex
    name = os.path.basename(path)
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    body = []
    body.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode())
    body.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
                f"Content-Type: {ctype}\r\n\r\n".encode())
    body.append(Path(path).read_bytes())
    body.append(f"\r\n--{boundary}--\r\n".encode())
    data = b"".join(body)
    r = _req(server, "/upload/image", data=data,
             headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    return json.loads(r.decode("utf-8"))["name"]


def substitute(obj, mapping):
    if isinstance(obj, dict):
        return {k: substitute(v, mapping) for k, v in obj.items()}
    if isinstance(obj, list):
        return [substitute(v, mapping) for v in obj]
    if isinstance(obj, str):
        s = obj
        for k, v in mapping.items():
            if s == "{{" + k + "}}":
                return v
            s = s.replace("{{" + k + "}}", str(v))
        return s
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", required=True, help="ComfyUI API-format workflow json with {{PROMPT}}/{{IMAGE0}}...")
    ap.add_argument("--server", default="http://127.0.0.1:8188")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--negative", default="")
    ap.add_argument("--seed", type=int, default=-1)
    ap.add_argument("--image", action="append", default=[], help="input image(s); referenced as {{IMAGE0}}, {{IMAGE1}}...")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--timeout", type=float, default=1800.0)
    ap.add_argument("--dry-run", action="store_true", help="only validate/substitute and print, do not submit")
    a = ap.parse_args()
    wf = json.load(open(a.workflow, encoding="utf-8"))
    mapping = {"PROMPT": a.prompt, "NEGATIVE": a.negative,
               "SEED": a.seed if a.seed >= 0 else int(time.time()) % (2 ** 31 - 1)}
    raw = json.dumps(wf, ensure_ascii=False)
    names = []
    for i, p in enumerate(a.image):
        if not os.path.exists(p):
            raise SystemExit("missing input image: " + p)
        names.append(p)
    if a.dry_run:
        for i, p in enumerate(names):
            mapping[f"IMAGE{i}"] = os.path.basename(p)
        wf2 = substitute(wf, mapping)
        print(json.dumps(wf2, ensure_ascii=False, indent=1)[:3000])
        return
    for i, p in enumerate(names):
        up = upload_image(a.server, p)
        mapping[f"IMAGE{i}"] = up
        print("uploaded", p, "->", up, flush=True)
    wf2 = substitute(wf, mapping)
    if "{{" in json.dumps(wf2, ensure_ascii=False):
        print("WARN: unresolved {{...}} placeholders remain", file=sys.stderr)
    client_id = "otto-yinmad-" + uuid.uuid4().hex[:8]
    payload = json.dumps({"prompt": wf2, "client_id": client_id}).encode("utf-8")
    res = json.loads(_req(a.server, "/prompt", data=payload,
                          headers={"Content-Type": "application/json"}).decode("utf-8"))
    if "prompt_id" not in res:
        raise SystemExit("submit failed: " + json.dumps(res, ensure_ascii=False)[:800])
    pid = res["prompt_id"]
    print("submitted prompt_id", pid, flush=True)
    out_dir = Path(a.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    while time.time() - t0 < a.timeout:
        try:
            hist = json.loads(_req(a.server, "/history/" + pid).decode("utf-8"))
        except Exception as e:
            hist = {}
        if pid in hist:
            rec = hist[pid]
            outputs = rec.get("outputs", {})
            saved = []
            for node_id, out in outputs.items():
                for key in ("images", "gifs", "videos", "audio"):
                    for item in out.get(key, []) or []:
                        fn = item.get("filename")
                        if not fn:
                            continue
                        q = urllib.parse.urlencode({"filename": fn, "subfolder": item.get("subfolder", ""),
                                                    "type": item.get("type", "output")})
                        data = _req(a.server, "/view?" + q)
                        dest = out_dir / fn
                        dest.write_bytes(data)
                        saved.append(str(dest))
                        print("saved", dest, flush=True)
            print("done", len(saved), "outputs"); return
        time.sleep(3)
    raise SystemExit("timeout waiting for ComfyUI result")


if __name__ == "__main__":
    main()
