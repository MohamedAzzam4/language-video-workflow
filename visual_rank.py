"""Rank scene candidates and freeze locally validated assets before rendering."""

import re
import time

from PIL import Image

import visual_assets as assets

WORDS = re.compile(r"[^\W\d_]+")
STOP = set("a an the to at by is are from of for in on with and over under through its their person woman man adult shopper".split())
# shortcut: metadata flags only, add a reviewed OCR gate if stock results frequently contain text.
BAD_TAGS = {"watermark", "text heavy", "logo overlay"}


def terms(text):
    return [word.removesuffix("s") if len(word) > 4 else word for word in WORDS.findall(text.casefold())
            if word not in STOP]


def rank(visual, candidates, used, seed):
    description = terms(visual["description"])
    query = set(terms(" ".join(visual.get("search_queries", []))))
    requested = set(description)
    pairs = set(zip(description, description[1:]))
    scored = []
    for candidate in candidates:
        tags = candidate.get("tags", [])
        if BAD_TAGS.intersection(tag.casefold().strip() for tag in tags):
            continue
        words = terms(candidate.get("description", ""))
        tags_set = set(terms(" ".join(tags)))
        available = set(words) | tags_set
        matched = requested & available
        if not matched:
            continue
        coverage = len(matched) / max(1, len(requested))
        query_coverage = len(query & available) / max(1, len(query))
        sequence = len(pairs & set(zip(words, words[1:]))) / max(1, len(pairs))
        landscape = candidate.get("width", 0) >= candidate.get("height", 0)
        score = 0.68 * coverage + 0.15 * query_coverage + 0.12 * sequence + 0.05 * landscape
        if candidate["asset_id"] in used:
            score -= 0.25
        if coverage < 0.2:
            continue
        scored.append({**candidate, "score": round(score, 6), "description_coverage": round(coverage, 6),
                       "reason": "Matched " + ", ".join(sorted(matched)) + ("; landscape" if landscape else "")})
    return sorted(scored, key=lambda item: (-item["score"], assets.digest(f"{seed}:{item['asset_id']}".encode())))


def rerank(visual, pool, baseline, scorer, count):
    candidates = [candidate for candidate in pool if candidate["source"] == "generated"
                  or candidate["source"] == "local" and candidate.get("semantic_allowed") is True]
    if len(candidates) < 2 or len(candidates) != len(pool):
        return baseline
    scores_by_id = {candidate["asset_id"]: candidate["score"] for candidate in baseline}
    candidates.sort(key=lambda item: (-scores_by_id.get(item["asset_id"], 0), item["asset_id"]))
    candidates = candidates[:count]
    similarities = scorer(visual["description"], candidates)
    reliable = [{**item, "score": similarities[item["asset_id"]],
                 "reason": f"MobileCLIP cosine {similarities[item['asset_id']]:.3f}"}
                for item in candidates if similarities[item["asset_id"]] >= 0.21]
    return sorted(reliable, key=lambda item: (-item["score"], item["asset_id"])) or baseline


def materialize(candidate, folder, statistics, cache):
    if "path" in candidate:
        data = candidate["path"].read_bytes()
    else:
        downloaded = False
        index = cache / "stock" / f"{assets.digest(candidate['asset_id'].encode())}.json"
        previous = assets.load(index) if index.is_file() else None
        cached = cache / "images" / previous["sha256"] if previous else None
        if (cached and cached.is_file() and time.time() - index.stat().st_mtime < 86400
                and assets.digest(cached.read_bytes()) == previous["sha256"]):
            statistics["asset_cache_hits"] += 1
            data = cached.read_bytes()
        else:
            statistics["image_downloads"] += 1
            data = assets.fetch(candidate["url"], candidate["source"])
            downloaded = True
    info = assets.inspect_image(data)
    if candidate.get("sha256", info["sha256"]) != info["sha256"]:
        raise ValueError(f"Library checksum mismatch for {candidate['asset_id']}.")
    path = folder / "images" / info["sha256"]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file() or assets.digest(path.read_bytes()) != info["sha256"]:
        temporary = path.with_suffix(".partial")
        temporary.write_bytes(data)
        temporary.replace(path)
    if "path" not in candidate and downloaded:
        stock_image = cache / "images" / info["sha256"]
        stock_image.parent.mkdir(parents=True, exist_ok=True)
        if not stock_image.is_file() or assets.digest(stock_image.read_bytes()) != info["sha256"]:
            stock_image.write_bytes(data)
        assets.dump(index, info)
    return {**{k: v for k, v in candidate.items() if k not in ("path", "url")}, **info,
            "file": f"images/{path.name}"}


def prepare(ticket, folder, library, providers, cache, *, count=10, review=False, progress=print, scorer=None):
    if not 1 <= count <= 30 or set(providers) - assets.PROVIDERS.keys():
        raise ValueError("Use 1–30 candidates and supported stock providers.")
    style = ticket["visual_style"]
    local = [a for a in assets.local_assets(library) if a["style"] == style]
    statistics = dict(search_requests=0, search_cache_hits=0, image_downloads=0,
                      asset_cache_hits=0, library_selections=0)
    result, used, hashes = {}, set(), set()
    for visual in ticket["visuals"]:
        ident = visual["id"]
        if "reuse" in visual:
            result[ident] = {"reuse": visual["reuse"], "description": visual["description"]}
            continue
        notes, ranked, selected, candidates = [], [], None, []
        for provider in (None, *providers):
            if provider is None:
                pool = local
            elif style == "stock_photography":
                progress(f"Image retrieval · {ident} · {provider}")
                pool = []
                for query in visual["search_queries"]:
                    try:
                        pool = assets.search(provider, query, count, cache, statistics)
                    except (ValueError, OSError) as exc:
                        notes.append(str(exc))
                        break
                    if rank(visual, pool, used, ticket["seed"]):
                        break
            else:
                continue
            progress(f"Image ranking · {ident}")
            ranked = rank(visual, pool, used, ticket["seed"])
            if provider is None and scorer:
                ranked = rerank(visual, [item for item in pool if item["asset_id"] not in used],
                                ranked, scorer, count)
            ranked = ranked[:count]
            seen = set()
            for candidate in ranked:
                if candidate["asset_id"] in used:
                    continue
                try:
                    item = materialize(candidate, folder, statistics, cache)
                except (ValueError, OSError, Image.DecompressionBombError) as exc:
                    notes.append(f"{candidate['asset_id']}: {exc}")
                    continue
                if item["sha256"] in seen or item["sha256"] in hashes:
                    continue
                seen.add(item["sha256"])
                candidates.append(item)
                if selected is None:
                    selected = item
                    statistics["library_selections"] += int(provider is None)
                # Review is a bounded, explicit user request. Only download one stock result in auto mode.
                if not review or len(candidates) >= count:
                    break
            if selected:
                break
        if selected is None:
            detail = " ".join(notes) or f"No suitable {style} candidate. Import an image with matching metadata."
            if review:
                result[ident] = dict(description=visual["description"], selected=None, candidates=[],
                                     ranking=[], notes=[detail])
                continue
            raise ValueError(f"Visual {ident}: {detail}")
        hashes.add(selected["sha256"])
        used.add(selected["asset_id"])
        result[ident] = dict(description=visual["description"], selected=selected["asset_id"],
                             candidates=candidates, ranking=[
                                 {key: item[key] for key in ("asset_id", "source", "source_url", "score", "reason")}
                                 for item in ranked
                             ], notes=notes)
    return dict(visuals=result, statistics=statistics)


def resolve(ticket, manifest, folder, overrides=None):
    overrides = overrides or {}
    changeable = {visual["id"] for visual in ticket["visuals"] if "reuse" not in visual}
    if not isinstance(overrides, dict) or set(overrides) - changeable:
        raise ValueError("Image overrides must map non-reused visual IDs to candidate IDs.")
    selected = {}
    used = set()
    for visual in ticket["visuals"]:
        ident = visual["id"]
        scene = manifest["visuals"][ident]
        choice = overrides.get(ident, scene.get("selected"))
        if "reuse" in visual:
            selected[ident] = selected[visual["reuse"]]
            continue
        item = next((a for a in scene["candidates"] if a["asset_id"] == choice), None)
        if item is None:
            raise ValueError(f"Visual {ident}: unknown candidate {choice}.")
        path = (folder / item["file"]).resolve()
        if not path.is_relative_to((folder / "images").resolve()) or not path.is_file():
            raise ValueError(f"Visual {ident}: selected image is missing.")
        if assets.digest(path.read_bytes()) != item["sha256"]:
            raise ValueError(f"Visual {ident}: selected image checksum changed.")
        if item["sha256"] in used:
            raise ValueError(f"Visual {ident}: choose a different image or explicitly reuse an earlier visual.")
        used.add(item["sha256"])
        selected[ident] = item
    return selected
