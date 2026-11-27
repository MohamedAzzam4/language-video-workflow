"""Optional MobileCLIP2-S0 image scoring for locally owned illustration candidates."""

from PIL import Image, ImageOps


def load_scorer(folder):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    vision = ort.InferenceSession(str(folder / "vision_model.onnx"), options, providers=["CPUExecutionProvider"])
    text = ort.InferenceSession(str(folder / "text_model_quantized.onnx"), options, providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    embeddings = {}

    def vector(session, values):
        result = session.run(None, {session.get_inputs()[0].name: values})[0].reshape(-1)
        return result / np.linalg.norm(result)

    def score(description, pool):
        ids = tokenizer.encode(description).ids[:77]
        query = vector(text, np.asarray([ids + [0] * (77 - len(ids))], dtype=np.int64))
        similarities = {}
        for item in pool:
            path = item["path"]
            if path not in embeddings:
                with Image.open(path) as image:
                    square = ImageOps.fit(image.convert("RGB"), (256, 256), Image.Resampling.BILINEAR)
                pixels = np.asarray(square, dtype=np.float32) / 255
                embeddings[path] = vector(vision, pixels.transpose(2, 0, 1)[None].astype(np.float32))
            similarities[item["asset_id"]] = round(float(query @ embeddings[path]), 5)
        return similarities

    return score
