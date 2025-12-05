// Функция для включения режима редактирования
function editRow(button) {
    const row = button.closest('tr');
    const editableCells = row.querySelectorAll('.editable');
    const saveBtn = row.querySelector('.save-btn');
    const editBtn = row.querySelector('.edit-btn');

    // Пробегаемся по редактируемым ячейкам
    editableCells.forEach((cell, index) => {
        // Если в ячейке есть ссылка (anchor), берём из неё реальный URL
        const anchor = cell.querySelector('a.photo-link');
        if (anchor && anchor.dataset.originalUrl) {
            cell.textContent = anchor.dataset.originalUrl.trim();
        }

        // --- Добавляем выпадающий список для макета ---
        // Предположим, что "Макет" идёт после 15 предыдущих editable-столбцов:
        // (ТП/СПП = 0, Вид манипуляции = 1, Фото 1-8 = 2..9, Инфо о ТТ №1..4 = 10..13, Комментарий = 14)
        // Следовательно, "Макет" будет под индексом 15.
        if (index === 15) {
            // Сохраняем текущее значение макета
            const currentLayout = cell.textContent.trim();
            // Формируем options для select
            const layouts = [
                "Одно фото, одна ТТ",
                "Одно фото, две ТТ",
                "Одно фото, три ТТ",
                "Два фото, одна ТТ",
                "Два фото, две ТТ",
                "Два фото, четыре ТТ",
                "Четыре фото, две ТТ",
                "Четыре фото, четыре ТТ",
                "Восемь фото, две ТТ"
            ];

            // Генерируем HTML для select
            let selectHtml = '<select>';
            layouts.forEach(optionValue => {
                // Если значение совпадает с тем, что было в ячейке, ставим selected
                const selectedAttr = (optionValue === currentLayout) ? 'selected' : '';
                selectHtml += `<option value="${optionValue}" ${selectedAttr}>${optionValue}</option>`;
            });
            selectHtml += '</select>';

            // Заменяем содержимое ячейки на select
            cell.innerHTML = selectHtml;
        } else {
            // В остальных ячейках делаем обычный contentEditable
            cell.contentEditable = 'true';
            cell.classList.add('editing');
        }
    });

    // Меняем видимость кнопок
    editBtn.style.display = 'none';
    saveBtn.style.display = 'inline-block';
}

// Функция для сохранения изменений
function saveRow(button) {
    const row = button.closest('tr');
    const index = row.dataset.index;
    const editableCells = row.querySelectorAll('.editable');
    const saveBtn = row.querySelector('.save-btn');
    const editBtn = row.querySelector('.edit-btn');

    // Собираем данные из ячеек
    // Заметьте, что теперь в позиции 15 лежит select, и мы должны взять его value
    const data = {
        'ТП/СПП': editableCells[0].textContent.trim(),
        'Вид манипуляции': editableCells[1].textContent.trim(),
        'Фото в ТТ №1': editableCells[2].textContent.trim(),
        'Фото в ТТ №2': editableCells[3].textContent.trim(),
        'Фото в ТТ №3': editableCells[4].textContent.trim(),
        'Фото в ТТ №4': editableCells[5].textContent.trim(),
        'Фото в ТТ №5': editableCells[6].textContent.trim(),
        'Фото в ТТ №6': editableCells[7].textContent.trim(),
        'Фото в ТТ №7': editableCells[8].textContent.trim(),
        'Фото в ТТ №8': editableCells[9].textContent.trim(),
        'Информация о ТТ №1': editableCells[10].textContent.trim(),
        'Информация о ТТ №2': editableCells[11].textContent.trim(),
        'Информация о ТТ №3': editableCells[12].textContent.trim(),
        'Информация о ТТ №4': editableCells[13].textContent.trim(),
        'Комментарий': editableCells[14].textContent.trim(),
        // "Нужно найти второй случай" — это чекбокс, не входит в editableCells:
        'Нужно найти второй случай': row.querySelector('.toggle-second-case').checked,
        // Макет (index = 15) — ищем select внутри ячейки:
        'Макет': (() => {
            const select = editableCells[15].querySelector('select');
            if (select) {
                return select.value;
            } else {
                // если вдруг почему-то select нет, берем textContent
                return editableCells[15].textContent.trim();
            }
        })()
    };

    // Отправляем данные на сервер
    fetch(`/update_row/${index}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        if (result.status === 'success') {
            // Отключаем редактирование и восстанавливаем отображение
            editableCells.forEach((cell, i) => {
                cell.classList.remove('editing');
                // Возвращаем исходный текст, если был select
                if (i === 15) {
                    cell.textContent = data['Макет'];
                } else {
                    cell.contentEditable = 'false';
                }
            });

            // Обновляем ссылки на фото, если необходимо
            updatePhotoLinks(editableCells[2], data['Фото в ТТ №1']);
            updatePhotoLinks(editableCells[3], data['Фото в ТТ №2']);
            updatePhotoLinks(editableCells[4], data['Фото в ТТ №3']);
            updatePhotoLinks(editableCells[5], data['Фото в ТТ №4']);
            updatePhotoLinks(editableCells[6], data['Фото в ТТ №5']);
            updatePhotoLinks(editableCells[7], data['Фото в ТТ №6']);
            updatePhotoLinks(editableCells[8], data['Фото в ТТ №7']);
            updatePhotoLinks(editableCells[9], data['Фото в ТТ №8']);

            // Возвращаем кнопки в исходное состояние
            editBtn.style.display = 'inline-block';
            saveBtn.style.display = 'none';

            alert('Изменения сохранены успешно!');
        } else {
            alert('Ошибка при сохранении изменений: ' + result.message);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Ошибка при сохранении изменений');
    });
}

// Функция для обновления ссылок на фото
function updatePhotoLinks(cell, url) {
    if (url && (url.includes('http://') || url.includes('https://'))) {
        cell.innerHTML = `<a href="${url}" class="photo-link" target="_blank">${url}</a>`;
    } else {
        cell.textContent = url;
    }
}

// Логика для чекбоксов "Нужно найти второй случай"
document.addEventListener('DOMContentLoaded', function() {
    // Находим все чекбоксы .toggle-second-case
    const checkboxes = document.querySelectorAll('.toggle-second-case');

    checkboxes.forEach(function(checkbox) {
        const row = checkbox.closest('tr');

        // Сразу при загрузке страницы помечаем строку, если чекбокс установлен
        if (checkbox.checked) {
            row.classList.add('second-case-highlight');
        }

        // Реагируем на изменение чекбокса
        checkbox.addEventListener('change', function() {
            const index = row.dataset.index; // <tr data-index="{{ loop.index0 }}">
            const isChecked = this.checked;

            // Если чекбокс включён — добавляем класс, если выключён — убираем
            if (isChecked) {
                row.classList.add('second-case-highlight');
            } else {
                row.classList.remove('second-case-highlight');
            }

            // Собираем данные из ячеек
            const editableCells = row.querySelectorAll('.editable');
            const data = {
                'ТП/СПП': editableCells[0].textContent.trim(),
                'Вид манипуляции': editableCells[1].textContent.trim(),
                'Фото в ТТ №1': getPhotoValue(editableCells[2]),
                'Фото в ТТ №2': getPhotoValue(editableCells[3]),
                'Фото в ТТ №3': getPhotoValue(editableCells[4]),
                'Фото в ТТ №4': getPhotoValue(editableCells[5]),
                'Фото в ТТ №5': getPhotoValue(editableCells[6]),
                'Фото в ТТ №6': getPhotoValue(editableCells[7]),
                'Фото в ТТ №7': getPhotoValue(editableCells[8]),
                'Фото в ТТ №8': getPhotoValue(editableCells[9]),
                'Информация о ТТ №1': editableCells[10].textContent.trim(),
                'Информация о ТТ №2': editableCells[11].textContent.trim(),
                'Информация о ТТ №3': editableCells[12].textContent.trim(),
                'Информация о ТТ №4': editableCells[13].textContent.trim(),
                'Комментарий': editableCells[14].textContent.trim(),
                'Нужно найти второй случай': isChecked,
                // Макет - точно так же берём textContent (если select не редактируется при чекбоксе)
                'Макет': editableCells[15].textContent.trim()
            };

            // Обновляем данные на сервере
            fetch(`/update_row/${index}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(result => {
                if (result.status !== 'success') {
                    alert('Ошибка при обновлении: ' + result.message);
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Ошибка при обновлении чекбокса');
            });
        });

        // Функция-помощник, возвращающая реальную ссылку (если есть data-original-url)
        function getPhotoValue(cell) {
            const anchor = cell.querySelector('a.photo-link');
            if (anchor && anchor.dataset.originalUrl) {
                return anchor.dataset.originalUrl.trim();
            } else {
                return cell.textContent.trim();
            }
        }
    });
});
