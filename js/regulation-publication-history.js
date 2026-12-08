'use strict';

(() => {
  const content = document.getElementById('regulationHistoryContent');
  const regulationOrder = (globalThis.OWZ_CONFIG?.regulations || []).map(regulation => regulation.id);
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char]);
  const formatDate = value => /^\d{4}-\d{2}-\d{2}$/.test(String(value || ''))
    ? String(value).split('-').reverse().join('-')
    : 'onbekend';
  const effectiveStatus = item => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(item.effective_date || ''))) {
      return 'Datum van inwerkingtreding nog niet vastgesteld';
    }
    return item.effective_date > new Date().toISOString().slice(0, 10)
      ? `In werking vanaf ${formatDate(item.effective_date)}`
      : `In werking sinds ${formatDate(item.effective_date)}`;
  };
  const sortNewestFirst = (left, right) => String(right.published_date || '')
    .localeCompare(String(left.published_date || ''))
    || String(right.source || '').localeCompare(String(left.source || ''))
    || String(left.effective_date || '').localeCompare(String(right.effective_date || ''));
  const renderItem = item => `<article class="historyItemCard">
    <h3>${escapeHtml(item.subject)}</h3>
    <p class="historySource">Publicatie: <a href="${escapeHtml(item.source_url)}" target="_blank" rel="noopener">${escapeHtml(item.source)} ↗</a> · ${escapeHtml(formatDate(item.published_date))}<br>${escapeHtml(effectiveStatus(item))}${item.effective_source ? ` · ${escapeHtml(item.effective_source)}` : ''}</p>
  </article>`;
  const renderGroup = ([regulation, entries]) => {
    const sorted = [...entries].sort(sortNewestFirst);
    return `<section class="historyList" data-regulation="${escapeHtml(regulation)}">
      <h2>${escapeHtml(sorted[0].regulation_name)}</h2>
      <p class="historyGroupMeta">Officiële publicaties, nieuwste eerst.</p>
      ${sorted.map(renderItem).join('')}
    </section>`;
  };
  async function loadHistory() {
    try {
      const response = await fetch('data/regulation_publication_history.json', { cache: 'no-store' });
      if (!response.ok) throw new Error('history unavailable');
      const data = await response.json();
      const groups = Object.entries(data.entries || {})
        .filter(([, entries]) => Array.isArray(entries) && entries.length)
        .sort(([left], [right]) => {
          const leftIndex = regulationOrder.indexOf(left);
          const rightIndex = regulationOrder.indexOf(right);
          return (leftIndex < 0 ? regulationOrder.length : leftIndex) - (rightIndex < 0 ? regulationOrder.length : rightIndex)
            || left.localeCompare(right);
        });
      content.innerHTML = groups.length
        ? groups.map(renderGroup).join('')
        : '<div class="historyEmpty">Er zijn nog geen officiële publicaties beschikbaar.</div>';
    } catch (_) {
      content.innerHTML = '<div class="historyEmpty">De officiële publicatiehistorie is tijdelijk niet beschikbaar.</div>';
    }
  }
  loadHistory();
})();
