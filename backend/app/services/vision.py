from typing import List, Tuple

try:
    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor
except ImportError:  # pragma: no cover
    torch = None
    Image = None
    CLIPModel = None
    CLIPProcessor = None

_model = None
_processor = None


def _get_clip():
    global _model, _processor
    if _model is None or _processor is None:
        if CLIPModel is None or CLIPProcessor is None or torch is None:
            raise RuntimeError("CLIP dependencies are not available")
        _processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        # use_safetensors avoids the torch.load CVE gate (CVE-2025-32434) that
        # blocks loading .bin checkpoints on torch < 2.6.
        _model = CLIPModel.from_pretrained(
            "openai/clip-vit-base-patch32", use_safetensors=True
        )
        _model.eval()
    return _model, _processor


def classify_image(image_path: str, labels: List[str]) -> Tuple[str, float]:
    model, processor = _get_clip()
    if Image is None:
        raise RuntimeError("Pillow is not available")

    image = Image.open(image_path).convert("RGB")
    inputs = processor(text=labels, images=image, return_tensors="pt", padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
    logits = outputs.logits_per_image[0]
    probs = logits.softmax(dim=0)
    best_idx = int(probs.argmax().item())
    return labels[best_idx], float(probs[best_idx].item())
