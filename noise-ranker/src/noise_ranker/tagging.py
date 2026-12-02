"""Label sounds with an AudioSet classifier, to tell the neighbors' noise apart
from your own voice or the phone being handled.

Needs the optional `tagging` dependencies (transformers and torch). The model,
a few hundred MB, downloads from Hugging Face on first use and is cached after.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

# Audio Spectrogram Transformer fine-tuned on AudioSet: 527 everyday sound
# classes, including speech, shouting, music, footsteps, knocks, bangs and dogs.
MODEL = "MIT/ast-finetuned-audioset-10-10-0.4593"
LABEL_COUNT = 3


@dataclass(frozen=True)
class Classifier:
    sample_rate: int
    # mono float32 audio at `sample_rate` -> most likely labels, best first
    label: Callable[[np.ndarray], tuple[str, ...]]


def load_classifier() -> Classifier:
    """Load the AudioSet model. Raises ImportError when the tagging extra is missing."""
    # Imported here so the rest of the tool runs without the extra installed.
    from transformers import pipeline

    classify = pipeline("audio-classification", model=MODEL)

    def label(audio: np.ndarray) -> tuple[str, ...]:
        return tuple(result["label"] for result in classify(audio, top_k=LABEL_COUNT))

    return Classifier(sample_rate=classify.feature_extractor.sampling_rate, label=label)
