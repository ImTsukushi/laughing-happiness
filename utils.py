import os
import sys
import pandas as pd
import configparser
import logging

from pptx.dml.color import RGBColor


def get_base_dir():
    """
    Возвращает базовую директорию приложения.
    Если приложение собрано PyInstaller'ом,
    используется sys._MEIPASS.
    """
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def load_config():
    """
    Загружает файл конфигурации config.ini из базовой директории.
    Возвращает объект ConfigParser.
    """
    config = configparser.ConfigParser()
    BASE_DIR = get_base_dir()
    config_path = os.path.join(BASE_DIR, 'config.ini')
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Файл конфигурации не найден по пути {config_path}")
    with open(config_path, 'r', encoding='utf-8') as config_file:
        config.read_file(config_file)
    return config


def ensure_directories_exist():
    """
    Создаёт при необходимости все требуемые директории,
    перечисленные в файле конфигурации.
    """
    config = load_config()
    BASE_DIR = get_base_dir()

    DATA_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'DATA_DIR'))
    TEMPLATE_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'TEMPLATE_DIR'))
    STATIC_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'STATIC_DIR'))
    PRESENTATION_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'PRESENTATION_DIR'))
    PPTEMPLATES_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'PPTEMPLATES_DIR'))

    directories = {
        'data': DATA_DIR,
        'templates': TEMPLATE_DIR,
        'static': STATIC_DIR,
        'presentation': PRESENTATION_DIR,
        'PPtemplates': PPTEMPLATES_DIR
    }

    for name, path in directories.items():
        if not os.path.exists(path):
            try:
                os.makedirs(path)
                print(f"Создана директория: {path}")
            except Exception as e:
                print(f"Ошибка при создании директории {name}: {e}")


def ensure_excel_exists():
    """
    Проверяет наличие файлов Excel (data.xlsx и Сводная таблица.xlsx) в нужных директориях.
    Если нет — создаёт пустые файлы с необходимыми столбцами.
    """
    config = load_config()
    BASE_DIR = get_base_dir()

    DATA_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'DATA_DIR'))
    EXCEL_FILE = os.path.join(DATA_DIR, config.get('PATHS', 'EXCEL_FILE'))
    SUMMARY_FILE = os.path.join(DATA_DIR, config.get('PATHS', 'SUMMARY_FILE'))

    if not os.path.exists(EXCEL_FILE):
        columns = [
            'Title 1', 'Title 1_Font', 'Title 1_Size', 'Title 1_Bold', 'Title 1_Italic',
            'Text Placeholder 3', 'Text Placeholder 3_Font', 'Text Placeholder 3_Size', 'Text Placeholder 3_Bold', 'Text Placeholder 3_Italic',
            'Text Placeholder 2', 'Text Placeholder 2_Font', 'Text Placeholder 2_Size', 'Text Placeholder 2_Bold', 'Text Placeholder 2_Italic',
            'Text Placeholder 4', 'Text Placeholder 4_Font', 'Text Placeholder 4_Size', 'Text Placeholder 4_Bold', 'Text Placeholder 4_Italic',
            'Text Placeholder 5', 'Text Placeholder 5_Font', 'Text Placeholder 5_Size', 'Text Placeholder 5_Bold', 'Text Placeholder 5_Italic',
            'Text Placeholder 6', 'Text Placeholder 6_Font', 'Text Placeholder 6_Size', 'Text Placeholder 6_Bold', 'Text Placeholder 6_Italic',
            'Text Placeholder 7', 'Text Placeholder 7_Font', 'Text Placeholder 7_Size', 'Text Placeholder 7_Bold', 'Text Placeholder 7_Italic',
            'Image1Path', 'Image1Left', 'Image1Top', 'Image1Width', 'Image1Height',
            'Image2Path', 'Image2Left', 'Image2Top', 'Image2Width', 'Image2Height',
            'RotateImage1', 'RotateImage2',
            'Шаблон', 'Макет',
            'ОП', 'NeedSecondCase'
        ]
        df = pd.DataFrame(columns=columns)
        df.to_excel(EXCEL_FILE, index=False)

    if not os.path.exists(SUMMARY_FILE):
        columns = [
            'Год', 'Месяц', 'Дивизион', 'ОП',
            'Код МРТ', 'МРТ',
            'Код РГТП', 'РГТП', 'Код ТП', 'ТП',
            'Вид манипуляции', 'Влияние'
        ]
        df = pd.DataFrame(columns=columns)
        df.to_excel(SUMMARY_FILE, index=False)


def clean_text(text):
    """
    Удаляет лишние символы из строк и заменяет 'nan' на пустую строку.
    """
    if isinstance(text, str):
        return text.replace('_x000D_', '').replace('\r', '').replace('nan', '')
    return text


def get_image_setting(setting_name, default_value, layout=None):
    """
    Получает настройку изображения для указанного макета из config.ini.
    Сначала пытается получить настройку из секции IMAGE_SETTINGS_{layout},
    затем из секции IMAGE_SETTINGS.
    """
    config = load_config()
    if layout:
        section = f'IMAGE_SETTINGS_{layout}'
        if config.has_section(section) and config.has_option(section, setting_name):
            return config.get(section, setting_name)
    return config.get('IMAGE_SETTINGS', setting_name, fallback=str(default_value))


def get_image_setting_float(setting_name, default_value, layout=None):
    """
    Аналогично get_image_setting, но возвращает float.
    """
    value = get_image_setting(setting_name, default_value, layout)
    try:
        return float(value)
    except ValueError:
        return float(default_value)


def get_font_setting(placeholder_name, setting_name, default_value, layout=None):
    """
    Получает настройку шрифта для указанного placeholder из config.ini.
    Сначала ищет в секции FONT_SETTINGS_{layout}, затем в FONT_SETTINGS.
    """
    config = load_config()
    setting_key = f'{placeholder_name}_{setting_name}'
    if layout:
        section = f'FONT_SETTINGS_{layout}'
        if config.has_section(section) and config.has_option(section, setting_key):
            return config.get(section, setting_key)
    return config.get('FONT_SETTINGS', setting_key, fallback=str(default_value))


def get_font_setting_bool(placeholder_name, setting_name, default_value, layout=None):
    """
    Аналогично get_font_setting, но возвращает булево значение.
    """
    config = load_config()
    setting_key = f'{placeholder_name}_{setting_name}'
    if layout:
        section = f'FONT_SETTINGS_{layout}'
        if config.has_section(section) and config.has_option(section, setting_key):
            return config.getboolean(section, setting_key)
    return config.getboolean('FONT_SETTINGS', setting_key, fallback=default_value)
