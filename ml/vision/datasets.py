"""Prepare only the original color images and retain the official holdout."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import random
import re
from zipfile import ZipFile

from huggingface_hub import hf_hub_download
import imagehash
from PIL import Image
from sklearn.model_selection import StratifiedGroupKFold

DATASET = "mohanty/PlantVillage"
REVISION = "9e97599868962bd0079b8db4b7f1efa9185fa1e7"
SOURCES = {
    "data.zip": "data.zip",
    "color_train.txt": "splits/color_train.txt",
    "color_test.txt": "splits/color_test.txt",
    "leaf-map.json": "leaf_grouping/leaf-map.json",
}

CROPS = {
    "Apple": ("apple", "Malus domestica"),
    "Blueberry": ("blueberry", "Vaccinium spp."),
    "Cherry_(including_sour)": ("cherry", "Prunus spp."),
    "Corn_(maize)": ("maize", "Zea mays"),
    "Grape": ("grape", "Vitis spp."),
    "Orange": ("orange", "Citrus sinensis"),
    "Peach": ("peach", "Prunus persica"),
    "Pepper,_bell": ("bell pepper", "Capsicum annuum"),
    "Potato": ("potato", "Solanum tuberosum"),
    "Raspberry": ("raspberry", "Rubus spp."),
    "Soybean": ("soybean", "Glycine max"),
    "Squash": ("squash", "Cucurbita spp."),
    "Strawberry": ("strawberry", "Fragaria × ananassa"),
    "Tomato": ("tomato", "Solanum lycopersicum"),
}


@dataclass(frozen=True)
class Example:
    name: str
    taxon: str
    group: str

    def label(self, task):
        host, condition = self.taxon.split("___", 1)
        crop, scientific_name = CROPS[host]
        label = {"crop": crop, "scientific_name": scientific_name}
        if task == "disease":
            label["condition"] = condition.replace("_", " ").lower()
        return label


def dataset_files(root):
    return {
        key: root / key if (root / key).is_file() else Path(hf_hub_download(DATASET, remote, revision=REVISION, repo_type="dataset"))
        for key, remote in SOURCES.items()
    }


def prepare(root, crops, limit, seed):
    files = dataset_files(root)
    groups = json.loads(files["leaf-map.json"].read_text())
    rng = random.Random(seed)
    exact, perceptual, holdout_groups = set(), set(), set()
    by_split = {}
    skipped = Counter()
    with ZipFile(files["data.zip"]) as archive:
        for split in ("test", "train"):
            grouped_rows = defaultdict(list)
            for name in files[f"color_{split}.txt"].read_text().splitlines():
                path = Path(name)
                host, separator, condition = path.parent.name.partition("___")
                if path.parts[:2] != ("raw", "color") or not separator or not condition or host not in CROPS:
                    raise ValueError(f"Unrecognized PlantVillage row: {name}")
                if not crops or CROPS[host][0] in crops:
                    grouped_rows[path.parent.name].append(name)
            selected = []
            for taxon, names in sorted(grouped_rows.items()):
                rng.shuffle(names)
                accepted = 0
                quota = max(8, limit // 3) if split == "test" and limit else limit
                for name in names:
                    if quota and accepted >= quota:
                        break
                    specimen = re.sub(r"\s+", " ", Path(name).stem.split("___", 1)[-1]).strip().lower()
                    if specimen.endswith(" copy"):
                        specimen = specimen[:-5]
                    memberships = groups.get(specimen, [])
                    group = "|".join(sorted(memberships)) or f"{taxon}::{specimen}"
                    data = archive.read(name)
                    digest = sha256(data).digest()
                    with Image.open(BytesIO(data)) as image:
                        folded = str(imagehash.phash(image))
                    if digest in exact or folded in perceptual or (split == "train" and group in holdout_groups):
                        skipped[split] += 1
                        continue
                    exact.add(digest)
                    perceptual.add(folded)
                    if split == "test":
                        holdout_groups.add(group)
                    selected.append(Example(name, taxon, group))
                    accepted += 1
            by_split[split] = selected

    train_pool = by_split["train"]
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    train_indices, validation_indices = next(splitter.split(
        train_pool, [row.taxon for row in train_pool], [row.group for row in train_pool],
    ))
    splits = {
        "train": [train_pool[i] for i in train_indices],
        "validation": [train_pool[i] for i in validation_indices],
        "test": by_split["test"],
    }
    for name, rows in splits.items():
        if {row.taxon for row in rows} != {row.taxon for row in train_pool}:
            raise ValueError(f"Missing class in {name}. Use more examples or fewer classes.")
    return files["data.zip"], splits, dict(skipped)
