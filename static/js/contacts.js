(function () {
  const tbody = document.getElementById('inquiries-tbody');
  if (!tbody) return;

  const metricTotal = document.getElementById('metric-total');
  const metricNew = document.getElementById('metric-new');
  const metricAssigned = document.getElementById('metric-assigned');
  const metricResolved = document.getElementById('metric-resolved');
  const recordCount = document.getElementById('inquiries-count');
  const apiUrl = tbody.dataset.apiUrl;
  const csrfToken = tbody.dataset.csrfToken;

  function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str || '';
    return div.innerHTML;
  }

  function renderInquiries(data) {
    if (metricTotal) metricTotal.textContent = data.metrics.total;
    if (metricNew) metricNew.textContent = data.metrics.new;
    if (metricAssigned) metricAssigned.textContent = data.metrics.assigned;
    if (metricResolved) metricResolved.textContent = data.metrics.resolved;
    if (recordCount) recordCount.textContent = `${data.metrics.total} records`;

    if (!data.inquiries.length) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" class="px-gutter-lg py-gutter-xl text-center text-body-md text-light-on-surface-variant">
            No inquiries found in the database yet.
          </td>
        </tr>`;
      return;
    }

    tbody.innerHTML = data.inquiries.map((inq) => {
      const contact = escapeHtml(inq.phone || inq.email || '—');
      const property = inq.property
        ? escapeHtml(inq.property)
        : '<span class="text-light-on-surface-variant font-normal">General</span>';

      return `
        <tr class="hover:bg-light-surface-dim">
          <td class="px-gutter-lg py-gutter-md">
            <p class="font-title text-title-md font-bold text-light-on-surface">${escapeHtml(inq.full_name)}</p>
            <p class="font-label text-label-sm text-light-on-surface-variant">${contact}</p>
          </td>
          <td class="px-gutter-lg py-gutter-md text-body-md text-forest-green font-bold">${property}</td>
          <td class="px-gutter-lg py-gutter-md text-body-md text-light-on-surface-variant max-w-md">${escapeHtml(inq.message)}</td>
          <td class="px-gutter-lg py-gutter-md">
            <form method="post" action="/dashboard/admin/inquiries/${inq.id}/status/">
              <input type="hidden" name="csrfmiddlewaretoken" value="${csrfToken}">
              <select name="status" onchange="this.form.submit()" class="rounded border border-light-outline-variant bg-light-surface px-gutter-sm py-1 text-label-sm font-bold focus:border-forest-green">
                <option value="New" ${inq.status === 'New' ? 'selected' : ''}>New</option>
                <option value="Assigned" ${inq.status === 'Assigned' ? 'selected' : ''}>Assigned</option>
                <option value="Resolved" ${inq.status === 'Resolved' ? 'selected' : ''}>Resolved</option>
              </select>
            </form>
          </td>
          <td class="px-gutter-lg py-gutter-md">
            <form method="post" action="/dashboard/admin/inquiries/${inq.id}/delete/" onsubmit="return confirm('Delete inquiry from ${escapeHtml(inq.full_name)}?');">
              <input type="hidden" name="csrfmiddlewaretoken" value="${csrfToken}">
              <button type="submit" class="font-label text-label-sm font-bold text-bright-red hover:underline">Delete</button>
            </form>
          </td>
        </tr>`;
    }).join('');
  }

  async function loadInquiries() {
    try {
      const res = await fetch(apiUrl, { headers: { 'Accept': 'application/json' } });
      if (!res.ok) throw new Error('Failed to load inquiries');
      const data = await res.json();
      renderInquiries(data);
    } catch (err) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" class="px-gutter-lg py-gutter-xl text-center text-body-md text-bright-red">
            Unable to load inquiries from the server.
          </td>
        </tr>`;
    }
  }

  loadInquiries();
})();
