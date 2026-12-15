import io
import json
import threading
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

try:
  from ai_edge_litert.interpreter import Interpreter
except ImportError:
  import tensorflow as tf
  Interpreter = tf.lite.Interpreter


class RicePredictor:
  def __init__(
    self,
    model_path: Path,
    class_names_path: Path,
    img_size: tuple[int, int] = (224, 224),
  ) -> None:
    if not model_path.exists():
      raise FileNotFoundError(f"File model tidak ditemukan: {model_path}")
    if not class_names_path.exists():
      raise FileNotFoundError(f"File label tidak ditemukan: {class_names_path}")

    with open(class_names_path, "r", encoding="utf-8") as f:
      self.class_names: list[str] = json.load(f)

    self.img_size = img_size
    self.interpreter = Interpreter(model_path=str(model_path))
    self.interpreter.allocate_tensors()

    self.input_index = self.interpreter.get_input_details()[0]["index"]
    self.output_index = self.interpreter.get_output_details()[0]["index"]

    self._lock = threading.Lock()

  def _preprocess(self, image_bytes: bytes) -> np.ndarray:
    try:
      with Image.open(io.BytesIO(image_bytes)) as img:
        img = img.convert("RGB")
        img = img.resize(self.img_size, Image.Resampling.BILINEAR)
        arr = np.array(img, dtype=np.float32, copy=True)
    except (UnidentifiedImageError, OSError) as exc:
      raise ValueError("File bukan gambar yang valid atau rusak.") from exc

    return np.ascontiguousarray(np.expand_dims(arr, axis=0), dtype=np.float32)

  def predict(self, image_bytes: bytes, top_k: int = 3) -> list[dict[str, float | str]]:
    input_tensor = self._preprocess(image_bytes)

    with self._lock:
      self.interpreter.set_tensor(self.input_index, input_tensor)
      self.interpreter.invoke()
      probs = self.interpreter.get_tensor(self.output_index)[0].copy()

    k = min(max(top_k, 1), len(self.class_names))
    top_indices = np.argsort(probs)[::-1][:k]

    return [
      {
        "class_name": self.class_names[int(idx)],
        "probability": round(float(probs[int(idx)]), 6),
      }
      for idx in top_indices
    ]