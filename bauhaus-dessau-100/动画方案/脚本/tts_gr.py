"""Minimal Gradio Space REST caller (Python 3.9, no gradio_client)."""
import json, sys, time, urllib.request, uuid, mimetypes, os
UA = {"User-Agent": "bauhaus-video-tts-sampler/0.1"}

def _req(url, data=None, headers=None, timeout=600):
    h = dict(UA); h.update(headers or {})
    r = urllib.request.Request(url, data=data, headers=h)
    return urllib.request.urlopen(r, timeout=timeout)

def upload(base, path):
    b = "----" + uuid.uuid4().hex
    fn = os.path.basename(path)
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{fn}\"\r\n"
            f"Content-Type: {mimetypes.guess_type(fn)[0] or 'audio/wav'}\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{b}--\r\n".encode()
    r = _req(base + "/gradio_api/upload", body, {"Content-Type": f"multipart/form-data; boundary={b}"})
    p = json.load(r)[0]
    return {"path": p, "meta": {"_type": "gradio.FileData"}, "orig_name": fn}

def call(base, api, data, out=None):
    r = _req(f"{base}/gradio_api/call/{api.lstrip('/')}", json.dumps({"data": data}).encode(), {"Content-Type": "application/json"})
    eid = json.load(r)["event_id"]
    s = _req(f"{base}/gradio_api/call/{api.lstrip('/')}/{eid}", timeout=900)
    ev = None
    for raw in s:
        line = raw.decode("utf-8", "replace").rstrip("\n")
        if line.startswith("event:"): ev = line[6:].strip()
        elif line.startswith("data:"):
            payload = line[5:].strip()
            if ev == "error": raise RuntimeError(f"{api}: {payload[:500]}")
            if ev == "complete":
                res = json.loads(payload)
                if out:
                    f = next((x for x in res if isinstance(x, dict) and x.get("url")), None)
                    if f is None:
                        f = next((x for x in res if isinstance(x, dict) and isinstance(x.get("value"), dict)), {}).get("value")
                    if not f: raise RuntimeError(f"no file in result: {str(res)[:300]}")
                    open(out, "wb").write(_req(f["url"]).read())
                return res
    raise RuntimeError("stream ended without result")
