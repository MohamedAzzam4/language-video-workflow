"""Join reviewed images to measured performance using the requested benchmark weights."""

import csv
from collections import defaultdict
from statistics import mean, median

from workflows import ROOT, read_json, write_json


def main():
    results = read_json(ROOT / "results.json")
    with (ROOT / "visual_review.csv").open(encoding="utf-8-sig", newline="") as src:
        reviews = {row["id"]: row for row in csv.DictReader(src)}
    groups = defaultdict(lambda: defaultdict(list))
    for result in results:
        if result["round"] in (1, 2, 3):
            base = (result["round"], result["width"], result["style"])
            groups[base][result["model"]].append(result)
    final = []
    for (phase, width, style), models in groups.items():
        summaries = []
        for model, rows in models.items():
            warm = [row["warm_generation_seconds"] for row in rows if row["warm_generation_seconds"] is not None]
            if not warm:
                continue
            judged = [reviews[row["id"]] for row in rows if row["status"] == "ok" and row["id"] in reviews]
            if len(judged) != sum(row["status"] == "ok" for row in rows):
                continue
            scores = [mean(int(review[field]) for review in judged)
                      for field in ("semantic_1_to_5", "style_1_to_5", "simplicity_1_to_5")]
            summaries.append(dict(round=phase, width=width, style=style, model=model, trials=len(rows),
                                  reviewed=len(judged), accepted=sum(row["accepted"] == "yes" for row in judged),
                                  semantic_mean=round(scores[0], 3), style_mean=round(scores[1], 3),
                                  clarity_mean=round(scores[2], 3),
                                  memory_peak_mib=max(row["peak_total_gpu_mib"] for row in rows),
                                  warm_median=median(warm), warm_max=max(warm),
                                  visual_points=round(sum(score * weight / 5 for score, weight in zip(scores, (30, 25, 20))), 2)))
        if not summaries:
            continue
        fast = min(row["warm_median"] for row in summaries)
        low = min(row["memory_peak_mib"] for row in summaries)
        for row in summaries:
            speed = round(15 * fast / row["warm_median"], 2)
            memory = round(10 * low / row["memory_peak_mib"], 2)
            row.update(speed_points=speed, memory_points=memory,
                       weighted_points=round(row["visual_points"] + speed + memory, 2))
        final.extend(sorted(summaries, key=lambda row: -row["weighted_points"]))
    write_json(ROOT / "weighted_scores.json", final)
    for row in final:
        print(row["round"], row["width"], row["style"], row["model"],
              f"{row['accepted']}/{row['trials']} accepted", row["weighted_points"])


if __name__ == "__main__":
    main()
