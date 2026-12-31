(function () {
  const banner = document.getElementById('notification-banner');

  function getCsrfToken() {
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (input) return input.value;
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : '';
  }

  function showBanner(text, isError) {
    if (!banner) return;
    banner.textContent = text;
    banner.className = 'px-gutter-md py-gutter-sm rounded text-body-md border ' + (
      isError
        ? 'bg-light-error-container text-light-on-error-container border-bright-red'
        : 'bg-light-success-container text-light-on-success-container border-vivid-green'
    );
    banner.classList.remove('hidden');
  }

  async function postReminder(url, btn, loadingLabel) {
    const originalHtml = btn.innerHTML;
    btn.disabled = true;
    btn.classList.add('opacity-70', 'cursor-wait');
    btn.textContent = loadingLabel;

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'X-CSRFToken': getCsrfToken(),
          'Accept': 'application/json',
        },
      });
      const data = await response.json();
      if (data.ok) {
        showBanner(data.message || 'Email sent successfully.', false);
      } else {
        const detail = data.error || (data.errors && data.errors.join(' | ')) || data.message || 'Failed to send email.';
        showBanner(detail, true);
      }
    } catch (err) {
      showBanner('Network error while contacting the notification API.', true);
    } finally {
      btn.disabled = false;
      btn.classList.remove('opacity-70', 'cursor-wait');
      btn.innerHTML = originalHtml;
      if (window.lucide) lucide.createIcons();
    }
  }

  document.querySelectorAll('.js-remind-single').forEach(function (btn) {
    btn.addEventListener('click', function () {
      postReminder(btn.dataset.url, btn, 'Sending...');
    });
  });

  const remindAllBtn = document.getElementById('js-remind-all');
  if (remindAllBtn) {
    remindAllBtn.addEventListener('click', function () {
      if (!confirm('Send monthly rent reminder emails to all UNPAID active tenants? Paid tenants will be skipped automatically.')) {
        return;
      }
      postReminder(remindAllBtn.dataset.url, remindAllBtn, 'Sending all...');
    });
  }
})();
