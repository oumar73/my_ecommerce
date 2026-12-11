const notificationToastContainer = document.querySelector(
    '[data-notification-toast-container]',
);

function showNotification(message, type = 'info') {
    if (!notificationToastContainer) {
        return;
    }

    const toast = document.createElement('div');
    toast.className = `notification-toast notification-toast-${type}`;
    toast.setAttribute('role', type === 'error' ? 'alert' : 'status');
    toast.textContent = message;
    notificationToastContainer.appendChild(toast);

    window.requestAnimationFrame(() => {
        toast.classList.add('is-visible');
    });

    window.setTimeout(() => {
        toast.classList.remove('is-visible');
        window.setTimeout(() => toast.remove(), 180);
    }, 4000);
}

window.showNotification = showNotification;
