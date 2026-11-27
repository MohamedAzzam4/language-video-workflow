"""Download one model's pinned assets. Check the byte count and publisher SHA-256."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import shutil
import subprocess
from time import sleep
from urllib.request import Request, urlopen

from workflows import MODELS


def parallel_fetch(url, staging, size, workers):
    block = 32 * 2**20
    shard_dir = staging.with_name(staging.name + ".shards")
    shard_dir.mkdir(exist_ok=True)
    start = staging.stat().st_size if staging.exists() else 0
    first_stop = min((start // block + 1) * block, size)
    bounds = [(start, first_stop)] + [(offset, min(offset + block, size))
                                     for offset in range(first_stop, size, block)]

    def fetch(bound):
        left, right = bound
        part = shard_dir / str(left)
        for attempt in range(6):
            offset = left + (part.stat().st_size if part.exists() else 0)
            if offset == right:
                return part
            request = Request(f"{url}&part={offset}", headers={"Range": f"bytes={offset}-{right - 1}"})
            try:
                with urlopen(request, timeout=45) as response:
                    if (response.status != 206 or response.headers.get("Content-Range")
                            != f"bytes {offset}-{right - 1}/{size}"):
                        raise OSError("Download server returned a mismatched byte range.")
                    with part.open("ab") as out:
                        shutil.copyfileobj(response, out, length=512 * 1024)
                if part.stat().st_size != right - left:
                    raise OSError("Incomplete byte range.")
                return part
            except OSError:
                if attempt == 5:
                    raise
                sleep(2 + attempt)

    with ThreadPoolExecutor(max_workers=workers) as pool, staging.open("ab") as output:
        for index, part in enumerate(pool.map(fetch, bounds), 1):
            with part.open("rb") as source:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            output.flush()
            part.unlink()
            if index % 8 == 0 or index == len(bounds):
                print(f"{staging.name}: {output.tell() / 1e9:.2f}/{size / 1e9:.2f} GB", flush=True)
    for residual in shard_dir.iterdir():
        if residual.is_file() and residual.name.isdecimal():
            residual.unlink()
    shard_dir.rmdir()


def download(installation, model, workers):
    for entry in MODELS[model]["files"]:
        target = installation / "models" / entry["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        staging = target.with_suffix(target.suffix + ".part")
        present = target if target.is_file() else staging
        if not target.exists() and (not staging.exists() or staging.stat().st_size != entry["size"]):
            url = f"https://huggingface.co/{entry['repo']}/resolve/{entry['revision']}/{entry['remote']}?download=true"
            print(f"Downloading {entry['path']} ({entry['size'] / 1e9:.2f} GB)", flush=True)
            if workers > 1 and entry["size"] >= 1_000_000_000:
                parallel_fetch(url, staging, entry["size"], workers)
            else:
                subprocess.run(["curl.exe", "--fail", "--location", "--retry", "5", "--retry-delay", "4",
                                "--connect-timeout", "45", "--continue-at", "-", "--silent", "--show-error",
                                "--output", str(staging), url], check=True)
        if present.stat().st_size != entry["size"]:
            raise ValueError(f"Unexpected size for {present}.")
        with present.open("rb") as handle:
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()
        if checksum != entry["sha256"]:
            raise ValueError(f"Checksum mismatch for {present}; keep it out of ComfyUI.")
        if present == staging:
            staging.replace(target)
        print(f"Verified {target.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installation", type=Path)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--workers", type=int, choices=range(1, 25), default=12)
    opts = parser.parse_args()
    download(opts.installation.resolve(), opts.model, opts.workers)
