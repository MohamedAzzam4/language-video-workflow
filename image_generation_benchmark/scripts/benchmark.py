"""Submit local ComfyUI jobs sequentially and record actual GPU and RAM measurements."""

import argparse
from contextlib import contextmanager
import csv
import json
from pathlib import Path
import subprocess
from threading import Event, Thread
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import uuid

import psutil
import pynvml
import websocket
from PIL import Image

from workflows import MODELS, PROMPTS, ROOT, canvas, graph, jobs, prompt_for, read_json, write_json


def fetch(base, path, data=None):
    headers = {"Content-Type": "application/json"} if data is not None else {}
    encoded = json.dumps(data).encode("utf-8") if data is not None else None
    req = Request(base + path, data=encoded, headers=headers)
    try:
        with urlopen(req, timeout=6) as result:
            return result.read()
    except HTTPError as exc:
        details = exc.read(6000).decode("utf-8", errors="replace")
        raise ValueError(f"ComfyUI HTTP {exc.code}: {details}") from exc


def records(base, path, data=None):
    return json.loads(fetch(base, path, data))


def readings(handle, process):
    gpu = pynvml.nvmlDeviceGetMemoryInfo(handle)
    util = pynvml.nvmlDeviceGetUtilizationRates(handle).gpu
    ram = psutil.virtual_memory()
    return (gpu.used / 2**20, util, process.memory_info().rss / 2**20, ram.used / 2**20,
            ram.available / 2**20)


@contextmanager
def sample(handle, process):
    values = [readings(handle, process)]
    stop = Event()

    def monitor():
        while not stop.wait(.2):
            try:
                values.append(readings(handle, process))
            except psutil.NoSuchProcess:
                break

    worker = Thread(target=monitor, daemon=True)
    worker.start()
    try:
        yield values
    finally:
        stop.set()
        worker.join()


def stats(values):
    gpu, util, rss, ram, free = zip(*values)
    return dict(telemetry_samples=len(values), baseline_gpu_mib=round(gpu[0], 1),
                peak_total_gpu_mib=round(max(gpu), 1), peak_device_increase_mib=round(max(gpu) - gpu[0], 1),
                peak_process_rss_mib=round(max(rss), 1), baseline_process_rss_mib=round(rss[0], 1),
                peak_system_ram_mib=round(max(ram), 1), min_available_ram_mib=round(min(free), 1),
                gpu_util_peak_pct=max(util), gpu_util_mean_pct=round(sum(util) / len(util), 1))


def local_processes(pid):
    try:
        root = psutil.Process(pid)
        return [root, *root.children(recursive=True)]
    except psutil.NoSuchProcess:
        return []


def job_id(job):
    return "r{round}-{model}-{style}-{scene}-{width}x{height}-{seed}".format(**job)


def run_one(base, job, model, out, handle, process, log_path):
    name = job_id(job)
    prompt = prompt_for(job)
    api, _ = graph(model, prompt, job["width"], job["height"], job["seed"], name)
    row = {**job, "id": name, "model_name": model["name"], "prompt": prompt,
           "negative_prompt": PROMPTS["negative"] if model["negative"] else "",
           "sampling_steps": model["steps"], "sampler": model["sampler"], "scheduler": model["scheduler"],
           "cfg": model["cfg"], "batch_size": 1, "model_bytes": sum(f["size"] for f in model["files"]),
           "checkpoint": ", ".join(Path(f["path"]).name for f in model["files"]),
           "status": "error", "error": "", "image": "", "cold_generation_seconds": None,
           "warm_generation_seconds": None, "oom": False}
    since = log_path.stat().st_size
    prompt_id, client = str(uuid.uuid4()), str(uuid.uuid4())
    ws = websocket.create_connection(base.replace("http:", "ws:", 1) + "/ws?clientId=" + client, timeout=2)
    timings = {}
    active, active_since = None, None
    stage_timeout = 1200
    with sample(handle, process) as values:
        started = monotonic()
        try:
            result = records(base, "/prompt", dict(prompt=api, prompt_id=prompt_id, client_id=client))
            prompt_id = result["prompt_id"]
            while monotonic() - started < stage_timeout:
                if not process.is_running():
                    raise RuntimeError("ComfyUI exited while generating.")
                try:
                    message = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if not isinstance(message, str):
                    continue
                event = json.loads(message)
                event_data = event.get("data", {})
                if event_data.get("prompt_id") != prompt_id:
                    continue
                if event["type"] in ("executing", "execution_error", "execution_success", "execution_interrupted"):
                    now = monotonic()
                    if active and active in api:
                        timings[active] = now - active_since
                    active, active_since = event_data.get("node"), now
                    if event["type"] == "execution_error":
                        raise RuntimeError(event_data.get("exception_message", "ComfyUI execution error"))
                    if event["type"] == "execution_interrupted":
                        raise RuntimeError("ComfyUI execution interrupted.")
                    if event["type"] == "execution_success" or not active:
                        break
            else:
                raise RuntimeError("Generation timed out.")
            result = {}
            for attempt in range(40):
                result = records(base, "/history/" + prompt_id).get(prompt_id, {})
                if result:
                    break
                sleep(.1)
            samples = [image for node in result.get("outputs", {}).values() for image in node.get("images", [])]
            if len(samples) != 1:
                raise RuntimeError(f"Expected one output image, received {len(samples)}.")
            elapsed = monotonic() - started
            image = out / f"{name}.png"
            image.parent.mkdir(parents=True, exist_ok=True)
            image.write_bytes(fetch(base, "/view?" + urlencode(samples[0])))
            with Image.open(image) as decoded:
                if decoded.size != (job["width"], job["height"]):
                    raise ValueError(f"Decoded size {decoded.size} differs from requested resolution.")
                decoded.verify()
            row.update(status="ok", image=image.relative_to(ROOT).as_posix(),
                       generation_seconds=round(elapsed, 3))
        except (RuntimeError, ValueError, OSError) as exc:
            row["error"] = str(exc)
            row["oom"] = "out of memory" in str(exc).lower() or "outofmemory" in str(exc).lower()
            row["generation_seconds"] = round(monotonic() - started, 3)
        finally:
            ws.close()

    with log_path.open("rb") as log:
        log.seek(since)
        content = log.read().decode("utf-8", errors="replace")
    for line in content.splitlines():
        if line.startswith("BENCH_JOB "):
            metric = json.loads(line.removeprefix("BENCH_JOB "))
            if metric.pop("prompt_id") == prompt_id:
                row.update(metric)
    row.update(stats(values))
    row["model_loading_seconds"] = round(sum(elapsed for ident, elapsed in timings.items()
                                               if "Loader" in api[ident]["class_type"]), 3)
    row["cpu_offload_log"] = " | ".join(line.strip() for line in content.splitlines()
                                         if any(phrase in line.lower() for phrase in
                                                ("offload", "loaded partially", "dynamic vram loading")))[:3000]
    return row


def save(rows):
    document = ROOT / "results.json"
    write_json(document, rows)
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with (ROOT / "results.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installation", type=Path, required=True)
    parser.add_argument("--python", type=Path, help="Defaults to installation/.venv/Scripts/python.exe.")
    parser.add_argument("--round", type=int, choices=(1, 2, 3, 4), required=True)
    parser.add_argument("--model", choices=MODELS, action="append", required=True)
    parser.add_argument("--style", choices=PROMPTS["styles"], default="flat")
    parser.add_argument("--width", type=int, choices=(768, 1024, 1280), default=1024)
    parser.add_argument("--port", type=int, default=8189)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--scene", action="append", help="Run only the specified scene IDs.")
    parser.add_argument("--seed-offset", type=int, default=0, help="Add to production seeds for reviewed retakes.")
    parser.add_argument("--retry-errors", action="store_true")
    args = parser.parse_args()
    if args.seed_offset and args.round != 4:
        parser.error("Only production retakes can change the fixed benchmark seeds.")

    path = ROOT / "results.json"
    rows = read_json(path) if path.is_file() else []
    results = {row["id"]: row for row in rows}
    install = args.installation.resolve()
    comfy = install / "ComfyUI"
    python = args.python.resolve() if args.python else install / ".venv/Scripts/python.exe"
    base = f"http://127.0.0.1:{args.port}"
    pynvml.nvmlInit()
    handle = pynvml.nvmlDeviceGetHandleByIndex(0)
    (ROOT / "logs").mkdir(exist_ok=True)
    out = ROOT / "outputs"
    if args.round == 4:
        out /= "production_attempts"
    for model_id in args.model:
        model = MODELS[model_id]
        plan = list(jobs(args.round, [model_id], args.width, args.style))
        if args.scene:
            if set(args.scene) - {job["scene"] for job in plan}:
                parser.error("Unknown scene ID for this round.")
            plan = [job for job in plan if job["scene"] in args.scene]
        for job in plan:
            job["seed"] += args.seed_offset
            if args.seed_offset:
                job["seed_offset"] = args.seed_offset
        queued = [job for job in plan if job_id(job) not in results or
                  (args.retry_errors and results[job_id(job)]["status"] != "ok")]
        if not queued:
            continue
        for file in model["files"]:
            weight = install / "models" / file["path"]
            if not weight.is_file() or weight.stat().st_size != file["size"]:
                parser.error(f"Missing or incomplete checkpoint: {weight}")
        try:
            records(base, "/system_stats")
        except (URLError, TimeoutError, ConnectionResetError):
            pass
        else:
            parser.error(f"ComfyUI port {args.port} already in use.")
        command = [str(python), "-u", str(Path(__file__).with_name("serve.py")), str(comfy),
                   "--base-directory", str(install), "--port", str(args.port), "--listen", "127.0.0.1",
                   "--offline", "--disable-all-custom-nodes", "--reserve-vram", "1.5", "--lowvram"]
        if model["family"] == "flux1":
            command += ["--whitelist-custom-nodes", "ComfyUI-GGUF", "--disable-dynamic-vram"]
        log = ROOT / "logs" / f"{model_id}-r{args.round}-{uuid.uuid4().hex[:8]}.log"
        with log.open("wb") as output:
            process = subprocess.Popen(command, cwd=comfy, stdout=output, stderr=subprocess.STDOUT)
        boot = monotonic()
        cold = True
        try:
            for attempt in range(960):
                if process.poll() is not None:
                    raise RuntimeError(f"ComfyUI exited on startup. Read {log}")
                try:
                    records(base, "/system_stats")
                    break
                except (URLError, TimeoutError, ConnectionResetError):
                    sleep(.5)
            else:
                raise RuntimeError(f"ComfyUI startup timed out. Read {log}")
            boot_seconds = round(monotonic() - boot, 3)
            environment = log.read_text(encoding="utf-8", errors="replace")
            runtime = next((json.loads(line.removeprefix("BENCH_ENV ")) for line in environment.splitlines()
                            if line.startswith("BENCH_ENV ")), {})
            info = records(base, "/object_info")
            template = dict(queued[0], scene="shopping", style=args.style, round=1)
            api, graph_pos = graph(model, prompt_for(template), args.width, args.width * 9 // 16, 58231)
            write_json(ROOT / "workflows" / f"{model_id}_api.json", api)
            write_json(ROOT / "workflows" / f"{model_id}.json", canvas(api, graph_pos, info))
            for job in queued[:args.limit]:
                # The Windows virtual-environment redirector launches the real Python process.
                worker = local_processes(process.pid)[-1]
                row = run_one(base, job, model, out, handle, worker, log)
                row.update(state="cold" if cold else "warm", comfy_boot_seconds=boot_seconds,
                           logs=log.relative_to(ROOT).as_posix(), runtime=runtime)
                if row["status"] == "ok":
                    metric = "cold_generation_seconds" if cold else "warm_generation_seconds"
                    row[metric] = row["generation_seconds"]
                    cold = False
                rows = [old for old in rows if old["id"] != row["id"]] + [row]
                save(rows)
                print(row["id"], row["status"], f"{row['generation_seconds']:.1f}s",
                      f"{row['peak_total_gpu_mib']:.0f} MiB GPU peak", row["error"], flush=True)
        finally:
            children = local_processes(process.pid)
            for child in reversed(children):
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
            process.wait(timeout=20)
            psutil.wait_procs(children, timeout=10)
    pynvml.nvmlShutdown()


if __name__ == "__main__":
    main()
