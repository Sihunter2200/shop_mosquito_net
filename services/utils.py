from fluentogram import TranslatorRunner

def parse_dimensions(text: str) -> tuple[float, float]:
    # Приводим к нижнему регистру, чтобы поймать и заглавную 'Х'
    cleaned_text = text.lower()

    # Заменяем все популярные разделители на обычный пробел
    cleaned_text = cleaned_text.replace(',', ' ') # Запятая
    cleaned_text = cleaned_text.replace('х', ' ') # Русская 'х'
    cleaned_text = cleaned_text.replace('x', ' ') # Английская 'x'
    cleaned_text = cleaned_text.replace('*', ' ') # Звездочка
    cleaned_text = cleaned_text.replace('см', '') # Удаляем 'см', если юзер их дописал

    # Делим строку по пробелам (метод split() сам удалит лишние двойные пробелы)
    parts = cleaned_text.split()

    # Если ввели не 2 числа, просто кидаем ValueError. Текст ошибки внутри ValueError писать необязательно.
    if len(parts) != 2:
        raise ValueError("Invalid format")

    try:
        width = float(parts[0])
        height = float(parts[1])
    except ValueError:
        raise ValueError("Not numbers")

    return width, height


def parse_phone_number(text: str) -> str:
    phone = text.strip()

    if phone.startswith("+7") and len(phone) == 12 and phone[1:].isdigit():
        return phone

    if phone.startswith("8") and len(phone) == 11 and phone.isdigit():
        return phone

    raise ValueError("Invalid phone number")
