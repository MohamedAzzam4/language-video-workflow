# Image relevance and style evaluation

Compared 18 planned scenes using local candidate pools. The nature and overthinking tests each use the same six images for both algorithms, with independent captions for metadata scoring. The smallest MobileCLIP2 model was tested as hybrid ONNX on CPU using Apple's S0 normalization. The three model assets total about 112 MB. The complete run took about one second to load the model and about one second to score the 12 illustration descriptions. These small, curated candidate sets favor this model and do not establish accuracy on new topics.

| Pool | Metadata top 1 | Metadata with only three tail words | MobileCLIP2 top 1 |
|---|---:|---:|---:|
| Nature | 4/6 | 3/6 | 6/6 |
| Overthinking, emotions and daily activity | 3/6 | 1/6 | 6/6 |
| Shopping before review | 5/6 | 3/6 | Not run on stock assets |
| Shopping after review | 6/6 | See the attached scoring data | Not run on stock assets |

The first shopping run ranked a payment image over the checkout action. That selection failed visual review. The pilot was revised to use a distinct cashier scene, an empty row of carts, a directly visible payment card and spoken lines the available photographs support. Near matches remain a risk on new scenes. Studio review remains practical for approving new results.

The original generation prompts requested a six-cell gouache nature storyboard, a six-cell warm editorial overthinking storyboard and one separate watercolor garden scene. Both storyboards gave consistent subjects and palettes. Square 512 px crops needed a wide matte with blurred fill. The watercolor image was generated wide and used the full frame. Stock photography and all three illustration styles were visually inspected in the rendered outputs. Images that contain product packaging and shelf price tags show ordinary context. A single frame shares context across several sentences, so details like the exact motion can remain implicit.

Local synthesis, individual stock downloads and the legacy renderer did not draw on paid API credits. The built-in ImageGen tool was used three times for artwork. Host-platform cost was unavailable. The consistent artwork helped most on continuity and abstract emotion. This run does not establish a price or turnaround advantage over a commissioned or local-generation workflow.

Model documentation: [Apple MobileCLIP](https://github.com/apple-aiml-research/ml-mobileclip), [ONNX conversion](https://huggingface.co/felixhrdyn/mobileclip2-s0-onnx).
