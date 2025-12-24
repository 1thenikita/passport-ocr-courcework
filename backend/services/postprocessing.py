import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Dict, Iterable, Optional, Tuple


RUS_MONTHS = {
    "ЯНВАРЯ": "01",
    "ФЕВРАЛЯ": "02",
    "МАРТА": "03",
    "АПРЕЛЯ": "04",
    "МАЯ": "05",
    "ИЮНЯ": "06",
    "ИЮЛЯ": "07",
    "АВГУСТА": "08",
    "СЕНТЯБРЯ": "09",
    "ОКТЯБРЯ": "10",
    "НОЯБРЯ": "11",
    "ДЕКАБРЯ": "12",
}


@dataclass
class DictionaryResources:
    """
    Container for domain dictionaries (FIO, addresses, etc.).
    In реальном проекте эти словари можно подгружать из БД или CSV.
    """

    surnames: Iterable[str]
    names: Iterable[str]
    patronymics: Iterable[str]
    streets: Iterable[str]
    cities: Iterable[str]


def normalize_text(text: str) -> str:
    """
    Basic text normalization: remove duplicate spaces, unprintable characters, etc.
    """
    text = text.replace("\n", " ").replace("\r", " ")
    text = re.sub(r"\s+", " ", text, flags=re.MULTILINE)
    return text.strip()


def parse_date(value: str) -> Optional[date]:
    """
    Try to parse Russian date in several common formats:
    - DD.MM.YYYY
    - DD МЕСЯЦА YYYY г.
    """
    value = value.strip().upper()

    # Format DD.MM.YYYY
    m = re.search(r"(\d{2})[.\-](\d{2})[.\-](\d{4})", value)
    if m:
        try:
            return datetime.strptime(m.group(0), "%d.%m.%Y").date()
        except ValueError:
            pass

    # Format 'DD МЕСЯЦА YYYY'
    m = re.search(r"(\d{2})\s+([А-ЯЁ]+)\s+(\d{4})", value)
    if m:
        day, month_word, year = m.groups()
        month = RUS_MONTHS.get(month_word)
        if month:
            try:
                return datetime.strptime(f"{day}.{month}.{year}", "%d.%m.%Y").date()
            except ValueError:
                pass

    return None


def extract_passport_series_number(text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extract Russian passport series (4 digits) and number (6 digits).
    
    Ищет различные форматы:
    - "1234 567890" (с пробелом)
    - "1234-567890" (с дефисом)
    - "1234567890" (без разделителя)
    - "Серия 1234 № 567890" (с ключевыми словами)
    - "ПАСПОРТ 1234 567890" (с префиксом)
    - MRZ формат: "P<RUS...1234567890..."
    """
    text_upper = text.upper()
    
    # Паттерн 1: Стандартный формат с разделителем (пробел или дефис)
    # 4 цифры + разделитель + 6 цифр
    m = re.search(r"\b(\d{4})[-\s]+(\d{6})\b", text_upper)
    if m:
        series, number = m.groups()
        if len(series) == 4 and len(number) == 6:
            return series, number
    
    # Паттерн 2: Без разделителя (10 цифр подряд)
    # Проверяем, что это не часть другого числа
    m = re.search(r"(?<!\d)(\d{4})(\d{6})(?!\d)", text_upper)
    if m:
        series, number = m.groups()
        if len(series) == 4 and len(number) == 6:
            return series, number
    
    # Паттерн 3: С ключевыми словами "СЕРИЯ", "НОМЕР", "№"
    # "СЕРИЯ 1234 НОМЕР 567890" или "СЕРИЯ 1234 № 567890"
    m = re.search(r"(?:СЕРИЯ|СЕР)[\s:]*(\d{4})[\s]*(?:НОМЕР|№|N)[\s:]*(\d{6})", text_upper)
    if m:
        series, number = m.groups()
        if len(series) == 4 and len(number) == 6:
            return series, number
    
    # Паттерн 4: "ПАСПОРТ" или "PASSPORT" перед номером
    m = re.search(r"(?:ПАСПОРТ|PASSPORT)[\s:]*(\d{4})[\s\-]+(\d{6})", text_upper)
    if m:
        series, number = m.groups()
        if len(series) == 4 and len(number) == 6:
            return series, number
    
    # Паттерн 5: MRZ формат (P<RUS...серия+номер...)
    # В MRZ серия и номер могут быть в разных местах
    m = re.search(r"P<RUS[^<]*<[^<]*<(\d{4})(\d{6})", text_upper)
    if m:
        series, number = m.groups()
        if len(series) == 4 and len(number) == 6:
            return series, number
    
    # Паттерн 6: Поиск отдельно серии и номера в разных местах
    # Сначала ищем серию (4 цифры), потом номер (6 цифр) рядом
    series_match = re.search(r"\b(\d{4})\b", text_upper)
    if series_match:
        series = series_match.group(1)
        # Ищем номер после серии (в пределах 50 символов)
        start_pos = series_match.end()
        number_match = re.search(r"\b(\d{6})\b", text_upper[start_pos:start_pos+50])
        if number_match:
            number = number_match.group(1)
            if len(series) == 4 and len(number) == 6:
                return series, number
    
    # Паттерн 7: Поиск номера отдельно (6 цифр), потом серии рядом
    number_match = re.search(r"\b(\d{6})\b", text_upper)
    if number_match:
        number = number_match.group(1)
        # Ищем серию перед номером (в пределах 20 символов)
        start_pos = max(0, number_match.start() - 20)
        series_match = re.search(r"\b(\d{4})\b", text_upper[start_pos:number_match.start()])
        if series_match:
            series = series_match.group(1)
            if len(series) == 4 and len(number) == 6:
                return series, number
    
    return None, None


def extract_division_code(text: str) -> Optional[str]:
    """
    Extract division code in format XXX-XXX.
    """
    m = re.search(r"\b(\d{3})[-\s](\d{3})\b", text)
    if not m:
        return None
    return f"{m.group(1)}-{m.group(2)}"


def infer_gender(text: str) -> Optional[str]:
    """
    Heuristic gender detection:
    - looks for explicit markers: Ж / жен -> F
    - MRZ markers: 'M<' or 'F<'
    - else defaults to None
    """
    up = text.upper()
    if " Ж" in up or "ЖЕН" in up:
        return "F"
    if " М" in up or "МУЖ" in up:
        return "M"
    mrz_match = re.search(r"\b([MF])<", up)
    if mrz_match:
        return "M" if mrz_match.group(1) == "M" else "F"
    return None


def parse_mrz_birth_and_gender(text: str) -> Tuple[Optional[date], Optional[str]]:
    """
    Try to extract birth date and gender from MRZ-like strings.
    Looks for YYMMDD followed by M/F.
    """
    lines = text.splitlines()
    for line in lines:
        m = re.search(r"(\d{2})(\d{2})(\d{2})[ ]?([MF])", line)
        if m:
            yy, mm, dd, sex = m.groups()
            try:
                # Simple pivot: years 1900-1999 -> 1900+yy, 2000-2099 -> 2000+yy (<30)
                year = 1900 + int(yy) if int(yy) >= 30 else 2000 + int(yy)
                dob = date(year, int(mm), int(dd))
                gender = "M" if sex == "M" else "F"
                return dob, gender
            except Exception:
                continue
    return None, None


def extract_issued_by(text: str) -> Optional[str]:
    """
    Heuristic extraction of issuing authority.
    - next line after keywords
    - or line containing OVD/УФМС/ГУВМ/МВД/ОВД
    """
    lines = text.splitlines()
    upper_lines = [ln.upper() for ln in lines]
    for i, ln in enumerate(upper_lines):
        if "КЕМ ВЫДАН" in ln or "ОРГАН" in ln:
            if i + 1 < len(lines):
                return lines[i + 1].strip()
    # fallback: line containing typical authority abbreviations
    for ln in lines:
        up = ln.upper()
        if any(k in up for k in ["УФМС", "ГУВМ", "МВД", "ОВД"]):
            return ln.strip()
    return None


def correct_common_typos(full_name: str) -> str:
    """
    Fix common OCR typos in Russian full names.
    """
    corrections = {
        "ИВАНОВНЧ": "ИВАНОВИЧ",
        "ПЕТРОВНЧ": "ПЕТРОВИЧ",
        "СЕРГЕЕВНЧ": "СЕРГЕЕВИЧ",
        "ОЛЕГОВНЧ": "ОЛЕГОВИЧ",
    }
    upper_name = full_name.upper()
    for wrong, right in corrections.items():
        upper_name = upper_name.replace(wrong, right)
    return upper_name.title()


def fuzzy_match(candidate: str, dictionary: Iterable[str], max_distance: int = 1) -> Optional[str]:
    """
    Very lightweight fuzzy matching (Damerau–Levenshtein with small max_distance).
    Для курсовой достаточно простого варианта.
    """

    def distance(a: str, b: str) -> int:
        dp: Dict[Tuple[int, int], int] = {}
        for i in range(len(a) + 1):
            dp[(i, 0)] = i
        for j in range(len(b) + 1):
            dp[(0, j)] = j

        for i in range(1, len(a) + 1):
            for j in range(1, len(b) + 1):
                cost = 0 if a[i - 1] == b[j - 1] else 1
                dp[(i, j)] = min(
                    dp[(i - 1, j)] + 1,
                    dp[(i, j - 1)] + 1,
                    dp[(i - 1, j - 1)] + cost,
                )
        return dp[(len(a), len(b))]

    candidate_upper = candidate.upper()
    best: Optional[str] = None
    best_dist = max_distance + 1
    for word in dictionary:
        d = distance(candidate_upper, word.upper())
        if d < best_dist and d <= max_distance:
            best = word
            best_dist = d
    return best


def postprocess_full_name(raw_text: str, dicts: DictionaryResources) -> Optional[str]:
    """
    Extract and correct full name (ФИО) using dictionaries and typo corrections.
    """
    text = normalize_text(raw_text).upper()
    # Heuristic: ФИО обычно находится в строке с 2–3 словами.
    tokens = text.split(" ")
    candidates = [t for t in tokens if len(t) >= 3]
    if not candidates:
        return None

    # Берём первые 3 релевантных токена и пытаемся поправить по словарям.
    fio_tokens = candidates[:3]
    corrected = []
    for i, token in enumerate(fio_tokens):
        if i == 0:
            match = fuzzy_match(token, dicts.surnames) or token
        elif i == 1:
            match = fuzzy_match(token, dicts.names) or token
        else:
            match = fuzzy_match(token, dicts.patronymics) or token
        corrected.append(match)

    full = " ".join(corrected)
    return correct_common_typos(full)


def postprocess_address(raw_text: str, dicts: DictionaryResources) -> Optional[str]:
    """
    Very heuristic address parsing and correction.
    """
    text = normalize_text(raw_text).upper()
    # Try to find any known city name.
    found_city = None
    for city in dicts.cities:
        if city.upper() in text:
            found_city = city
            break

    # Try to find any known street name.
    found_street = None
    for street in dicts.streets:
        if street.upper() in text:
            found_street = street
            break

    if not found_city and not found_street:
        return None

    parts = []
    if found_city:
        parts.append(found_city)
    if found_street:
        parts.append(found_street)

    # House and flat numbers simple regex
    m = re.search(r"Д\.?\s*(\d+[А-Я]?)", text)
    if m:
        parts.append(f"д. {m.group(1)}")

    m = re.search(r"КВ\.?\s*(\d+)", text)
    if m:
        parts.append(f"кв. {m.group(1)}")

    return ", ".join(parts)

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

COMMON_CORRECTIONS = {
    "Ивановнч": "Иванович",
    "Моска": "Москва",
    "ул.Ленина": "ул. Ленина",
}

DICTIONARY_PATH = Path(__file__).resolve().parent.parent / "models" / "dictionary.json"


def load_dictionary() -> Dict[str, str]:
    if not DICTIONARY_PATH.exists():
        return {}
    return json.loads(DICTIONARY_PATH.read_text(encoding="utf-8"))


NAME_PATTERN = re.compile(r"^[А-ЯЁA-Z][а-яёa-z]+$")
DATE_PATTERN = re.compile(r"(\d{2}[./-]\d{2}[./-]\d{2,4})")
SERIES_PATTERN = re.compile(r"(\d{4})\s?(?=№|N|номер|Nо|\s)")
# Поиск номера паспорта без look-behind для совместимости re (фикс-ширина не нужна)
NUMBER_PATTERN = re.compile(r"(?:№|N|номер)\s?(\d{6})")
DEPARTMENT_PATTERN = re.compile(r"(\d{3}-\d{3})")
ADDRESS_PATTERN = re.compile(
    r"(?:ул\.|улица|проспект|пр-д|дом|д\.)[\w\s.,-]+", re.IGNORECASE
)


def parse_date(value: str) -> Optional[str]:
    for fmt in ("%d.%m.%Y", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%y"):
        try:
            dt = datetime.strptime(value, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


class PostProcessingPipeline:
    def __init__(self) -> None:
        self.dictionary = load_dictionary()

    def normalize_full_name(self, text: str) -> str:
        parts = [part.capitalize() for part in text.split() if NAME_PATTERN.match(part)]
        corrected = [self.dictionary.get(part, COMMON_CORRECTIONS.get(part, part)) for part in parts]
        return " ".join(corrected)

    def normalize_address(self, text: str) -> str:
        match = ADDRESS_PATTERN.search(text)
        if not match:
            return ""
        candidate = match.group(0).strip()
        return self.dictionary.get(candidate, COMMON_CORRECTIONS.get(candidate, candidate))

    def extract_fields(self, raw_text: str) -> Dict[str, str]:
        upper_text = raw_text.upper()
        full_name = self._extract_full_name(raw_text)
        birth_date = self._extract_date(raw_text, "рождения")
        issue_date = self._extract_date(raw_text, "выдачи")
        passport_series = self._match_regex(SERIES_PATTERN, upper_text, default="0000")
        passport_number = self._match_regex(NUMBER_PATTERN, upper_text, default="000000")
        department_code = self._match_regex(DEPARTMENT_PATTERN, raw_text, default="000-000")
        issued_by = self._extract_issued_by(raw_text)
        address = self.normalize_address(raw_text)

        return {
            "full_name": full_name,
            "birth_date": birth_date or "1990-01-01",
            "passport_series": passport_series,
            "passport_number": passport_number,
            "department_code": department_code,
            "issue_date": issue_date or "2010-01-01",
            "issued_by": issued_by,
            "registration_address": address,
        }

    def _extract_full_name(self, text: str) -> str:
        lines = [
            line for line in text.splitlines() if line.lower().startswith("фио") or line.count(" ") >= 2
        ]
        if not lines:
            tokens = [token for token in text.split() if NAME_PATTERN.match(token)]
            return self.normalize_full_name(" ".join(tokens[:3]))
        _, value = lines[0].split(":", 1) if ":" in lines[0] else ("", lines[0])
        return self.normalize_full_name(value.strip())

    def _extract_date(self, text: str, anchor: str) -> Optional[str]:
        for line in text.splitlines():
            if anchor in line.lower():
                match = DATE_PATTERN.search(line)
                if match:
                    parsed = parse_date(match.group(1))
                    if parsed:
                        return parsed
        match = DATE_PATTERN.search(text)
        return parse_date(match.group(1)) if match else None

    @staticmethod
    def _match_regex(pattern: re.Pattern[str], text: str, default: str = "") -> str:
        match = pattern.search(text)
        return match.group(1) if match else default

    def _extract_issued_by(self, text: str) -> str:
        for line in text.splitlines():
            if "кем" in line.lower() or "выдан" in line.lower():
                return line.split(":", 1)[-1].strip()
        return "УФМС России"

