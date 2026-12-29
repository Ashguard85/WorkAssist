'use strict';
let resources = [],
  resourceEditId = null;
async function loadResources() {
  resources = await api('/resources');
}
function catalogPage() {
  const item = resources.find((r) => r.id === resourceEditId),
    editable = user.role === 'editor';
  const groupLabel = (id) =>
    groupName(user.groups.find((g) => g.id === id) || { department: '', name: 'Unbekannt' });
  show(
    `<div class="intro"><div><div class="eyebrow">WorkAssist Studio</div><h1>Material und Werkzeuge</h1><p>Stammdaten wiederverwenden, ohne freigegebene Anleitungen nachträglich zu verändern.</p></div>${btn('Arbeitsanleitungen', 'home')}</div><div class="two admin-table-layout"><section class="panel tablewrap"><table><thead><tr><th>Bezeichnung</th><th>Arbeitsgruppe</th><th>Status</th>${editable ? '<th>Aktion</th>' : ''}</tr></thead><tbody>${resources.map((r) => `<tr><td><strong>${esc(r.name)}</strong><br>${r.kind === 'material' ? 'Material' : 'Werkzeug'} · ${esc(r.reference)} ${esc(r.unit)}</td><td>${esc(groupLabel(r.group_id))}</td><td>${r.active ? 'Aktiv' : 'Archiviert'}</td>${editable ? `<td>${btn('Bearbeiten', 'resourceedit', '', r.id)}</td>` : ''}</tr>`).join('') || '<tr><td colspan="4">Noch keine Einträge.</td></tr>'}</tbody></table></section>${
      editable && user.groups.length
        ? `<section class="panel"><h2>${item ? 'Eintrag bearbeiten' : 'Neuer Eintrag'}</h2><form id="resourceform">${item ? `<p>Arbeitsgruppe: ${esc(groupLabel(item.group_id))}</p>` : groupSelect('group_id', user.groups[0].id, user.groups)}<label class="field">Typ<select name="kind">${opts(
            [
              ['material', 'Material'],
              ['tool', 'Werkzeug'],
            ],
            item?.kind || 'material',
          )}</select></label>${field('Bezeichnung', 'name', item?.name || '')}<label class="field">Einheit (optional)<input name="unit" maxlength="40" value="${esc(item?.unit || '')}"></label><label class="field">Interne Nummer (optional)<input name="reference" maxlength="80" value="${esc(item?.reference || '')}"></label><label><input type="checkbox" name="active" ${item?.active !== false ? 'checked' : ''}> Aktiv</label><div class="actions">${item ? btn('Abbrechen', 'resourcecancel') : ''}<button class="primary" type="submit">Speichern</button></div></form></section>`
        : ''
    }</div>`,
  );
}
function resourcePicker(doc) {
  const available = resources.filter((r) => r.active && r.group_id === doc.group_id);
  if (!available.length)
    return '<p class="subtle">Keine aktiven Stammdaten in dieser Arbeitsgruppe. Freitext bleibt möglich.</p>';
  return `<div class="resource-picker"><label class="field">Aus Material- und Werkzeugstamm übernehmen<select id="resourcechoice">${opts(
    available.map((r) => [r.id, `${r.kind === 'material' ? 'Material' : 'Werkzeug'}: ${r.name}`]),
    available[0].id,
  )}</select></label><label class="field">Menge (optional)<input id="resourcequantity" type="text" inputmode="decimal" maxlength="20" placeholder="z. B. 4"></label>${btn('In Liste übernehmen', 'resourceattach')}<p class="subtle">Die Bezeichnung wird als Kopie in diese Revision übernommen.</p></div>`;
}
async function resourceAction(action, id) {
  if (action === 'resourcecatalog') {
    if (dirty && !confirm('Ungespeicherte Änderungen verwerfen?')) return;
    await loadResources();
    dirty = false;
    doc = null;
    resourceEditId = null;
    page = 'resources';
    render();
    return;
  }
  if (action === 'resourceedit' || action === 'resourcecancel') {
    resourceEditId = action === 'resourceedit' ? id : null;
    render();
    return;
  }
  if (action === 'resourceattach') {
    const r = resources.find(
      (x) => x.id === $('#resourcechoice')?.value && x.active && x.group_id === doc?.group_id,
    );
    if (!r) throw Error('Bitte einen Eintrag auswählen.');
    const quantity = $('#resourcequantity')?.value.trim() || '';
    if (quantity && !/^\d+(?:[.,]\d+)?$/.test(quantity))
      throw Error('Bitte eine gültige Menge eingeben.');
    capture();
    if (doc.content.materials.length >= 100) throw Error('Maximal 100 Einträge pro Anleitung.');
    doc.content.materials.push(
      `${quantity ? quantity + ' ' : ''}${quantity && r.unit ? r.unit + ' ' : ''}${r.name}${r.reference ? ' (' + r.reference + ')' : ''}`,
    );
    dirty = true;
    render();
    message('In Material- und Werkzeugliste übernommen.');
    return;
  }
}
async function submitResource(form, data) {
  data.active = !!form.querySelector('[name=active]').checked;
  await api(
    '/resources' + (resourceEditId ? '/' + resourceEditId : ''),
    resourceEditId ? 'PATCH' : 'POST',
    data,
  );
  resourceEditId = null;
  await loadResources();
  render();
  message('Stammdaten gespeichert.');
}
