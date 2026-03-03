// Жедел функциялар
document.addEventListener('DOMContentLoaded', function() {
    // Автоматты түрде бүгінгі күнді орнату
    const today = new Date().toISOString().split('T')[0];
    const dateInput = document.getElementById('publish_date');
    if (dateInput && !dateInput.value) {
        dateInput.value = today;
    }

    // Пішімді растау
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const requiredFields = form.querySelectorAll('[required]');
            let valid = true;

            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    valid = false;
                    field.style.borderColor = 'red';
                } else {
                    field.style.borderColor = '';
                }
            });

            if (!valid) {
                e.preventDefault();
                alert('Міндетті өрістерді толтырыңыз!');
            }
        });
    });
});

// API арқылы статистиканы жаңарту
async function updateStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();

        // Статистиканы жаңарту
        document.querySelectorAll('.stat-number').forEach(element => {
            const statType = element.closest('.stat-card').querySelector('h3').textContent;
            if (statType.includes('материалдар')) {
                element.textContent = stats.materials_count;
            } else if (statType.includes('Пәндер')) {
                element.textContent = stats.subjects_count;
            } else if (statType.includes('Оқытушылар')) {
                element.textContent = stats.teachers_count;
            } else if (statType.includes('Материал түрлері')) {
                element.textContent = stats.types_count;
            }
        });
    } catch (error) {
        console.error('Статистиканы жаңарту қатесі:', error);
    }
}