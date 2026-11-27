"""Local image validation, stock search and provenance."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from PIL import Image, ImageOps

LIMIT = 24 * 1024 * 1024
PROVIDERS = {
    "pexels": ("https://api.pexels.com/v1/search", "PEXELS_API_KEY", "https://www.pexels.com/license/"),
    "pixabay": ("https://pixabay.com/api/", "PIXABAY_API_KEY", "https://pixabay.com/service/license-summary/"),
}
HOSTS = {"api.pexels.com", "images.pexels.com", "pixabay.com", "cdn.pixabay.com"}


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(value, file, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            file.write("\n")
        except BaseException:
            file.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect_image(data):
    if len(data) > LIMIT:
        raise ValueError("Image exceeds 24 MiB.")
    with Image.open(io.BytesIO(data)) as image:
        if image.format not in ("JPEG", "PNG", "WEBP") or getattr(image, "is_animated", False):
            raise ValueError("Use a still JPEG, PNG or WebP image.")
        if image.width * image.height > 40_000_000:
            raise ValueError("Image exceeds 40 megapixels.")
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        image = ImageOps.exif_transpose(image)
        image.load()
        width, height = image.size
    if max(width, height) < 800 or min(width, height) < 420:
        raise ValueError(f"Image {width}×{height} is below the minimum resolution.")
    return dict(width=width, height=height, sha256=digest(data))


def allowed(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in HOSTS:
        raise ValueError("Stock provider returned an unexpected image host.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, provider, headers=None):
    allowed(url)
    try:
        with build_opener(NoRedirect).open(Request(url, headers=headers or {}), timeout=15) as response:
            data = response.read(LIMIT + 1)
    except HTTPError as exc:
        retry = (exc.headers.get("Retry-After") or "") if exc.headers else ""
        hint = f" (retry after {retry} seconds)" if retry.isascii() and retry.isdigit() else ""
        raise ValueError(f"{provider}: HTTP {exc.code}{hint}.") from None
    except (URLError, TimeoutError, OSError):
        raise ValueError(f"{provider}: network request failed.") from None
    if len(data) > LIMIT:
        raise ValueError(f"{provider}: response exceeds 24 MiB.")
    return data


def search(provider, query, count, cache, statistics):
    endpoint, key_name, license_url = PROVIDERS[provider]
    query = " ".join(query.casefold().split())
    cache_file = cache / f"{provider}-{digest(f'{count}:{query}'.encode())}.json"
    if cache_file.is_file() and time.time() - cache_file.stat().st_mtime < 86400:
        raw = load(cache_file)
        statistics["search_cache_hits"] += 1
    else:
        key = os.environ.get(key_name)
        if not key:
            raise ValueError(f"{provider}: set {key_name} to enable search.")
        headers = {"User-Agent": "LanguageVideoWorkflow/1"}
        if provider == "pexels":
            headers["Authorization"] = key
            params = dict(query=query, orientation="landscape", per_page=count)
        else:
            params = dict(key=key, q=query[:100], image_type="photo", orientation="horizontal",
                          min_width=800, min_height=420, safesearch="true", per_page=max(3, count))
        statistics["search_requests"] += 1
        raw = json.loads(fetch(f"{endpoint}?{urlencode(params)}", provider, headers))
        dump(cache_file, raw)
    results = []
    for hit in raw.get("photos" if provider == "pexels" else "hits", [])[:count]:
        if provider == "pexels":
            url = hit.get("src", {}).get("large2x")
            description, attribution, source = hit.get("alt"), hit.get("photographer"), hit.get("url")
            width, height = hit.get("width"), hit.get("height")
        else:
            url = hit.get("largeImageURL")
            description, attribution, source = hit.get("tags"), hit.get("user"), hit.get("pageURL")
            width, height = hit.get("imageWidth"), hit.get("imageHeight")
        if url and source and attribution and type(width) is int and type(height) is int and min(width, height) > 0:
            results.append(dict(asset_id=f"{provider}-{hit['id']}", source=provider, source_url=source,
                                description=description or "", attribution=attribution, license=license_url,
                                width=width, height=height, style="stock_photography", url=url, tags=[]))
    return results


def local_assets(index):
    if index is None:
        return []
    assets = []
    for asset in load(index):
        if (not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", asset["asset_id"])
                or not asset.get("license") or not asset.get("attribution")):
            raise ValueError("Each local asset needs a safe ID, license and attribution.")
        asset = dict(asset)
        path = (index.parent / asset["file"]).resolve()
        if not path.is_relative_to(index.parent.resolve()):
            raise ValueError("Asset files must be inside the library directory.")
        asset["path"] = path
        assets.append(asset)
    if len({a["asset_id"] for a in assets}) != len(assets):
        raise ValueError("Duplicate asset IDs in the local library.")
    return assets


def import_image(index, path, asset):
    """Import an owned or reusable illustration or photograph with its provenance."""
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", asset["asset_id"]):
        raise ValueError("Use a lowercase asset ID beginning with a letter.")
    data = path.read_bytes()
    info = inspect_image(data)
    assets = load(index) if index.is_file() else []
    for previous in assets:
        if previous.get("sha256") == info["sha256"] and previous["style"] == asset["style"]:
            return previous
        if previous["asset_id"] == asset["asset_id"]:
            raise ValueError(f"Asset ID {asset['asset_id']} already has a different image.")
    stored = index.parent / "images" / f"{info['sha256']}{path.suffix.lower()}"
    stored.parent.mkdir(parents=True, exist_ok=True)
    if not stored.is_file():
        stored.write_bytes(data)
    entry = {**asset, **info, "file": stored.relative_to(index.parent).as_posix()}
    dump(index, [*assets, entry])
    return entry


def main():
    parser = argparse.ArgumentParser(description="Import an owned or licensed local image.")
    parser.add_argument("index", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--style", choices=load(Path(__file__).with_name("visual_styles.json")), required=True)
    parser.add_argument("--tag", action="append", default=[])
    parser.add_argument("--source", choices=("local", "generated", *PROVIDERS), default="local")
    parser.add_argument("--source-url", default="")
    parser.add_argument("--license", required=True)
    parser.add_argument("--attribution", required=True)
    args = parser.parse_args()
    if not all(value.strip() for value in (args.license, args.attribution, args.description)):
        parser.error("Provide a description, attribution and applicable license.")
    if args.source in PROVIDERS and not args.source_url.startswith("https://"):
        parser.error("Stock images require the original HTTPS source page.")
    try:
        entry = import_image(args.index, args.image, dict(asset_id=args.id, description=args.description,
                             style=args.style, tags=args.tag, source=args.source, source_url=args.source_url,
                             license=args.license, attribution=args.attribution))
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"Image import: {exc}\n")
    print(entry["asset_id"], entry["sha256"])


if __name__ == "__main__":
    main()
