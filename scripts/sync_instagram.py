"""Sync public Instagram media and generate optimized WebP images."""

import json
import os
import io
import re
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone
from PIL import Image, ImageOps

ACCOUNT = "17841406004858008"
USERNAME = "electrontattoos"
TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
BASE = "https://graph.facebook.com/v27.0/"
OUTPUT = Path("images/instagram")

Image.MAX_IMAGE_PIXELS = 25000000

if not TOKEN:
    raise SystemExit("Instagram secret is not configured.")

def get(path, **params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url,
        headers={"Authorization": "Bearer " + TOKEN}
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except (urllib.error.URLError, ValueError):
        raise SystemExit(
            "Instagram request failed; verify token scope and account access."
        ) from None

def safe_url(value, instagram=False):
    if not isinstance(value, str):
        return None
    url = urllib.parse.urlsplit(value)
    host = url.hostname or ""
    if url.scheme != "https" or not host or url.username or url.password:
        return None
    if instagram and not (
        host == "instagram.com" or host.endswith(".instagram.com")
    ):
        return None
    return value

def optimize_image(url, media_id):
    if not re.fullmatch(r"[0-9]+", media_id):
        return {}

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        content = response.read(20 * 1024 * 1024 + 1)

    if len(content) > 20 * 1024 * 1024:
        raise ValueError("Image exceeds size limit")

    with Image.open(io.BytesIO(content)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")

        result = {
            "width": image.width,
            "height": image.height
        }

        for width, quality in [(360, 82), (720, 85)]:
            resized = image.copy()

            if resized.width > width:
                height = max(
                    1,
                    round(resized.height * width / resized.width)
                )
                resized = resized.resize(
                    (width, height),
                    Image.Resampling.LANCZOS
                )

            path = OUTPUT / f"{media_id}-{width}.webp"

            resized.save(
                path,
                format="WEBP",
                quality=quality,
                method=6
            )

            result[f"image_{width}"] = path.as_posix()
            result[f"width_{width}"] = resized.width

        return result

profile = get(ACCOUNT, fields="id,username")

if profile.get("username", "").lower() != USERNAME:
    raise SystemExit("Instagram account mismatch; refusing to publish.")

media = get(
    ACCOUNT + "/media",
    fields=(
        "id,caption,media_type,media_url,thumbnail_url,"
        "permalink,timestamp,"
        "children{media_type,media_url,thumbnail_url}"
    ),
    limit=12
)

OUTPUT.mkdir(parents=True, exist_ok=True)

posts = []
optimized = 0

for item in media.get("data", []):
    kind = item.get("media_type")
    media_id = str(item.get("id", ""))

    image = (
        item.get("thumbnail_url")
        if kind == "VIDEO"
        else item.get("media_url")
    )

    if not image and kind == "CAROUSEL_ALBUM":
        children = item.get("children", {}).get("data", [])
        if children:
            first = children[0]
            image = (
                first.get("thumbnail_url")
                if first.get("media_type") == "VIDEO"
                else first.get("media_url")
            )

    image = safe_url(image)
    link = safe_url(item.get("permalink"), True)

    if not image or not link:
        continue

    post = {
        "id": media_id,
        "caption": str(item.get("caption", "")),
        "type": kind,
        "image": image,
        "permalink": link,
        "timestamp": item.get("timestamp")
    }

    try:
        variants = optimize_image(image, media_id)
        post.update(variants)
        if variants:
            optimized += 1
    except Exception:
        print("Image optimization unavailable; using original URL.")

    posts.append(post)

if not posts:
    raise SystemExit("No displayable Instagram media; preserving current site.")

out = Path("instagram-feed.json")

out.write_text(
    json.dumps(
        {
            "username": USERNAME,
            "updated": datetime.now(timezone.utc).isoformat(),
            "posts": posts
        },
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print(f"Validated {len(posts)} public Instagram posts.")
print(f"Optimized {optimized}/{len(posts)} Instagram images.")
