/* Optional local draft feedback only. Never persist or transmit the note. */
(() => {
    const updateCount = () => {
        const input = document.getElementById('id_content');
        const count = document.querySelector('[data-content-count]');
        if (!input || !count) return;
        const words = input.value.trim().split(/\s+/u).filter(Boolean).length;
        const locale = count.dataset.language || 'en';
        const plural = new Intl.PluralRules(locale).select(words);
        const unit = {one: count.dataset.wordOne, few: count.dataset.wordFew, many: count.dataset.wordMany, other: count.dataset.wordMany}[plural];
        count.textContent = `${new Intl.NumberFormat(locale).format(words)} ${unit}`;
        count.hidden = false;
    };
    const initializeEditor = () => {
        updateCount();
        const editor = document.getElementById('note-form-card');
        if (!editor) return;
        const error = editor.querySelector('[aria-invalid="true"]:not([type="hidden"])') || editor.querySelector('.form-errors');
        if (error) error.focus();
    };
    document.addEventListener('input', (event) => {
        if (event.target.id === 'id_content') updateCount();
    });
    document.addEventListener('htmx:afterSettle', (event) => {
        if (event.detail.target?.id === 'note-form-card') initializeEditor();
    });
    initializeEditor();
})();
