// Функция для переключения видимости содержимого fieldset
function toggleFieldset(button) {
    const fieldset = button.closest('fieldset');
    const content = fieldset.querySelector('.fieldset-content');
    const isCollapsed = content.classList.contains('collapsed');

    // Переключаем классы
    content.classList.toggle('collapsed');
    button.classList.toggle('collapsed');

    // Меняем текст кнопки при необходимости (например, на '▲' для сворачивания)
    // button.textContent = isCollapsed ? '▼' : '▲';
}

// Объект с соответствиями дивизионов и ОП
const divisionToOP = {
    'Северо-Запад': ['Запад', 'Пермь', 'Санкт-Петербург', 'Север', 'Ярославль'],
    'Москва-Центр': ['Воронеж', 'Москва', 'Нижний Новгород', 'Тула'],
    'Юг': ['Волгоград', 'Донецк', 'Краснодар', 'Ростов', 'Севастополь', 'Ставрополь', 'Северный Кавказ'],
    'Урал-Поволжье': ['Екатеринбург', 'Казань', 'Омск', 'Самара', 'Тюмень', 'Уфа', 'Челябинск'],
    'Сибирь и ДВ': ['Владивосток', 'Барнаул', 'Иркутск', 'Красноярск', 'Новосибирск', 'Хабаровск']
};

// Функция для обновления опций ОП на основе выбранного дивизиона
function updateOPOptions() {
    const divisionSelect = document.getElementById('division');
    const opSelect = document.getElementById('op');

    // Очищаем текущие опции
    opSelect.innerHTML = '';

    // Получаем список ОП для выбранного дивизиона
    const ops = divisionToOP[divisionSelect.value] || [];

    // Добавляем новые опции
    ops.forEach(op => {
        const option = document.createElement('option');
        option.value = op;
        option.textContent = op;
        opSelect.appendChild(option);
    });
}

// Функция для автоматического заполнения поля "Влияние" на основе выбранного "Вида манипуляции"
function updateInfluence() {
    const manipulationType = document.getElementById('manipulation_type');
    const influence = document.getElementById('influence');
    const selectedValue = manipulationType.value;
    if (selectedValue === 'Фотографии с плакатов, экранов телефона/планшета и т.п.' ||
        selectedValue === 'Фотографирование тех SKU, которых нет в продаже в данной Торговой Точке') {
        influence.value = 'Дистрибуция';
    } else {
        influence.value = 'Картина успеха';
    }
}

// Функция для обновления видимых полей формы на основе выбранного макета
function updateFormFields() {
    const layout = document.getElementById('layout').value;

    // Скрываем все группы полей по умолчанию
    const allGroups = document.querySelectorAll('.field-group');
    allGroups.forEach(group => group.style.display = 'none');

    // Всегда отображаем поле ТП/СПП и Комментарий
    document.getElementById('group-tp-spp').style.display = 'block';
    document.getElementById('group-comment').style.display = 'block';

    if (layout === 'Одно фото, одна ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
    } else if (layout === 'Одно фото, две ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';
    } else if (layout === 'Одно фото, три ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';
        document.getElementById('group-info-tt3').style.display = 'block';
    } else if (layout === 'Два фото, одна ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-photo-tt2').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
    } else if (layout === 'Два фото, две ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-photo-tt2').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';
    } else if (layout === 'Два фото, четыре ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-photo-tt2').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';
        document.getElementById('group-info-tt3').style.display = 'block';
        document.getElementById('group-info-tt4').style.display = 'block';
    } else if (layout === 'Четыре фото, две ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-photo-tt2').style.display = 'block';
        document.getElementById('group-photo-tt3').style.display = 'block';
        document.getElementById('group-photo-tt4').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';
    } else if (layout === 'Четыре фото, четыре ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-photo-tt2').style.display = 'block';
        document.getElementById('group-photo-tt3').style.display = 'block';
        document.getElementById('group-photo-tt4').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';
        document.getElementById('group-info-tt3').style.display = 'block';
        document.getElementById('group-info-tt4').style.display = 'block';
    } else if (layout === 'Восемь фото, две ТТ') {
        document.getElementById('group-photo-tt1').style.display = 'block';
        document.getElementById('group-photo-tt2').style.display = 'block';
        document.getElementById('group-photo-tt5').style.display = 'block';
        document.getElementById('group-photo-tt6').style.display = 'block';
        document.getElementById('group-info-tt1').style.display = 'block';
        document.getElementById('group-info-tt2').style.display = 'block';

        // Опциональные поля
        document.getElementById('group-photo-tt3').style.display = 'block';
        document.getElementById('group-photo-tt4').style.display = 'block';
        document.getElementById('group-photo-tt7').style.display = 'block';
        document.getElementById('group-photo-tt8').style.display = 'block';
    }
}

// Функция для удаления пробелов в начале и конце ввода
function trimInputField(event) {
    event.target.value = event.target.value.trim();
}

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация значений при загрузке страницы
    updateOPOptions();
    updateInfluence();
    updateFormFields();

    // Обработчик изменения дивизиона
    document.getElementById('division').addEventListener('change', updateOPOptions);

    // Обработчик изменения вида манипуляции
    document.getElementById('manipulation_type').addEventListener('change', updateInfluence);

    // Обработчик изменения макета
    document.getElementById('layout').addEventListener('change', updateFormFields);

    // Обработчики для кнопок сворачивания/разворачивания fieldset
    const toggleButtons = document.querySelectorAll('.toggle-btn');
    toggleButtons.forEach(function(btn) {
        btn.addEventListener('click', function() {
            toggleFieldset(btn);
        });
    });
// Массив с идентификаторами полей, где нужно удалить пробелы
    const trimFields = ['rg_tp_code', 'rg_tp', 'tp_code', 'tp'];

    // Добавляем обработчик события 'blur' для каждого указанного поля
    trimFields.forEach(function(fieldId) {
        const inputField = document.getElementById(fieldId);
        if (inputField) {
            inputField.addEventListener('blur', trimInputField);
        }
    });

    // Обработчики для полей загрузки файлов фотографий
    const photoInputs = [
        { fileInputId: 'photo_tt1_file', textInputId: 'photo_tt1' },
        { fileInputId: 'photo_tt2_file', textInputId: 'photo_tt2' },
        { fileInputId: 'photo_tt3_file', textInputId: 'photo_tt3' },
        { fileInputId: 'photo_tt4_file', textInputId: 'photo_tt4' },
        { fileInputId: 'photo_tt5_file', textInputId: 'photo_tt5' },
        { fileInputId: 'photo_tt6_file', textInputId: 'photo_tt6' },
        { fileInputId: 'photo_tt7_file', textInputId: 'photo_tt7' },
        { fileInputId: 'photo_tt8_file', textInputId: 'photo_tt8' }
    ];

    photoInputs.forEach(function(photoInput) {
        const fileInput = document.getElementById(photoInput.fileInputId);
        const textInput = document.getElementById(photoInput.textInputId);

        fileInput.addEventListener('change', function() {
            if (fileInput.files.length > 0) {
                const file = fileInput.files[0];
                textInput.value = file.name; // Обновляем текстовое поле именем файла
            }
        });
    });
});