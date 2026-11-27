"""Prepare local illustration and individually credited stock inputs for the pilots."""

import argparse
import io
from pathlib import Path
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import visual_assets as assets


PHOTOS = [
    (35556634, "row-of-empty-shopping-carts-at-retail-store", "John Robertson", "Empty shopping carts in a row outside a supermarket entrance"),
    (13737078, "a-woman-pushing-a-shopping-cart", "Vika Glitter", "A woman pushing a shopping cart inside a supermarket"),
    (4198226, "couple-buying-apples", "Jack Sparrow", "A couple choosing red apples from a grocery produce display"),
    (4173316, "crop-woman-choosing-ripe-tomatoes-in-grocery-store", "Gustavo Fring", "A shopper choosing tomatoes in the supermarket vegetable section"),
    (7451957, "shelves-with-various-milk-boxes", "Nothing Ahead", "Cartons of milk on grocery store shelves"),
    (36772947, "cashier-at-supermarket-checkout-counter", "Radik 2707", "A cashier behind a supermarket checkout counter with groceries and products"),
    (8422733, "a-woman-paying-for-her-groceries", "Kampus Production", "A shopper using a card terminal to pay for groceries at checkout"),
    (7990381, "a-woman-in-a-grocery-store", "Ivan S", "A woman selecting fresh fruits and vegetables in a grocery store"),
    (8422728, "a-shopper-paying-at-the-counter", "Kampus Production", "Customer holding a card beside a contactless payment terminal at the grocery checkout"),
    (4971966, "a-woman-pushing-a-cart-in-a-grocery-store", "Gustavo Fring", "A woman pushing a cart full of produce through a supermarket aisle"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--nature", type=Path)
    parser.add_argument("--overthinking", type=Path)
    parser.add_argument("--watercolor", type=Path)
    parser.add_argument("--stock", action="store_true")
    args = parser.parse_args()
    root = args.output
    root.mkdir(parents=True, exist_ok=True)
    index = root / "index.json"
    catalog = assets.load(index) if index.is_file() else []

    def add(ident, data, description, style, source, source_url, credit, license_url):
        previous = next((item for item in catalog if item["asset_id"] == ident), None)
        if previous:
            previous.update(description=description, attribution=credit, license=license_url)
            assets.dump(index, catalog)
            return
        meta = assets.inspect_image(data)
        path = root / "files" / f"{ident}.jpg"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        catalog.append(dict(asset_id=ident, description=description, style=style, source=source, tags=[],
                            source_url=source_url, attribution=credit, license=license_url,
                            file=path.relative_to(root).as_posix(), **meta))
        assets.dump(index, catalog)

    for name in ("nature", "overthinking"):
        sheet = getattr(args, name)
        if not sheet:
            continue
        ticket = assets.load(Path(__file__).with_name(f"{name}.json"))
        with Image.open(sheet) as artwork:
            for i, visual in enumerate(ticket["visuals"]):
                x, y = i % 3, i // 3
                frame = artwork.crop((x * artwork.width // 3 + 3, y * artwork.height // 2 + 3,
                                      (x + 1) * artwork.width // 3 - 3, (y + 1) * artwork.height // 2 - 3))
                data = io.BytesIO()
                frame.convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS).save(data, "JPEG", quality=93)
                add(f"{name}-{visual['id']}", data.getvalue(), visual["description"], ticket["visual_style"],
                    "generated", "", "OpenAI ImageGen, storyboard commissioned for this project", "Project-generated")
    if args.watercolor:
        with Image.open(args.watercolor) as image:
            data = io.BytesIO()
            image.convert("RGB").save(data, "JPEG", quality=93)
        add("watercolor-garden", data.getvalue(), "A yellow watering can and lavender pot on a garden patio",
            "watercolor", "generated", "", "OpenAI ImageGen, project style sample", "Project-generated")
    if args.stock:
        for number, slug, credit, description in PHOTOS:
            ident = f"pexels-{number}"
            if any(item["asset_id"] == ident for item in catalog):
                add(ident, b"", description, "stock_photography", "pexels",
                    f"https://www.pexels.com/photo/{slug}-{number}/", credit, assets.PROVIDERS["pexels"][2])
                continue
            url = f"https://images.pexels.com/photos/{number}/pexels-photo-{number}.jpeg?auto=compress&cs=tinysrgb&w=1920"
            print(f"Importing {ident}", flush=True)
            data = assets.fetch(url, "pexels", {"User-Agent": "Mozilla/5.0"})
            add(ident, data, description, "stock_photography", "pexels", f"https://www.pexels.com/photo/{slug}-{number}/",
                credit, assets.PROVIDERS["pexels"][2])


if __name__ == "__main__":
    main()


