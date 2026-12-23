// static/js/browser/copyMixtape.js
import { showErrorToast } from '../common/toastSystem.js';

/**
 * Copies a mixtape: asks for the title of the copy first, as its link is made from it and stays,
 * then opens the copy in the editor.
 */
export function initCopyMixtape() {
    const modalElement = document.getElementById('copyMixtapeModal');
    const form = document.getElementById('copyMixtapeForm');
    const title = document.getElementById('copyMixtapeTitle');
    const submit = form.querySelector('[type="submit"]');
    const modal = new bootstrap.Modal(modalElement);
    let slug = null;

    document.querySelectorAll('.btn-copy').forEach(btn => {
        btn.addEventListener('click', () => {
            slug = btn.dataset.slug;
            const suffix = ' (copy)';
            title.value = btn.dataset.title.slice(0, title.maxLength - suffix.length) + suffix;
            submit.disabled = false;
            modal.show();
        });
    });

    modalElement.addEventListener('shown.bs.modal', () => title.select());

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        // A second click would make a second copy
        submit.disabled = true;
        try {
            const response = await fetch(`/mixtapes/copy/${slug}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title: title.value }),
            });
            const answer = await response.json();
            if (!response.ok) throw new Error(answer.error);
            window.location.href = answer.url;
        } catch (error) {
            console.error('Copy failed:', error);
            submit.disabled = false;
            showErrorToast('Could not copy the mixtape. Try again.');
        }
    });
}
