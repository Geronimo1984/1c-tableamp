# Ведущие нули в артикулах сохраняются, а архив-бомба отсекается до чтения.
# Фрагмент TableAmp, показан для ознакомления. Полный исходный код не публикуется. Условия — в файле LICENSE.

def zero_mask(number_format: str | None) -> int:
    """Длина маски ведущих нулей: «0000000000» -> 10 (артикул 0123456789 хранится числом 123456789).
    Остальные форматы -> 0: дробные («0.00») стоят на ценах, их вид на экране округлён."""
    first = (number_format or "").split(";")[0]
    return len(first) if len(first) > 1 and not first.strip("0") else 0


def with_zeros(text: str, width: int) -> str:
    """Вернуть целому числу ведущие нули маски; дробные, отрицательные и тексты не меняются."""
    return text.zfill(width) if text.isdecimal() else text


ZIP_FORMATS = (".xlsx", ".xlsm", ".xlsb", ".ods", ".docx")
ZIP_MAX_UNPACKED = 4 * 2 ** 30   # больше 4 ГБ в распакованном виде — не читаем
ZIP_MAX_RATIO = 200              # сжатие сильнее 200:1 у крупной части архива — признак zip-бомбы
ZIP_RATIO_FROM = 10 * 2 ** 20    # части меньше 10 МБ сжимаются как угодно (пустые листы, повторы)


class UnsafeFile(ValueError):
    """Файл похож на zip-бомбу: читать его нельзя."""


def check_archive(path: str) -> None:
    """Проверка xlsx/ods/docx/xlsb до чтения: распакованный размер и степень сжатия по оглавлению архива."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as archive:
            items = archive.infolist()
    except zipfile.BadZipFile as error:
        raise UnsafeFile(f"файл повреждён или это не {os.path.splitext(path)[1]}: {error}") from error
    total = sum(item.file_size for item in items)
    if total > ZIP_MAX_UNPACKED:
        raise UnsafeFile(f"в распакованном виде файл больше {ZIP_MAX_UNPACKED // 2 ** 30} ГБ — похоже на zip-бомбу")
    for item in items:
        if item.file_size > ZIP_RATIO_FROM and item.file_size > ZIP_MAX_RATIO * max(item.compress_size, 1):
            raise UnsafeFile(f"часть файла «{item.filename}» сжата сильнее {ZIP_MAX_RATIO}:1 — похоже на zip-бомбу")
