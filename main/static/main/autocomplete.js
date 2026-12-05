/**
 * Autocomplete функциональность для больших списков
 */

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация всех autocomplete полей
    initAutocompleteFields();
});

function initAutocompleteFields() {
    // Поиск всех полей с data-autocomplete-url
    const autocompleteFields = document.querySelectorAll('[data-autocomplete-url]');
    
    autocompleteFields.forEach(field => {
        const searchUrl = field.dataset.autocompleteUrl;
        const minChars = parseInt(field.dataset.minChars || '2');
        const placeholder = field.placeholder || 'Начните вводить...';
        
        field.setAttribute('placeholder', placeholder);
        
        let debounceTimer = null;
        
        field.addEventListener('input', function() {
            clearTimeout(debounceTimer);
            const query = this.value.trim();
            
            if (query.length < minChars) {
                clearAutocompleteOptions(field);
                return;
            }
            
            debounceTimer = setTimeout(() => {
                fetchAutocompleteOptions(field, searchUrl, query, minChars);
            }, 300);
        });
        
        // Сохранение выбранного значения при отправке формы
        field.closest('form')?.addEventListener('submit', function() {
            const selected = field.querySelector('.autocomplete-selected');
            if (selected) {
                field.value = selected.dataset.value;
            }
        });
    });
}

async function fetchAutocompleteOptions(field, searchUrl, query, minChars) {
    try {
        const url = new URL(searchUrl, window.location.origin);
        url.searchParams.set('q', query);
        
        const response = await fetch(url);
        if (!response.ok) return;
        
        const data = await response.json();
        updateAutocompleteOptions(field, data, query);
    } catch (error) {
        console.error('Autocomplete error:', error);
    }
}

function updateAutocompleteOptions(field, items, query) {
    const select = field.closest('.autocomplete-wrapper')?.querySelector('.autocomplete-select') 
                   || field.nextElementSibling;
    
    if (!select || select.tagName !== 'SELECT') return;
    
    // Сохраняем оригинальные опции
    if (!select.dataset.originalOptions) {
        select.dataset.originalOptions = select.innerHTML;
    }
    
    const originalOptions = select.dataset.originalOptions;
    const lowerQuery = query.toLowerCase();
    
    // Фильтруем опции
    const filteredOptions = Array.from(select.options)
        .filter(opt => {
            if (opt.value === '' || opt.disabled) return false;
            return opt.text.toLowerCase().includes(lowerQuery);
        })
        .slice(0, 50); // Ограничиваем 50 результатами
    
    // Восстанавливаем оригинальные и добавляем "быстрый выбор"
    select.innerHTML = originalOptions;
    
    // Добавляем найденные опции в начало
    filteredOptions.forEach(opt => {
        const newOpt = document.createElement('option');
        newOpt.value = opt.value;
        newOpt.textContent = opt.text;
        newOpt.selected = (opt.value === select.value);
        select.insertBefore(newOpt, select.firstChild);
    });
    
    // Если найдено мало результатов, показываем "создать новый"
    if (filteredOptions.length === 0 && items && items.length > 0) {
        const createOpt = document.createElement('option');
        createOpt.value = '__create__';
        createOpt.textContent = `+ Создать: "${query}"`;
        createOpt.classList.add('text-primary', 'fw-bold');
        select.insertBefore(createOpt, select.firstChild);
    }
}

function clearAutocompleteOptions(field) {
    const select = field.closest('.autocomplete-wrapper')?.querySelector('.autocomplete-select')
                   || field.nextElementSibling;
    
    if (select && select.dataset.originalOptions) {
        select.innerHTML = select.dataset.originalOptions;
    }
}

// Функция для динамического добавления autocomplete полей
function addAutocompleteField(field, searchUrl, minChars = 2) {
    field.dataset.autocompleteUrl = searchUrl;
    field.dataset.minChars = minChars;
    initAutocompleteFields();
}
