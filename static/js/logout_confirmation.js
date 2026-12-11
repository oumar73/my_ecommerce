const logoutDialog = document.querySelector('[data-logout-dialog]');

if (logoutDialog) {
    const cancelButton = logoutDialog.querySelector('[data-logout-cancel]');
    const confirmButton = logoutDialog.querySelector('.logout-confirm-yes');
    let logoutTrigger = null;
    let mobileMenu = null;

    function closeLogoutDialog() {
        logoutDialog.hidden = true;
        if (window.innerWidth <= 800) {
            document.querySelector('.btn-navbar-toggle')?.focus();
        } else {
            logoutTrigger?.focus();
        }
    }

    document.addEventListener('click', (event) => {
        const trigger = event.target.closest('[data-logout-confirm]');
        if (!trigger) {
            return;
        }

        event.preventDefault();
        logoutTrigger = trigger;
        mobileMenu = trigger.closest('.nav-links');
        mobileMenu?.classList.remove('is-open');
        logoutDialog.hidden = false;
        confirmButton.focus();
    });

    cancelButton.addEventListener('click', closeLogoutDialog);

    logoutDialog.addEventListener('click', (event) => {
        if (event.target === logoutDialog) {
            closeLogoutDialog();
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !logoutDialog.hidden) {
            closeLogoutDialog();
        }
    });
}
