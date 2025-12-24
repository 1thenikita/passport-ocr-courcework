"""
Генератор синтетических изображений российских паспортов.

Важно: этот модуль предназначен для воспроизводимого синтеза датасета
непосредственно перед обучением модели. Хранить в Git 5000+ изображений
нецелесообразно, поэтому в курсовой работе используется генератор,
который при запуске создаёт датасет в папке `synthetic-dataset/`.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Tuple

from PIL import Image, ImageDraw, ImageFont


ROOT_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT_DIR / "synthetic-dataset"


@dataclass
class PassportSample:
    full_name: str
    birth_date: str
    passport_series: str
    passport_number: str
    division_code: str
    issue_date: str
    issued_by: str
    registration_address: str


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    """
    Try to load a common system font that supports Cyrillic.
    """
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for path in font_candidates:
        p = Path(path)
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def generate_random_sample() -> PassportSample:
    surnames = ["Иванов", "Петров", "Сидоров", "Кузнецов", "Смирнов"]
    names = ["Иван", "Пётр", "Алексей", "Сергей", "Дмитрий"]
    patronymics = ["Иванович", "Петрович", "Алексеевич", "Сергеевич", "Дмитриевич"]

    cities = ["г. Москва", "г. Брянск", "г. Санкт-Петербург"]
    streets = ["ул. Ленина", "ул. Советская", "пр-т Мира"]

    surname = random.choice(surnames)
    name = random.choice(names)
    patronymic = random.choice(patronymics)
    full_name = f"{surname} {name} {patronymic}"

    birth_date = f"{random.randint(1,28):02d}.{random.randint(1,12):02d}.{random.randint(1965,2005)}"
    series = f"{random.randint(10,99):02d}{random.randint(10,99):02d}"
    number = f"{random.randint(100000,999999)}"
    division_code = f"{random.randint(100,899)}-{random.randint(100,899)}"
    issue_date = f"{random.randint(1,28):02d}.{random.randint(1,12):02d}.{random.randint(2000,2024)}"

    issued_by = random.choice(
        [
            "ОВД района Центральный г. Москвы",
            "УФМС России по Брянской области",
            "ГУВД по г. Санкт-Петербургу",
        ]
    )

    city = random.choice(cities)
    street = random.choice(streets)
    house = random.randint(1, 200)
    flat = random.randint(1, 300)
    registration_address = f"{city}, {street}, д. {house}, кв. {flat}"

    return PassportSample(
        full_name=full_name,
        birth_date=birth_date,
        passport_series=series,
        passport_number=number,
        division_code=division_code,
        issue_date=issue_date,
        issued_by=issued_by,
        registration_address=registration_address,
    )


def render_passport_image(sample: PassportSample, size: Tuple[int, int] = (1200, 800)) -> Image.Image:
    """
    Рендеринг сильно упрощённого разворота паспорта РФ.
    """
    img = Image.new("RGB", size, color=(240, 230, 210))
    draw = ImageDraw.Draw(img)

    font_title = _load_font(36)
    font_text = _load_font(28)

    margin_x = 80
    margin_y = 80
    line_h = 40

    draw.text(
        (size[0] / 2 - 180, margin_y),
        "РОССИЙСКАЯ ФЕДЕРАЦИЯ",
        font=font_title,
        fill=(120, 0, 0),
    )

    y = margin_y + 2 * line_h
    draw.text((margin_x, y), f"Фамилия Имя Отчество: {sample.full_name}", font=font_text, fill=(0, 0, 0))
    y += line_h
    draw.text((margin_x, y), f"Дата рождения: {sample.birth_date}", font=font_text, fill=(0, 0, 0))
    y += line_h
    draw.text(
        (margin_x, y),
        f"Серия {sample.passport_series} Номер {sample.passport_number}",
        font=font_text,
        fill=(0, 0, 0),
    )
    y += line_h
    draw.text((margin_x, y), f"Код подразделения: {sample.division_code}", font=font_text, fill=(0, 0, 0))
    y += line_h
    draw.text((margin_x, y), f"Дата выдачи: {sample.issue_date}", font=font_text, fill=(0, 0, 0))
    y += line_h
    draw.text((margin_x, y), f"Кем выдан: {sample.issued_by}", font=font_text, fill=(0, 0, 0))
    y += 2 * line_h
    draw.text((margin_x, y), f"Адрес регистрации: {sample.registration_address}", font=font_text, fill=(0, 0, 0))

    return img


def generate_dataset(num_samples: int = 5000) -> None:
    """
    Generate synthetic dataset of passport images with corresponding labels.
    """
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    images_dir = DATASET_DIR / "images"
    labels_dir = DATASET_DIR / "labels"
    images_dir.mkdir(exist_ok=True)
    labels_dir.mkdir(exist_ok=True)

    for i in range(num_samples):
        sample = generate_random_sample()
        img = render_passport_image(sample)

        img_path = images_dir / f"passport_{i:05d}.png"
        label_path = labels_dir / f"passport_{i:05d}.txt"

        img.save(img_path)
        with label_path.open("w", encoding="utf-8") as f:
            f.write(f"full_name={sample.full_name}\n")
            f.write(f"birth_date={sample.birth_date}\n")
            f.write(f"passport_series={sample.passport_series}\n")
            f.write(f"passport_number={sample.passport_number}\n")
            f.write(f"division_code={sample.division_code}\n")
            f.write(f"issue_date={sample.issue_date}\n")
            f.write(f"issued_by={sample.issued_by}\n")
            f.write(f"registration_address={sample.registration_address}\n")


if __name__ == "__main__":
    # Пример запуска: python synthetic_dataset_generator.py
    print("Генерация синтетического датасета паспортов РФ...")
    generate_dataset(5000)
    print(f"Сгенерированный датасет сохранён в {DATASET_DIR}")

"""
Генератор синтетических паспортов РФ.
"""

import random
from pathlib import Path
from typing import Dict, List

import cv2  # type: ignore
import numpy as np
from faker import Faker

faker = Faker("ru_RU")


def draw_text(image: np.ndarray, text: str, position: tuple[int, int], scale: float = 0.8) -> None:
    cv2.putText(
        image,
        text,
        position,
        fontFace=cv2.FONT_HERSHEY_SIMPLEX,
        fontScale=scale,
        color=(20, 20, 20),
        thickness=2,
        lineType=cv2.LINE_AA,
    )


def generate_passport_record() -> Dict[str, str]:
    birth_date = faker.date_of_birth(minimum_age=18, maximum_age=70)
    issue_date = faker.date_between(start_date="-15y", end_date="today")
    return {
        "full_name": faker.name(),
        "birth_date": birth_date.strftime("%d.%m.%Y"),
        "passport_series": f"{random.randint(1000, 9999)}",
        "passport_number": f"{random.randint(100000, 999999)}",
        "issue_date": issue_date.strftime("%d.%m.%Y"),
        "issued_by": "УФМС России",
        "department_code": f"{random.randint(100, 999)}-{random.randint(100, 999)}",
        "registration_address": faker.address().replace("\n", ", "),
    }


def build_passport_image(record: Dict[str, str], width: int = 1200, height: int = 900) -> np.ndarray:
    canvas = np.full((height, width, 3), 240, dtype=np.uint8)
    offsets = [
        (100, 150),
        (100, 220),
        (100, 290),
        (100, 360),
        (100, 430),
        (100, 500),
        (100, 570),
    ]
    labels = [
        f"ФИО: {record['full_name']}",
        f"Дата рождения: {record['birth_date']}",
        f"Серия: {record['passport_series']}",
        f"Номер: {record['passport_number']}",
        f"Код подразделения: {record['department_code']}",
        f"Дата выдачи: {record['issue_date']}",
        f"Адрес: {record['registration_address']}",
    ]
    for (x, y), text in zip(offsets, labels):
        draw_text(canvas, text, (x, y))
    return canvas


def generate_dataset(count: int, output_dir: Path) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    annotations = []
    for idx in range(count):
        record = generate_passport_record()
        image = build_passport_image(record)
        file_path = output_dir / f"passport_{idx:05d}.png"
        cv2.imwrite(str(file_path), image)
        annotations.append(file_path)
    return annotations


if __name__ == "__main__":
    target_dir = Path(__file__).resolve().parents[2] / "synthetic-dataset"
    generate_dataset(5000, target_dir)
    print(f"Generated 5000 synthetic passports at {target_dir}")

