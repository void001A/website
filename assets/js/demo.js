'use strict';
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('nav a[href]').forEach(link => {
        if (new URL(link.href, location.href).pathname === location.pathname) {
            link.setAttribute('aria-current', 'page');
        }
    });
    // Ordinary Django form posts work without JavaScript; no client-side fake success.
    document.querySelectorAll('form[method="post"]').forEach(form => {
        form.addEventListener('submit', () => {
            const button = form.querySelector('button[type="submit"]');
            if (button) button.disabled = true;
        });
    });
});
