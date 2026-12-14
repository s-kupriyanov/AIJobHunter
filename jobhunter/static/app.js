const $ = (selector) => document.querySelector(selector);
const list = $('#job-list');
const notice = $('#notice');

function escapeHtml(value = '') {
  return String(value).replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
}

function splitList(value) {
  return value.split(',').map((item) => item.trim()).filter(Boolean);
}

function showNotice(message, isError = false) {
  notice.textContent = message;
  notice.className = `notice${isError ? ' error' : ''}`;
  window.setTimeout(() => notice.classList.add('hidden'), 5000);
}

async function request(url, options = {}) {
  const response = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...options });
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || 'The request failed.');
  return value;
}

async function loadProfile() {
  const profile = await request('/api/profile');
  for (const field of ['target_roles', 'keywords', 'must_have', 'excluded', 'locations']) {
    $(`[name="${field}"]`).value = profile[field].join(', ');
  }
  $('[name="min_salary"]').value = profile.min_salary || '';
}

function renderJobs(jobs) {
  $('#job-count').textContent = jobs.length;
  if (!jobs.length) {
    list.innerHTML = `<div class="empty-state"><div class="empty-icon">⌕</div><h3>Your next role starts here</h3><p>No opportunities here yet. Save your profile, then refresh the RemoteOK feed to bring in new roles.</p><button class="button button-secondary" data-scroll-profile="true">Set up my profile <span>→</span></button></div>`;
    return;
  }
  list.innerHTML = jobs.map((job) => {
    const description = (job.description || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 260);
    const statusText = { new: 'New', saved: 'Saved', applied: 'Applied' }[job.status] || job.status;
    const salary = job.salary_min || job.salary_max ? `$${Number(job.salary_min || job.salary_max).toLocaleString()}${job.salary_max && job.salary_min ? ` – $${Number(job.salary_max).toLocaleString()}` : '+'}` : 'Salary not listed';
    return `<article class="job-card">
      <div class="job-head"><div><h3 class="job-title">${escapeHtml(job.title)}</h3><div class="company">${escapeHtml(job.company || 'Company not listed')} · ${escapeHtml(job.source)}</div></div><div class="score-wrap"><div class="score-ring">${job.score}%</div><span class="score-caption">MATCH</span></div></div>
      <div class="job-meta"><span>⌖ ${escapeHtml(job.location || 'Location not listed')}</span><span>＄ ${salary}</span><span>◷ ${escapeHtml((job.posted_at || '').slice(0, 10) || 'Date not listed')}</span></div>
      ${description ? `<p class="job-description">${escapeHtml(description)}${job.description.length > 260 ? '…' : ''}</p>` : ''}
      <div class="reasons">${job.reasons.map((reason) => `<span class="reason${reason.impact === 'blocked' ? ' blocked' : ''}">${escapeHtml(reason.label)}</span>`).join('')}</div>
      <div class="job-actions"><span class="status-label">${escapeHtml(statusText)}</span>${job.status !== 'saved' ? `<button data-status="saved" data-id="${escapeHtml(job.id)}">♡ Save</button>` : ''}${job.status !== 'applied' ? `<button data-status="applied" data-id="${escapeHtml(job.id)}">✓ Mark applied</button>` : ''}<button data-status="dismissed" data-id="${escapeHtml(job.id)}">Dismiss</button><a href="${escapeHtml(job.url)}" target="_blank" rel="noopener noreferrer">View listing ↗</a></div>
    </article>`;
  }).join('');
}

async function loadJobs() {
  const status = $('#status-filter').value;
  const result = await request(`/api/jobs${status ? `?status=${encodeURIComponent(status)}` : ''}`);
  renderJobs(result.jobs);
}

$('#profile-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const body = Object.fromEntries(['target_roles', 'keywords', 'must_have', 'excluded', 'locations'].map((key) => [key, splitList(form.get(key) || '')]));
  body.min_salary = Number(form.get('min_salary') || 0);
  try {
    await request('/api/profile', { method: 'PUT', body: JSON.stringify(body) });
    await loadJobs();
    showNotice('Profile saved. Your matches are ranked using the updated preferences.');
  } catch (error) { showNotice(error.message, true); }
});

$('#refresh-button').addEventListener('click', async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  button.innerHTML = '<span>↻</span> Loading feed…';
  try {
    const result = await request('/api/jobs/refresh', { method: 'POST' });
    await loadJobs();
    $('#feed-note').textContent = `${result.imported} roles refreshed from RemoteOK. Matching is based on your saved profile.`;
    showNotice(`Feed refreshed. ${result.imported} opportunities imported.`);
  } catch (error) { showNotice(error.message, true); }
  finally { button.disabled = false; button.innerHTML = '<span>↻</span> Refresh jobs'; }
});

$('#status-filter').addEventListener('change', () => loadJobs().catch((error) => showNotice(error.message, true)));
list.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-status]');
  if (button) {
    try {
      await request(`/api/jobs/${encodeURIComponent(button.dataset.id)}/status`, { method: 'POST', body: JSON.stringify({ status: button.dataset.status }) });
      await loadJobs();
    } catch (error) { showNotice(error.message, true); }
  }
  if (event.target.closest('[data-scroll-profile]')) $('#profile').scrollIntoView({ behavior: 'smooth' });
});

Promise.all([loadProfile(), loadJobs()]).catch((error) => showNotice(error.message, true));
