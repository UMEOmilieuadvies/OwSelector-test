'use strict';

(() => {
  const config = globalThis.OWZ_CONFIG || {};
  const key = String(config.storage?.regulationUpdatesSeenKey || '');
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  }[character]));
  const formatDate = value => /^\d{4}-\d{2}-\d{2}$/.test(String(value || ''))
    ? String(value).split('-').reverse().join('-')
    : String(value || 'onbekend');

  async function load() {
    const dialog = document.getElementById('regulationUpdateModal');
    const container = document.getElementById('regulationUpdateChanges');
    if (!dialog || !container || !key) return;
    try {
      const response = await fetch('data/regulation_publication_history.json', {cache:'no-store'});
      if (!response.ok) return;
      const history = await response.json();
      const known = new Set(JSON.parse(localStorage.getItem(key) || '[]'));
      const items = (history.new_entries || []).filter(item => item?.id && !known.has(item.id));
      if (!items.length) return;
      container.innerHTML = `<h3>Officiële wijzigingen</h3><ul>${items.map(item => `<li><strong>${escapeHtml(item.regulation_name)}</strong> — ${escapeHtml(item.summary)}<br><small>Bekendgemaakt: ${escapeHtml(formatDate(item.published_date))} · In werking: ${escapeHtml(formatDate(item.effective_date))}</small></li>`).join('')}</ul>`;
      dialog.addEventListener('close', () => {
        if (dialog.returnValue === 'ok') localStorage.setItem(key, JSON.stringify([...known, ...items.map(item => item.id)]));
      }, {once:true});
      dialog.showModal();
    } catch (_) {
      // Een tijdelijke bronstoring mag de zoeker niet blokkeren.
    }
  }

  load();
})();
