// Site menu: My Watchlist, Property Watch and NewsTracker sit behind one three-line (☰) button in the top-right corner.
// Shared by every page; each page keeps its own Dashboard / About / Log in / Sign up links.
(function () {
  const ITEMS = [
    ['/watchlist', 'My Watchlist', 'Starred projects, notes and alerts'],
    ['/property-watch', 'Property Watch', 'Draw an area and see every project in it'],
    ['/newstracker', 'NewsTracker', 'Development news, by town'],
  ];
  // Signed in (the sign-in library keeps its session here): show Manage account and Log out instead of Sign up / Log in
  const SIGNED_IN = (() => { try { return !!localStorage.getItem('sb-jrlircehkzivwkcauzdt-auth-token'); } catch (e) { return false; } })();
  if (SIGNED_IN) ITEMS.push(['/account', 'Manage account', 'Plan, billing, emails and password'],
                            ['/feedback', 'Give feedback', 'Tell us what to fix, add or improve']);
  function build() {
    const nav = document.querySelector('.brand-nav');
    if (!nav || nav.querySelector('.zt-more')) return;
    if (SIGNED_IN) {
      const up = nav.querySelector('a.nav-signup');
      if (up) { up.textContent = 'Account'; up.href = '/account'; up.classList.add('nav-account'); }
      const lin = nav.querySelector('#nav-login');
      if (lin && /log in/i.test(lin.textContent)) {
        lin.textContent = 'Log out';
        lin.onclick = e => { e.preventDefault(); try { localStorage.removeItem('sb-jrlircehkzivwkcauzdt-auth-token'); } catch (x) {} location.href = '/'; };
      }
    }
    const path = location.pathname.replace(/\.html$/, '').replace(/\/$/, '') || '/';
    // Pricing in the top bar on every page, after About (added Dec 30, 2026 for launch)
    if (!nav.querySelector('a[href="/pricing"]')) {
      const pr = document.createElement('a'); pr.href = '/pricing'; pr.textContent = 'Pricing';
      if (path === '/pricing') pr.classList.add('active');
      const about = nav.querySelector('a[href="/about"]');
      about ? about.after(pr) : nav.insertBefore(pr, nav.querySelector('#nav-login') || null);
    }
    const tidy = () => nav.querySelectorAll('a').forEach(a => {
      if (!a.closest('.zt-more') && !a.classList.contains('nav-account') && ITEMS.some(([h]) => a.getAttribute('href') === h)) a.remove();
    });
    tidy();
    new MutationObserver(tidy).observe(nav, { childList: true });   // pages that add these links later
    const here = ITEMS.some(([h]) => h === path);
    const css = document.createElement('style');
    css.textContent = `
      .zt-more { position: relative; display: inline-flex; flex: 0 0 auto; align-self: center; margin-left: 22px; font-family: 'DM Mono', monospace; }
      @media (min-width: 769px) { .brand-nav { margin-left: auto; } }
      @media (max-width: 768px) { .zt-more { position: absolute; top: 14px; right: 0; margin: 0; } .zt-more > button { padding: 9px; } }
      .zt-more > button { display: inline-flex; align-items: center; gap: 7px; font: inherit; letter-spacing: inherit; text-transform: inherit;
        color: inherit; background: none; border: 1px solid transparent; border-radius: 4px; padding: 6px 8px; margin: 0; cursor: pointer; }
      .zt-more > button:hover, .zt-more > button[aria-expanded="true"] { border-color: #E1E5EB; background: #F3F5F8; color: #111417; }
      .zt-more > button.here { color: #237449; }
      .zt-more svg { width: 18px; height: 18px; display: block; }
      .zt-menu { position: fixed; z-index: 2000; min-width: 270px; background: #fff; border: 1px solid #E1E5EB; border-radius: 10px;
        box-shadow: 0 12px 32px rgba(17,20,23,.14); padding: 6px; display: none; text-transform: none; letter-spacing: 0; }
      .zt-menu.open { display: block; }
      .zt-menu a { display: block; padding: 11px 14px; border-radius: 7px; text-decoration: none; border: 0 !important; color: #111417 !important; }
      .zt-menu a:hover, .zt-menu a:focus { background: #F3F5F8; outline: none; }
      .zt-menu a.on { background: #EEF6F1; }
      .zt-menu b { display: block; font: 700 15px 'DM Sans', sans-serif; color: #111417; }
      .zt-menu a.on b { color: #237449; }
      .zt-menu span { display: block; font: 13px 'DM Sans', sans-serif; color: #646B74; margin-top: 2px; }`;
    document.head.appendChild(css);
    const wrap = document.createElement('div');
    wrap.className = 'zt-more';
    wrap.innerHTML = `<button type="button" class="${here ? 'here' : ''}" aria-haspopup="true" aria-expanded="false" aria-controls="zt-menu"
        aria-label="Menu" title="Menu">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>`;
    const menu = document.createElement('div');
    menu.className = 'zt-menu'; menu.id = 'zt-menu'; menu.setAttribute('role', 'menu');
    menu.innerHTML = ITEMS.map(([h, t, d]) => `<a role="menuitem" href="${h}" class="${h === path ? 'on' : ''}"><b>${t}</b><span>${d}</span></a>`).join('');
    document.body.appendChild(menu);
    nav.after(wrap);
    if (getComputedStyle(nav.parentElement).position === 'static') nav.parentElement.style.position = 'relative';   // right after the menu links: the top-right corner (on phones, the logo row)
    const btn = wrap.querySelector('button');
    const place = () => {
      const r = btn.getBoundingClientRect(), w = Math.max(270, menu.offsetWidth);
      menu.style.top = (r.bottom + 8) + 'px';
      menu.style.left = Math.max(8, Math.min(r.right - w, window.innerWidth - w - 8)) + 'px';   // right edges line up
    };
    const open = on => { menu.classList.toggle('open', on); btn.setAttribute('aria-expanded', on); if (on) { place(); menu.querySelector('a').focus({ preventScroll: true }); } };
    btn.addEventListener('click', e => { e.stopPropagation(); open(!menu.classList.contains('open')); });
    document.addEventListener('click', e => { if (!menu.contains(e.target)) open(false); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.classList.contains('open')) { open(false); btn.focus(); } });
    window.addEventListener('resize', () => menu.classList.contains('open') && place());
    window.addEventListener('scroll', () => menu.classList.contains('open') && place(), { passive: true });
  }
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', build) : build();
})();
