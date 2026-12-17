import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from disease_info import disease_from_class


IMAGE_SIZE = (224, 224)
MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_PATH = MODEL_DIR / "plant_disease_model.keras"
CLASS_NAMES_PATH = MODEL_DIR / "class_names.json"
PROTOTYPES_PATH = MODEL_DIR / "plant_class_prototypes.npz"

MIN_CLASS_CONFIDENCE = 0.50
MIN_SUPPORTED_FEATURE_SIMILARITY = 0.60
HIGH_CONFIDENCE_FOR_OOD_CHECK = 0.65


class PredictionError(RuntimeError):
    """A user-displayable model or image processing error."""


def prepare_image(source):
    try:
        with Image.open(source) as image:
            image = image.convert("RGB")
            image = image.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
            pixels = np.asarray(image, dtype=np.float32)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise PredictionError("The uploaded file is not a readable image.") from exc
    if pixels.shape != (224, 224, 3):
        raise PredictionError("The image could not be converted to the expected RGB format.")
    return np.expand_dims(pixels, axis=0)


@lru_cache(maxsize=1)
def _load_model_and_classes():
    if not MODEL_PATH.is_file() or not CLASS_NAMES_PATH.is_file():
        raise PredictionError(
            "A trained model package is incomplete. Train it with `python train.py` before making predictions."
        )
    try:
        import tensorflow as tf
    except (ImportError, OSError) as exc:
        raise PredictionError("TensorFlow is unavailable. Install the project requirements and restart.") from exc
    try:
        model = tf.keras.models.load_model(MODEL_PATH)
        with CLASS_NAMES_PATH.open("r", encoding="utf-8") as file:
            class_names = json.load(file)
    except (OSError, ValueError, TypeError, KeyError, EOFError, tf.errors.OpError) as exc:
        raise PredictionError(
            "The trained model could not be loaded. Check TensorFlow installation and model files."
        ) from exc
    if (
        not isinstance(class_names, list)
        or len(class_names) < 2
        or any(not isinstance(name, str) for name in class_names)
    ):
        raise PredictionError("Model class labels are missing, unsupported, or invalid. Train the model again.")
    if model.output_shape[-1] != len(class_names):
        raise PredictionError("Model and class-label files do not match. Train the model again.")

    feature_model = None
    prototypes = None
    if PROTOTYPES_PATH.is_file():
        try:
            with np.load(PROTOTYPES_PATH, allow_pickle=False) as archive:
                prototypes = np.asarray(archive["prototypes"], dtype=np.float32)
            feature_model = tf.keras.Model(
                model.input,
                model.get_layer("global_average_pooling2d").output,
            )
        except Exception:
            feature_model = None
            prototypes = None

    return model, class_names, feature_model, prototypes


def predict_image(image_array):
    model, class_names, feature_model, prototypes = _load_model_and_classes()
    try:
        import tensorflow as tf
    except (ImportError, OSError) as exc:
        raise PredictionError("TensorFlow is unavailable. Install the project requirements and restart.") from exc
    try:
        prepared = tf.keras.applications.mobilenet_v2.preprocess_input(
            np.asarray(image_array, dtype=np.float32).copy()
        )
        probabilities = np.asarray(model(prepared, training=False))[0]
        features = np.asarray(feature_model(prepared, training=False))[0] if feature_model is not None else None
    except (ValueError, OSError, RuntimeError, tf.errors.OpError) as exc:
        raise PredictionError("Prediction failed while evaluating the image. Please try again.") from exc
    if probabilities.ndim != 1 or len(probabilities) != len(class_names):
        raise PredictionError("The model returned an invalid prediction. Check its saved labels.")
    if not np.all(np.isfinite(probabilities)) or np.any(probabilities < 0) or np.any(probabilities > 1):
        raise PredictionError("The model returned an invalid score. Please retrain the model.")

    index = int(np.argmax(probabilities))
    confidence = float(np.clip(probabilities[index], 0.0, 1.0))

    predicted_label = class_names[index]
    if predicted_label in ("Unsupported_Plant", "Other_Plant"):
        return "Unsupported_Plant", 0.0
    if confidence < MIN_CLASS_CONFIDENCE:
        return "Uncertain_Result", 0.0

    if features is not None and prototypes is not None:
        try:
            feature_norm = float(np.linalg.norm(features))
            prototype_norms = np.linalg.norm(prototypes, axis=1)
            if feature_norm > 0 and not np.any(prototype_norms == 0):
                similarity = (prototypes @ features) / (prototype_norms * feature_norm)
                if (
                    confidence >= HIGH_CONFIDENCE_FOR_OOD_CHECK
                    and float(np.max(similarity)) < MIN_SUPPORTED_FEATURE_SIMILARITY
                ):
                    return "Unsupported_Plant", 0.0
        except Exception:
            pass

    return predicted_label, confidence
