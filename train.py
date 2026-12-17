import argparse
import json
import random
from pathlib import Path

import numpy as np
import tensorflow as tf

from predict import IMAGE_SIZE, prepare_image


ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "dataset"
MODEL_DIR = ROOT / "model"
SEED = 42


def discover_dataset_classes():
    """Dynamically discovers all plant and disease classes in dataset/ directory.

    Supports nested plant folders (e.g. dataset/Tomato/Tomato_Early_Blight,
    dataset/Corn/Corn_Common_Rust) and direct class folders (dataset/Apple_Scab).
    """
    if not DATASET_DIR.is_dir():
        raise SystemExit(f"Dataset directory not found at: {DATASET_DIR}")

    image_extensions = {".jpg", ".jpeg", ".png"}
    class_dirs = {}

    for path in DATASET_DIR.rglob("*"):
        if path.is_dir():
            # Check if this directory directly contains leaf images
            images = [
                f for f in path.iterdir()
                if f.is_file() and f.suffix.lower() in image_extensions
            ]
            if len(images) >= 2:
                # Determine normalized class name
                if path.name.lower() in ("other_plant", "unsupported_plant") or path.parent.name.lower() == "other":
                    class_name = "Unsupported_Plant"
                else:
                    class_name = path.name
                class_dirs[class_name] = path

    if len(class_dirs) < 2:
        raise SystemExit(
            "Dataset must contain at least 2 class folders with at least 2 images each.\n"
            "Organize your dataset under dataset/<Plant_Name>/<Class_Name>/ or dataset/<Class_Name>/\n"
            "Examples: dataset/Tomato/Tomato_Early_Blight/, dataset/Corn/Corn_Common_Rust/, etc."
        )

    # Sort classes, placing Unsupported_Plant at the end if present
    classes = sorted(c for c in class_dirs.keys() if c != "Unsupported_Plant")
    if "Unsupported_Plant" in class_dirs:
        classes.append("Unsupported_Plant")

    counts = {c: len([f for f in class_dirs[c].iterdir() if f.is_file() and f.suffix.lower() in image_extensions]) for c in classes}
    return class_dirs, classes, counts


def create_datasets(class_dirs, class_names, batch_size):
    train_paths, train_labels, validation_paths, validation_labels = [], [], [], []
    image_extensions = {".jpg", ".jpeg", ".png"}

    for label, class_name in enumerate(class_names):
        folder = class_dirs[class_name]
        paths = sorted(
            str(path.resolve())
            for path in folder.iterdir()
            if path.is_file() and path.suffix.lower() in image_extensions
        )
        random.Random(SEED + label).shuffle(paths)
        validation_count = max(1, int(round(len(paths) * 0.2)))
        validation_count = min(validation_count, len(paths) - 1)
        validation_class_paths = paths[:validation_count]
        train_class_paths = paths[validation_count:]

        train_paths.extend(train_class_paths)
        train_labels.extend([label] * len(train_class_paths))
        validation_paths.extend(validation_class_paths)
        validation_labels.extend([label] * len(validation_class_paths))

    def load_pil_image(path, label):
        image_path = path.decode("utf-8")
        image = prepare_image(image_path)[0]
        return image.astype(np.float32), label

    def load_and_preprocess(path, label):
        image, label = tf.numpy_function(
            load_pil_image, [path, label], [tf.float32, tf.int32]
        )
        image.set_shape((*IMAGE_SIZE, 3))
        label.set_shape(())
        image = tf.keras.applications.mobilenet_v2.preprocess_input(image)
        return image, label

    train_ds = tf.data.Dataset.from_tensor_slices((train_paths, train_labels))
    train_ds = train_ds.shuffle(len(train_paths), seed=SEED).map(
        load_and_preprocess, num_parallel_calls=tf.data.AUTOTUNE
    ).batch(batch_size).prefetch(tf.data.AUTOTUNE)

    validation_ds = tf.data.Dataset.from_tensor_slices((validation_paths, validation_labels))
    validation_ds = validation_ds.map(
        load_and_preprocess, num_parallel_calls=tf.data.AUTOTUNE
    ).batch(batch_size).prefetch(tf.data.AUTOTUNE)

    return train_ds, validation_ds, train_labels


def build_model(number_of_classes):
    base = tf.keras.applications.MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False
    inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3))
    x = tf.keras.layers.RandomFlip("horizontal")(inputs)
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.25)(x)
    outputs = tf.keras.layers.Dense(number_of_classes, activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def save_feature_prototypes(model, validation_ds, class_names):
    extractor = tf.keras.Model(
        model.input,
        model.get_layer("global_average_pooling2d").output,
    )
    if "Unsupported_Plant" in class_names:
        supported_count = class_names.index("Unsupported_Plant")
    else:
        supported_count = len(class_names)

    feature_sums = None
    feature_counts = np.zeros(supported_count, dtype=np.int64)

    for images, labels in validation_ds:
        features = extractor(images, training=False).numpy()
        label_values = labels.numpy()
        if feature_sums is None:
            feature_sums = np.zeros(
                (supported_count, features.shape[-1]),
                dtype=np.float64,
            )
        for feature, label in zip(features, label_values):
            if label < supported_count:
                feature_sums[label] += feature
                feature_counts[label] += 1

    if feature_sums is not None and not np.any(feature_counts == 0):
        prototypes = (feature_sums / feature_counts[:, None]).astype(np.float32)
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            MODEL_DIR / "plant_class_prototypes.npz",
            class_names=np.asarray(class_names[:supported_count]),
            prototypes=prototypes,
        )


def main():
    parser = argparse.ArgumentParser(description="Train MobileNetV2 Plant Disease Classifier on ANY crop dataset.")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    class_dirs, class_names, counts = discover_dataset_classes()
    print("Discovered Dataset Classes & Image Counts:")
    print(json.dumps(counts, indent=2))
    print(f"\nTotal classes: {len(class_names)}")

    train_ds, validation_ds, train_labels = create_datasets(class_dirs, class_names, args.batch_size)
    model = build_model(len(class_names))
    model.summary()

    class_counts = np.bincount(train_labels, minlength=len(class_names))
    class_weight = {
        index: len(train_labels) / (len(class_names) * int(count))
        for index, count in enumerate(class_counts)
        if count
    }
    print("Training class weights:", json.dumps(class_weight, sort_keys=True))

    model.fit(
        train_ds,
        validation_data=validation_ds,
        epochs=args.epochs,
        class_weight=class_weight,
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    save_feature_prototypes(model, validation_ds, class_names)
    model.save(MODEL_DIR / "plant_disease_model.keras")

    with (MODEL_DIR / "class_names.json").open("w", encoding="utf-8") as file:
        json.dump(class_names, file, indent=2)

    print(f"\nSuccessfully saved trained model and class labels in {MODEL_DIR}")


if __name__ == "__main__":
    main()
