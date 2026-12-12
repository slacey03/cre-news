// Watchlist helpers shared by the dashboard, My Watchlist and Property Watch (members only).
// Stars, notes and watched areas are private to each member: the database only returns the signed-in member's own rows.
const ZTW = {
  stars: new Map(),      // project id -> { pipeline_id, note, created_at, name, municipality }
  ready: false,
  async load(sb) {
    const { data, error } = await sb.from('watch_stars').select('pipeline_id,note,created_at,name,municipality');
    if (!error) { this.stars = new Map((data || []).map(r => [String(r.pipeline_id), r])); this.ready = true; }
    return !error;
  },
  has(id) { return this.stars.has(String(id)); },
  async star(sb, r) {
    const id = String(r.id);
    if (this.has(id)) return true;
    const row = { pipeline_id: id, name: r.name || null, municipality: r.municipality || null };
    const { error } = await sb.from('watch_stars').insert(row);
    if (error && !/duplicate/i.test(error.message || '')) { alert('Could not star this project. Please try again.'); return false; }
    this.stars.set(id, { ...row, note: null, created_at: new Date().toISOString() });
    return true;
  },
  async unstar(sb, id) {
    id = String(id);
    const note = (this.stars.get(id) || {}).note;
    if (note && !confirm('Remove this project from your watchlist? Your note on it will be deleted too.')) return false;
    const { error } = await sb.from('watch_stars').delete().eq('pipeline_id', id);
    if (error) { alert('Could not remove the star. Please try again.'); return false; }
    this.stars.delete(id);
    return true;
  },
  async toggle(sb, r) { return this.has(r.id) ? (await this.unstar(sb, r.id), false) : await this.star(sb, r); },
  async saveNote(sb, r, note) {     // writing a note stars the project
    if (!this.has(r.id) && !(await this.star(sb, r))) return false;
    const { error } = await sb.from('watch_stars').update({ note: note.slice(0, 4000) || null }).eq('pipeline_id', String(r.id));
    if (error) return false;
    this.stars.get(String(r.id)).note = note || null;
    return true;
  },
  icon(on) {
    return `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.8l2.8 5.9 6.4.8-4.7 4.4 1.2 6.4L12 17.1l-5.7 3.2 1.2-6.4L2.8 9.5l6.4-.8z" ${on ? 'fill="#E0A21B" stroke="#B07A08"' : 'fill="none" stroke="#7A828C"'} stroke-width="1.6" stroke-linejoin="round"/></svg>`;
  },
  // ---- shapes: {type:'polygon', points:[[lat,lon],...]} or {type:'circle', center:[lat,lon], miles} ----
  miles(a, b) {
    const R = 3958.8, toR = x => x * Math.PI / 180;
    const dLa = toR(b[0] - a[0]), dLo = toR(b[1] - a[1]);
    const h = Math.sin(dLa / 2) ** 2 + Math.cos(toR(a[0])) * Math.cos(toR(b[0])) * Math.sin(dLo / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  },
  inside(shape, lat, lon) {
    if (!shape) return false;
    if (shape.type === 'circle') return this.miles(shape.center, [lat, lon]) <= shape.miles;
    const p = shape.points || []; let hit = false;
    for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
      const [yi, xi] = p[i], [yj, xj] = p[j];
      if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / ((yj - yi) || 1e-12) + xi) hit = !hit;
    }
    return hit;
  },
};

// The members' project list as one private compressed file (tools/list_snapshot.py): one download instead of dozens of
// database requests. Returns null if it can't be read (not a member, file missing, old browser); callers fall back.
let _ztSnap = null;     // one download per page visit, shared by everything that asks for it
function ztSnapshot(sb) {
  if (!_ztSnap) _ztSnap = (async () => {
    try {
      const { data, error } = await sb.storage.from('members').download('pipeline.json.gz');
      if (error || !data) return null;
      let text;
      try { text = await new Response(data.stream().pipeThrough(new DecompressionStream('gzip'))).text(); }
      catch (e) { text = await data.text(); }          // already decompressed on the way in
      const rows = JSON.parse(text);
      return Array.isArray(rows) && rows.length ? rows : null;
    } catch (e) { return null; }
  })().then(rows => { if (!rows) _ztSnap = null; return rows; });   // a failed try can be retried
  return _ztSnap;
}

// Loads every project the member can see (the database returns at most 1,000 rows per request).
async function ztLoadProjects(sb, cols, filter) {
  const PAGE = 1000, WAVE = 6; let rows = [];
  const page = from => { let q = sb.from('pipeline').select(cols); if (filter) q = filter(q); return q.order('id').range(from, from + PAGE - 1); };
  for (let start = 0; ; start += PAGE * WAVE) {
    const res = await Promise.all(Array.from({ length: WAVE }, (_, i) => page(start + i * PAGE)));
    let done = false;
    for (const r of res) {
      if (r.error) throw r.error;
      rows = rows.concat(r.data || []);
      if (!r.data || r.data.length < PAGE) { done = true; break; }
    }
    if (done) return rows;
  }
}

// The satellite map used across the site (same tiles and Satellite / Map switch as the dashboard).
function ztMap(el, opts) {
  const map = L.map(el, Object.assign({ scrollWheelZoom: true }, opts || {})).setView([40.65, -75.43], 10);
  const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
  const tile = (path, o) => L.tileLayer(ESRI + path + '/MapServer/tile/{z}/{y}/{x}', o);
  map.createPane('labels'); map.getPane('labels').style.zIndex = 450; map.getPane('labels').style.pointerEvents = 'none';
  const satellite = L.layerGroup([
    tile('World_Imagery', { attribution: 'Imagery &copy; Esri, Maxar, Earthstar Geographics', maxZoom: 19 }),
    tile('Reference/World_Transportation', { pane: 'labels', maxZoom: 19, opacity: .8 }),
    tile('Reference/World_Boundaries_and_Places', { pane: 'labels', maxZoom: 19 })]);
  const streets = L.layerGroup([
    tile('Canvas/World_Light_Gray_Base', { attribution: 'Tiles &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors', maxZoom: 16 }),
    tile('Canvas/World_Light_Gray_Reference', { pane: 'labels', maxZoom: 16 })]);
  satellite.addTo(map);
  L.control.layers({ 'Satellite': satellite, 'Map': streets }, null, { position: 'topright', collapsed: window.innerWidth < 700 }).addTo(map);
  return map;
}
