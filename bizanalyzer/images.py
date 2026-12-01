"""AI image generation (OpenAI or Google Gemini) + exact-text overlay with Pillow."""
from __future__ import annotations

import base64
import io
import os

import requests
from PIL import Image, ImageDraw, ImageFont


class ImageError(RuntimeError):
    pass


def image_provider_status() -> dict[str, bool]:
    return {"openai": bool(os.getenv("OPENAI_API_KEY")), "gemini": bool(os.getenv("GEMINI_API_KEY"))}


def generate(provider: str, prompt: str, size: str = "1024x1024", reference: bytes | None = None) -> bytes:
    """Return PNG bytes. `reference` is an optional uploaded image used as a visual reference."""
    try:
        if provider == "openai":
            return _openai(prompt, size, reference)
        if provider == "gemini":
            return _gemini(prompt, size, reference)
        raise ImageError(f"Unknown image provider: {provider}")
    except ImageError:
        raise
    except KeyError as e:
        raise ImageError(f"Missing API key {e} — add it to your .env file.") from e
    except Exception as e:
        msg = str(e)
        if "429" in msg or "quota" in msg.lower():
            raise ImageError("Rate limit or quota reached on your AI key. Wait a bit or check your provider billing.") from e
        raise ImageError(f"{provider} image error: {msg[:400]}") from e


def _openai(prompt: str, size: str, reference: bytes | None) -> bytes:
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")
    if reference:
        f = io.BytesIO(_to_png(reference))
        f.name = "reference.png"
        res = client.images.edit(model=model, image=f, prompt=prompt, size=size)
    else:
        res = client.images.generate(model=model, prompt=prompt, size=size)
    return base64.b64decode(res.data[0].b64_json)


def _gemini(prompt: str, size: str, reference: bytes | None) -> bytes:
    key = os.environ["GEMINI_API_KEY"]
    model = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
    shape = {"1536x1024": "landscape 3:2", "1024x1536": "portrait 2:3"}.get(size, "square 1:1")
    parts: list[dict] = [{"text": f"{prompt}\nImage aspect ratio: {shape}."}]
    if reference:
        parts.append({"inline_data": {"mime_type": "image/png", "data": base64.b64encode(_to_png(reference)).decode()}})
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        json={"contents": [{"parts": parts}], "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}},
        timeout=180,
    )
    if r.status_code != 200:
        raise ImageError(f"Gemini error {r.status_code}: {r.text[:300]}")
    for cand in r.json().get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            data = p.get("inline_data") or p.get("inlineData")
            if data and data.get("data"):
                return _to_png(base64.b64decode(data["data"]))
    raise ImageError("Gemini returned no image (it may have declined the request). Try rewording.")


def _to_png(raw: bytes) -> bytes:
    img = Image.open(io.BytesIO(raw)).convert("RGBA")
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


# ---------- Exact text overlay (never let the AI invent wording) ----------
def _font(size: int, bold: bool = True):
    candidates = [
        "arialbd.ttf" if bold else "arial.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/Nirmala.ttf",  # Tamil-capable on Windows
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    words, lines, line = text.split(), [], ""
    for w in words:
        test = f"{line} {w}".strip()
        if draw.textlength(test, font=font) > max_w and line:
            lines.append(line)
            line = w
        else:
            line = test
    if line:
        lines.append(line)
    return lines


def overlay_text(png: bytes, title: str, lines: list[str]) -> bytes:
    img = Image.open(io.BytesIO(png)).convert("RGBA")
    W, H = img.size
    pad = int(W * 0.06)
    tfont, lfont = _font(int(W * 0.07)), _font(int(W * 0.036), bold=False)
    draw = ImageDraw.Draw(img)
    tlines = _wrap(draw, title, tfont, W - 2 * pad)
    blines = [l2 for l in lines for l2 in _wrap(draw, l, lfont, W - 2 * pad)]
    th, lh = int(W * 0.08), int(W * 0.05)
    block = len(tlines) * th + len(blines) * lh + pad * 2
    top = H - block
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(max(0, top - pad), H):
        a = int(220 * min(1, (y - (top - pad)) / (pad * 2 or 1)))
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    img = Image.alpha_composite(img, shade)
    draw = ImageDraw.Draw(img)
    y = top + pad // 2
    for t in tlines:
        draw.text((pad, y), t, font=tfont, fill="white")
        y += th
    for l in blines:
        draw.text((pad, y), l, font=lfont, fill="white")
        y += lh
    out = io.BytesIO()
    img.convert("RGB").save(out, "PNG")
    return out.getvalue()
