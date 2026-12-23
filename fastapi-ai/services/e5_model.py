from functools import lru_cache

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

REPOSITORY = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
MODEL_FILE = "onnx/model_quantized.onnx"
MODEL_ID = f"{REPOSITORY}@{REVISION}/{MODEL_FILE}"


def download_model() -> tuple[str, str]:
    """Reuse the local Hugging Face cache when the files are already present."""
    tokenizer_path = hf_hub_download(REPOSITORY, "tokenizer.json", revision=REVISION)
    model_path = hf_hub_download(REPOSITORY, MODEL_FILE, revision=REVISION)
    return tokenizer_path, model_path


@lru_cache(maxsize=1)
def load_model() -> tuple[Tokenizer, ort.InferenceSession]:
    tokenizer_path, model_path = download_model()
    tokenizer = Tokenizer.from_file(tokenizer_path)
    tokenizer.enable_truncation(max_length=512)
    tokenizer.no_padding()

    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(model_path, options, providers=["CPUExecutionProvider"])
    return tokenizer, session


def encode(text: str) -> list[float]:
    tokenizer, session = load_model()
    tokens = tokenizer.encode(text)
    inputs = {
        "input_ids": np.array([tokens.ids], dtype=np.int64),
        "attention_mask": np.array([tokens.attention_mask], dtype=np.int64),
        "token_type_ids": np.array([tokens.type_ids], dtype=np.int64),
    }

    token_vectors = session.run(None, inputs)[0][0]
    vector = token_vectors.mean(axis=0)
    return (vector / np.linalg.norm(vector)).tolist()


if __name__ == "__main__":
    download_model()
