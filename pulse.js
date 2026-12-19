// Market Pulse: LVPC BuildLV monthly figures (public data, read through the public `market_pulse` view).
// Compares the latest year to date with the same months of the year before.
window.loadPulse = async function (sb) {
  const { data, error } = await sb.from('market_pulse').select('*').order('month', { ascending: true });
  if (error || !data || !data.length) return null;
  const rows = data.map(r => ({ ...r, y: +r.month.slice(0, 4), m: +r.month.slice(5, 7) }));
  const year = Math.max(...rows.map(r => r.y));
  const cur = rows.filter(r => r.y === year);
  const months = cur.map(r => r.m);
  const prev = rows.filter(r => r.y === year - 1 && months.includes(r.m));
  const sum = (list, k) => list.reduce((t, r) => t + (Number(r[k]) || 0), 0);
  const pct = k => (prev.length === cur.length && sum(prev, k) > 0) ? Math.round((sum(cur, k) / sum(prev, k) - 1) * 100) : null;
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const latest = cur[cur.length - 1];
  return {
    year, latest, months,
    range: MON[Math.min(...months) - 1] + (months.length > 1 ? '–' + MON[Math.max(...months) - 1] : '') + ' ' + year,
    sqft: sum(cur, 'nonres_sqft_total'), sqftPct: pct('nonres_sqft_total'),
    industrial: sum(cur, 'industrial_sqft'),
    units: sum(cur, 'units_total'), unitsPct: pct('units_total'),
    plans: sum(cur, 'plans'), plansPct: pct('plans'),
    series: months.map(m => ({ m: MON[m - 1],
      cur: Number((cur.find(r => r.m === m) || {}).nonres_sqft_total) || 0,
      prev: Number((prev.find(r => r.m === m) || {}).nonres_sqft_total) || 0 })),
    hasPrev: prev.length > 0,
  };
};

window.pulseFmt = {
  sqft(n) { return n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? Math.round(n / 1e3) + 'K' : String(n); },
  pct(p) { return p == null ? '' : (p >= 0 ? '+' : '−') + Math.abs(p) + '%'; },
  arrow(p) { return p == null ? '' : (p >= 0 ? '▲ ' : '▼ ') + Math.abs(p) + '%'; },
};

// Bar chart: this year (navy) against the same month last year (gray), million sq ft per month.
window.pulseChart = function (P, w, h, opts) {
  opts = opts || {};
  const pad = opts.axis ? 28 : 0, base = h - pad, n = P.series.length;
  const max = Math.max(1, ...P.series.map(s => Math.max(s.cur, s.prev)));
  const slot = w / n, bw = opts.axis ? Math.min(22, slot / 3) : Math.min(14, slot * 0.7);
  let out = opts.axis ? `<line x1="0" x2="${w}" y1="${base}" y2="${base}" stroke="#d9dde3"/>` : '';
  P.series.forEach((s, i) => {
    const x = i * slot + (slot - (opts.axis ? bw * 2 + 4 : bw)) / 2;
    const hh = v => Math.max(0.5, (v / max) * (base - 4));
    if (opts.axis && P.hasPrev) out += `<rect x="${x}" y="${base - hh(s.prev)}" width="${bw}" height="${hh(s.prev)}" rx="2" fill="#cfd6df"><title>${s.m} ${P.year - 1}: ${pulseFmt.sqft(s.prev)} sq ft</title></rect>`;
    const cx = opts.axis ? x + bw + 4 : x;
    out += `<rect x="${cx}" y="${base - hh(s.cur)}" width="${bw}" height="${hh(s.cur)}" rx="1.5" fill="#1F3A5F"><title>${s.m} ${P.year}: ${pulseFmt.sqft(s.cur)} sq ft</title></rect>`;
    if (opts.axis) out += `<text class="ax" x="${i * slot + slot / 2}" y="${h - 8}" text-anchor="middle">${s.m}</text>`;
  });
  return `<svg viewBox="0 0 ${w} ${h}" class="${opts.cls || ''}" role="img" aria-label="Monthly non-residential square feet proposed">${out}</svg>`;
};

// ---- Market Pulse from ZoningTrack's own projects (statewide, or one county for members) ----
// Last 12 months of development projects proposed, by type. Square feet and units only where the filing listed them.
window.loadProjectPulse = async function (sb, county) {
  // county: 'all', one county name, or a list of counties (their totals are added together)
  const list = Array.isArray(county) ? county : county && county !== 'all' ? [county] : [];
  const one = list.length > 0;
  const q = one ? sb.from('project_pulse_county').select('*').overlaps('counties', list) : sb.from('project_pulse_state').select('*');
  const { data, error } = await q;
  if (error || !data || !data.length) return null;
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const now = new Date(), months = [];
  for (let i = 11; i >= 0; i--) { const d = new Date(now.getFullYear(), now.getMonth() - i, 1); months.push(d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0')); }
  const sum = (rows, k) => rows.reduce((t, r) => t + (Number(r[k]) || 0), 0);
  const groups = {};
  data.forEach(r => { const g = groups[r.grp] = groups[r.grp] || { grp: r.grp, projects: 0, sqft: 0, sqft_n: 0, units: 0, units_n: 0 };
    ['projects', 'sqft', 'sqft_n', 'units', 'units_n'].forEach(k => g[k] += Number(r[k]) || 0); });
  const g = k => groups[k] || { projects: 0, sqft: 0, sqft_n: 0, units: 0, units_n: 0 };
  const first = months[0], last = months[11];
  const label = m => MON[+m.slice(5, 7) - 1];
  return {
    county: one ? list.join(', ') : null,
    total: sum(data, 'projects'),
    range: label(first) + ' ' + first.slice(0, 4) + '–' + label(last) + ' ' + last.slice(0, 4),
    groups: Object.values(groups).sort((a, b) => b.projects - a.projects),
    industrial: g('Industrial & warehouse'), retail: g('Retail, restaurant & hotel'), housing: g('Housing'), mixed: g('Mixed use'), office: g('Office & medical'),
    units: g('Housing').units + g('Mixed use').units, unitsN: g('Housing').units_n + g('Mixed use').units_n,
    nonres: data.filter(r => r.grp !== 'Housing').reduce((t, r) => t + (Number(r.sqft) || 0), 0),
    nonresN: data.filter(r => r.grp !== 'Housing').reduce((t, r) => t + (Number(r.sqft_n) || 0), 0),
    series: months.map((m, i) => ({ m: label(m), n: sum(data.filter(r => String(r.month).slice(0, 7) === m), 'projects'), partial: i === 11 })),
  };
};

// Bar chart: development projects proposed per month; the current month (still in progress) is lighter.
window.projectPulseChart = function (P, w, h, opts) {
  opts = opts || {};
  const pad = opts.axis ? 28 : 0, base = h - pad, n = P.series.length;
  const max = Math.max(1, ...P.series.map(s => s.n));
  const slot = w / n, bw = opts.axis ? Math.min(26, slot * 0.6) : Math.min(12, slot * 0.7);
  let out = opts.axis ? `<line x1="0" x2="${w}" y1="${base}" y2="${base}" stroke="#d9dde3"/>` : '';
  P.series.forEach((s, i) => {
    const hh = Math.max(0.5, (s.n / max) * (base - 4)), x = i * slot + (slot - bw) / 2;
    out += `<rect x="${x}" y="${base - hh}" width="${bw}" height="${hh}" rx="2" fill="${s.partial ? '#9fb0c6' : '#1F3A5F'}"><title>${s.m}${s.partial ? ' (so far)' : ''}: ${s.n.toLocaleString('en-US')} projects</title></rect>`;
    if (opts.axis) out += `<text class="ax" x="${i * slot + slot / 2}" y="${h - 8}" text-anchor="middle">${s.m}</text>`;
  });
  return `<svg viewBox="0 0 ${w} ${h}" class="${opts.cls || ''}" role="img" aria-label="Development projects proposed per month">${out}</svg>`;
};
