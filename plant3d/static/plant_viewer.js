/* plant_viewer.js – draws window.PLANT (built by plant_model.py) with three.js r147.
   Plant coordinates: x = east, y = north, z = up (metres)  ->  three.js: (x, z, -y)                         */
(function () {
  'use strict';
  const D = window.PLANT, INIT = window.INIT || {};
  const T = THREE;
  const P2V = (x, y, z) => new T.Vector3(x, z, -y);
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

  // ------------------------------------------------------------------ renderer / camera / lights
  const wrap = $('wrap');
  const renderer = new T.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  wrap.appendChild(renderer.domElement);
  const scene = new T.Scene();
  scene.background = new T.Color(0xe6edf3);
  scene.fog = new T.Fog(0xe6edf3, 500, 1300);
  const camera = new T.PerspectiveCamera(40, 1, 1, 3000);
  const controls = new T.OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI * 0.499;
  scene.add(new T.HemisphereLight(0xffffff, 0x8a97a3, 0.85));
  const sun = new T.DirectionalLight(0xffffff, 0.85); sun.position.set(180, 300, 120); scene.add(sun);

  const layers = {};
  ['site', 'grid', 'racks', 'equip', 'pipes', 'devices', 'labels', 'flow', 'guides'].forEach((k) => {
    layers[k] = new T.Group(); layers[k].name = k; scene.add(layers[k]);
  });
  const pickables = [];

  // ------------------------------------------------------------------ small helpers
  const stdMat = (color, o) => new T.MeshStandardMaterial(Object.assign({ color: color, roughness: 0.55, metalness: 0.25 }, o || {}));
  function textSprite(text, o) {
    o = o || {};
    const c = document.createElement('canvas'); c.width = o.w || 256; c.height = o.h || 64;
    const g = c.getContext('2d');
    if (g) {
      g.font = 'bold ' + (o.font || 30) + 'px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle';
      if (o.bg) { g.fillStyle = o.bg; g.fillRect(0, 0, c.width, c.height); }
      g.lineWidth = 6; g.strokeStyle = 'rgba(255,255,255,0.9)'; g.strokeText(text, c.width / 2, c.height / 2);
      g.fillStyle = o.color || '#1f2d3d'; g.fillText(text, c.width / 2, c.height / 2);
    }
    const tex = new T.CanvasTexture(c);
    const sp = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthTest: o.depthTest !== false }));
    const sc = o.scale || 8; sp.scale.set(sc, sc * c.height / c.width, 1);
    return sp;
  }
  function diamondSprite(text) {
    const c = document.createElement('canvas'); c.width = c.height = 96; const g = c.getContext('2d');
    if (g) {
      g.translate(48, 48); g.fillStyle = '#fff'; g.strokeStyle = '#1f2d3d'; g.lineWidth = 5;
      g.beginPath(); g.moveTo(0, -42); g.lineTo(42, 0); g.lineTo(0, 42); g.lineTo(-42, 0); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = '#1f2d3d'; g.font = 'bold ' + (text.length > 2 ? 26 : 34) + 'px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 0, 2);
    }
    const sp = new T.Sprite(new T.SpriteMaterial({ map: new T.CanvasTexture(c), transparent: true }));
    sp.scale.set(4.2, 4.2, 1); return sp;
  }
  function edges(mesh, color) {
    const l = new T.LineSegments(new T.EdgesGeometry(mesh.geometry), new T.LineBasicMaterial({ color: color || 0x44525f }));
    mesh.add(l); return l;
  }
  function between(a, b, rad, mat) {            // cylinder from a to b (three coords), unit radius scaled later
    const dir = new T.Vector3().subVectors(b, a); const len = dir.length();
    const m = new T.Mesh(new T.CylinderGeometry(1, 1, 1, 12), mat);
    m.position.copy(a).addScaledVector(dir, 0.5);
    m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), dir.clone().normalize());
    m.scale.set(rad, len, rad); m.userData.len = len; return m;
  }

  // ------------------------------------------------------------------ site: ground, roads, areas, grid
  (function site() {
    const S = D.site, g = layers.site;
    const plane = (x0, x1, y0, y1, color, h) => {
      const m = new T.Mesh(new T.PlaneGeometry(x1 - x0, y1 - y0), new T.MeshStandardMaterial({ color: color, roughness: 1 }));
      m.rotation.x = -Math.PI / 2; m.position.copy(P2V((x0 + x1) / 2, (y0 + y1) / 2, h)); g.add(m); return m;
    };
    plane(-80, 330, -70, 290, 0xc5cbd0, -0.05);
    plane(S.process_area.x0, S.process_area.x1, S.process_area.y0, S.process_area.y1, 0xd9dde0, 0.0);
    plane(S.storage_area.x0, S.storage_area.x1, S.storage_area.y0, S.storage_area.y1, 0xd9dde0, 0.0);
    plane(S.main_road.x0, S.main_road.x1, S.main_road.y0, S.main_road.y1, 0x5f656b, 0.04);
    plane(S.side_road.x0, S.side_road.x1, S.side_road.y0, S.side_road.y1, 0x5f656b, 0.04);
    const outline = (a) => {
      const pts = [P2V(a.x0, a.y0, 0.1), P2V(a.x1, a.y0, 0.1), P2V(a.x1, a.y1, 0.1), P2V(a.x0, a.y1, 0.1), P2V(a.x0, a.y0, 0.1)];
      g.add(new T.Line(new T.BufferGeometry().setFromPoints(pts), new T.LineBasicMaterial({ color: 0x6b7885 })));
    };
    outline(S.process_area); outline(S.storage_area);
    const lab = textSprite('UNIT 100 – PROCESS AREA', { scale: 40, color: '#5b6b7a' }); lab.position.copy(P2V(40, 4, 0.5)); layers.labels.add(lab);
    const lab2 = textSprite('UNIT 200 – STORAGE AREA', { scale: 40, color: '#5b6b7a' }); lab2.position.copy(P2V(70, 118, 0.5)); layers.labels.add(lab2);
    const lab3 = textSprite('MAIN ROAD', { scale: 24, color: '#e8eaed' }); lab3.position.copy(P2V(230, 103, 0.6)); layers.labels.add(lab3);
    // buildings
    const cr = S.control_room, bm = stdMat(0xb9bec4);
    const crm = new T.Mesh(new T.BoxGeometry(cr.sx, cr.sz, cr.sy), bm); crm.position.copy(P2V(cr.x, cr.y, cr.sz / 2)); edges(crm); g.add(crm);
    const crl = textSprite('Control room', { scale: 18 }); crl.position.copy(P2V(cr.x, cr.y, cr.sz + 2)); layers.labels.add(crl);
    S.truck_bays.forEach((b, i) => {
      const m = new T.Mesh(new T.BoxGeometry(b.sx, b.sz, b.sy), stdMat(0xe1e4e8)); m.position.copy(P2V(b.x, b.y, b.sz / 2)); edges(m); g.add(m);
      const l = textSprite('Bay ' + (4 - i), { scale: 10 }); l.position.copy(P2V(b.x, b.y, 2)); layers.labels.add(l);
    });
    const dk = S.dike, wm = stdMat(0xa8a49a);
    [[dk.x0, dk.y0, dk.x1, dk.y0], [dk.x1, dk.y0, dk.x1, dk.y1], [dk.x1, dk.y1, dk.x0, dk.y1], [dk.x0, dk.y1, dk.x0, dk.y0]].forEach((s) => {
      const a = P2V(s[0], s[1], 0.75), b = P2V(s[2], s[3], 0.75); const m = between(a, b, 0.4, wm); m.scale.x = 0.4; m.scale.z = 0.4; g.add(m);
    });
    // battery limits
    [['NG FEED B.L.', 0, 50, 8], ['SALES GAS B.L.', 180, 15, 1]].forEach((b) => {
      const m = new T.Mesh(new T.ConeGeometry(1.2, 3, 4), stdMat(0xff8c1a)); m.position.copy(P2V(b[1], b[2], b[3] + 0.0)); m.rotation.z = b[0].startsWith('NG') ? -Math.PI / 2 : -Math.PI / 2; m.position.x += (b[0].startsWith('NG') ? -3 : 3); g.add(m);
      const l = textSprite(b[0], { scale: 20, color: '#c25e00' }); l.position.copy(P2V(b[1] + (b[0].startsWith('NG') ? -3 : 6), b[2], b[3] + 4)); layers.labels.add(l);
    });
    // grid + axis numbers
    const pts = [];
    for (let x = -20; x <= 250; x += 10) { pts.push(P2V(x, -10, 0.06), P2V(x, 230, 0.06)); }
    for (let y = -10; y <= 230; y += 10) { pts.push(P2V(-20, y, 0.06), P2V(250, y, 0.06)); }
    layers.grid.add(new T.LineSegments(new T.BufferGeometry().setFromPoints(pts), new T.LineBasicMaterial({ color: 0xb5bec7, transparent: true, opacity: 0.55 })));
    for (let x = 0; x <= 250; x += 50) { const s = textSprite('x=' + x, { scale: 10, color: '#6b7885' }); s.position.copy(P2V(x, -8, 0.5)); layers.grid.add(s); }
    for (let y = 0; y <= 220; y += 50) { const s = textSprite('y=' + y, { scale: 10, color: '#6b7885' }); s.position.copy(P2V(-14, y, 0.5)); layers.grid.add(s); }
    const north = textSprite('N ↑', { scale: 14, color: '#b00020' }); north.position.copy(P2V(-14, 225, 1)); layers.grid.add(north);
    // elevation guide planes (rack tiers)
    [[6, 0x1e88e5, '+6.0 m  liquid tier'], [8, 0xf57c00, '+8.0 m  gas / refrigerant tier']].forEach((t) => {
      const m = new T.Mesh(new T.PlaneGeometry(180, 56), new T.MeshBasicMaterial({ color: t[1], transparent: true, opacity: 0.10, side: T.DoubleSide, depthWrite: false }));
      m.rotation.x = -Math.PI / 2; m.position.copy(P2V(90, 50, t[0])); layers.guides.add(m);
      const l = textSprite(t[2], { scale: 26, color: '#' + t[1].toString(16).padStart(6, '0') }); l.position.copy(P2V(14, 24, t[0] + 0.5)); layers.guides.add(l);
    });
  })();

  // ------------------------------------------------------------------ pipe racks (steel structure)
  (function racks() {
    const g = layers.racks, m = stdMat(0x7b8896, { metalness: 0.4 });
    Object.keys(D.racks).forEach((k) => {
      const r = D.racks[k], top = Math.max.apply(null, r.tiers), w = r.width;
      const P = (a, o, z) => (r.axis === 'x' ? P2V(a, r.c + o, z) : P2V(r.c + o, a, z));
      const bridge = r.bridge || null;
      const stringer = (o, z) => { const a = P(r.a0, o, z), b = P(r.a1, o, z); const s = between(a, b, 0.14, m); g.add(s); };
      r.tiers.forEach((z) => { stringer(-w / 2, z); stringer(w / 2, z); stringer(0, z); });
      for (let a = r.a0; a <= r.a1 + 0.1; a += 12) {
        const inBridge = bridge && a > bridge[0] && a < bridge[1];
        if (!inBridge) [-w / 2, w / 2].forEach((o) => { g.add(between(P(a, o, 0), P(a, o, top + 0.6), 0.16, m)); });
        r.tiers.forEach((z) => { g.add(between(P(a, -w / 2, z), P(a, w / 2, z), 0.1, m)); });
      }
    });
    const l = textSprite('MAIN PIPE RACK  (+6.0 / +8.0 m)', { scale: 30, color: '#5b6b7a' }); l.position.copy(P2V(88, 46, 10)); layers.labels.add(l);
    const l2 = textSprite('PIPE BRIDGE over road', { scale: 24, color: '#5b6b7a' }); l2.position.copy(P2V(184, 103, 10)); layers.labels.add(l2);
    const l3 = textSprite('STORAGE PIPE RACK (+6.0 m)', { scale: 30, color: '#5b6b7a' }); l3.position.copy(P2V(110, 121, 8)); layers.labels.add(l3);
  })();

  // ------------------------------------------------------------------ equipment
  const eqObjs = {};
  function topOf(e) {
    const s = e.shape;
    if (s.type === 'vcyl') return s.z0 + s.h + (s.dome ? 1.5 : 0);
    if (s.type === 'hcyl') return (s.frame ? s.zc + 4 : s.zc + s.r);
    if (s.type === 'sphere') return s.zc + s.r;
    if (s.type === 'box') return s.z0 + s.sz;
    if (s.type === 'compressor') return s.sz;
    if (s.type === 'aircooler') return s.zc + 2.5;
    return (s.zc || 1.5) + 2;
  }
  function buildEquipment(e) {
    const s = e.shape, g = new T.Group(), mats = [], meshes = [], X = e.x, Y = e.y;
    const ref = { t: 'eq', id: e.id };
    const base = stdMat(e.color); mats.push(base);
    const add = (mesh, pick) => { g.add(mesh); if (pick !== false) { mesh.userData.ref = ref; meshes.push(mesh); pickables.push(mesh); } return mesh; };
    const steel = stdMat(0x7b8896, { metalness: 0.4 });
    const post = (x, y, z0, z1, r) => { const m = between(P2V(x, y, z0), P2V(x, y, z1), r || 0.15, steel); g.add(m); return m; };
    switch (s.type) {
      case 'box': {
        const m = new T.Mesh(new T.BoxGeometry(s.sx, s.sz, s.sy), base); m.position.copy(P2V(X, Y, s.z0 + s.sz / 2)); add(m); edges(m);
        break;
      }
      case 'vcyl': {
        const r = s.r, h = s.h, z0 = s.z0;
        const c = new T.Mesh(new T.CylinderGeometry(r, r, h, 36), base); c.position.copy(P2V(X, Y, z0 + h / 2)); add(c);
        if (s.dome) { const d = new T.Mesh(new T.SphereGeometry(r, 36, 10, 0, Math.PI * 2, 0, Math.PI / 2), base); d.scale.y = 0.3; d.position.copy(P2V(X, Y, z0 + h)); add(d); }
        else { const hd = new T.Mesh(new T.SphereGeometry(r, 36, 10, 0, Math.PI * 2, 0, Math.PI / 2), base); hd.scale.y = 0.45; hd.position.copy(P2V(X, Y, z0 + h)); add(hd); }
        if (s.skirt && z0 > 0) { const sk = new T.Mesh(new T.CylinderGeometry(r * 1.04, r * 1.04, z0, 24), steel); sk.position.copy(P2V(X, Y, z0 / 2)); add(sk); }
        if (s.trays) for (let z = z0 + 3; z < z0 + h - 1.5; z += 3) {
          const ring = new T.Mesh(new T.TorusGeometry(r + 0.03, 0.05, 6, 36), steel); ring.rotation.x = Math.PI / 2; ring.position.copy(P2V(X, Y, z)); g.add(ring);
        }
        if (s.trays) { const lad = between(P2V(X + r + 0.35, Y, z0), P2V(X + r + 0.35, Y, z0 + h), 0.06, steel); g.add(lad); }
        break;
      }
      case 'hcyl': {
        const c = new T.Mesh(new T.CylinderGeometry(s.r, s.r, s.len, 28), base);
        if (s.axis === 'x') c.rotation.z = Math.PI / 2; else c.rotation.x = Math.PI / 2;
        c.position.copy(P2V(X, Y, s.zc)); add(c);
        [-1, 1].forEach((k) => {
          const cap = new T.Mesh(new T.SphereGeometry(s.r, 20, 10), base); cap.scale.set(s.axis === 'x' ? 0.25 : 1, 1, s.axis === 'x' ? 1 : 0.25);
          cap.position.copy(P2V(X + (s.axis === 'x' ? k * s.len / 2 : 0), Y + (s.axis === 'y' ? k * s.len / 2 : 0), s.zc)); add(cap);
        });
        if (s.frame) {
          const ht = s.frame.h_top;
          [-1, 1].forEach((a) => [-1, 1].forEach((b) => post(X + a * s.len * 0.42, Y + b * (s.r + 0.6), 0, ht, 0.17)));
          [s.zc - s.r - 0.2, ht].forEach((z) => {
            [-1, 1].forEach((b) => { g.add(between(P2V(X - s.len * 0.42, Y + b * (s.r + 0.6), z), P2V(X + s.len * 0.42, Y + b * (s.r + 0.6), z), 0.13, steel)); });
            [-1, 1].forEach((a) => { g.add(between(P2V(X + a * s.len * 0.42, Y - (s.r + 0.6), z), P2V(X + a * s.len * 0.42, Y + (s.r + 0.6), z), 0.13, steel)); });
          });
        } else {
          [-1, 1].forEach((k) => { const sd = new T.Mesh(new T.BoxGeometry(0.5, s.zc - s.r + 0.1, 0.5 + s.r * 1.2), steel);
            sd.position.copy(P2V(X + (s.axis === 'x' ? k * s.len * 0.3 : 0), Y + (s.axis === 'y' ? k * s.len * 0.3 : 0), (s.zc - s.r) / 2)); g.add(sd); });
        }
        break;
      }
      case 'sphere': {
        const sp = new T.Mesh(new T.SphereGeometry(s.r, 48, 28), base); sp.position.copy(P2V(X, Y, s.zc)); add(sp);
        for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; const lx = X + Math.cos(a) * s.r * 0.97, ly = Y + Math.sin(a) * s.r * 0.97;
          post(lx, ly, 0, s.zc, 0.2); }
        const gird = new T.Mesh(new T.TorusGeometry(s.r * 0.97, 0.18, 6, 48), steel); gird.rotation.x = Math.PI / 2; gird.position.copy(P2V(X, Y, s.zc)); g.add(gird);
        break;
      }
      case 'pump': {
        for (let i = 0; i < s.n; i++) {
          const x0 = X + i * s.spacing, col = i === 0 ? e.color : 0x8fb0d4;
          const pm = stdMat(col);
          const bp = new T.Mesh(new T.BoxGeometry(1.3, 0.2, 3.4), steel); bp.position.copy(P2V(x0, Y + 0.1, 0.1)); g.add(bp);
          const mo = new T.Mesh(new T.CylinderGeometry(0.4, 0.4, 1.7, 18), pm); mo.rotation.x = Math.PI / 2; mo.position.copy(P2V(x0, Y - 0.7, 0.7)); add(mo);
          const ca = new T.Mesh(new T.SphereGeometry(0.55, 20, 14), pm); ca.position.copy(P2V(x0, Y + 0.7, 0.65)); add(ca);
          const su = new T.Mesh(new T.CylinderGeometry(0.15, 0.15, 0.9, 12), steel); su.rotation.x = Math.PI / 2; su.position.copy(P2V(x0, Y + 1.15, 0.6)); add(su);
          const di = new T.Mesh(new T.CylinderGeometry(0.12, 0.12, 0.9, 12), steel); di.position.copy(P2V(x0, Y + 0.7, 1.1)); add(di);
          mats.push(pm);
        }
        break;
      }
      case 'expander': {
        const cs = new T.Mesh(new T.BoxGeometry(s.sx, 1.7, s.sy), base); cs.position.copy(P2V(X, Y, s.zc)); add(cs); edges(cs);
        const wh = new T.Mesh(new T.CylinderGeometry(0.95, 0.95, s.sy + 0.4, 24), stdMat(0xb23a3a)); wh.rotation.x = Math.PI / 2; wh.position.copy(P2V(X, Y, s.zc)); add(wh);
        const bs = new T.Mesh(new T.BoxGeometry(s.sx + 1, 0.4, s.sy + 1), steel); bs.position.copy(P2V(X, Y, 0.2)); g.add(bs);
        post(X - 1, Y, 0.4, s.zc - 0.8, 0.25); post(X + 1, Y, 0.4, s.zc - 0.8, 0.25);
        break;
      }
      case 'compressor': {
        const sh = new T.Mesh(new T.BoxGeometry(s.sx, s.sz, s.sy), new T.MeshStandardMaterial({ color: 0xaeb8c2, transparent: true, opacity: 0.13, depthWrite: false }));
        sh.position.copy(P2V(X, Y, s.sz / 2)); edges(sh, 0x6b7885); add(sh);
        const fl = new T.Mesh(new T.BoxGeometry(s.sx, 0.2, s.sy), stdMat(0xc9ced3)); fl.position.copy(P2V(X, Y, 0.1)); g.add(fl);
        const cb = new T.Mesh(new T.CylinderGeometry(0.95, 0.95, 5.5, 24), base); cb.rotation.z = Math.PI / 2; cb.position.copy(P2V(X - 3, Y, s.zc)); add(cb);
        const gb = new T.Mesh(new T.BoxGeometry(2, 2.2, 2), stdMat(0x8a8f96)); gb.position.copy(P2V(X + 0.2, Y, s.zc)); add(gb);
        const mo = new T.Mesh(new T.CylinderGeometry(1.15, 1.15, 5, 24), stdMat(0x3f6fa8)); mo.rotation.z = Math.PI / 2; mo.position.copy(P2V(X + 3.8, Y, s.zc)); add(mo);
        const bs = new T.Mesh(new T.BoxGeometry(14, 0.9, 3.4), steel); bs.position.copy(P2V(X, Y, 0.65)); g.add(bs);
        break;
      }
      case 'aircooler': {
        const bu = new T.Mesh(new T.BoxGeometry(s.sx, 0.9, s.sy), base); bu.position.copy(P2V(X, Y, s.zc)); add(bu); edges(bu);
        [-1, 1].forEach((a) => [-1, 1].forEach((b) => post(X + a * (s.sx / 2 - 0.4), Y + b * (s.sy / 2 - 0.4), 0, s.zc - 0.45, 0.22)));
        [-1, 1].forEach((b) => g.add(between(P2V(X - s.sx / 2, Y + b * (s.sy / 2 - 0.4), s.zc - 0.6), P2V(X + s.sx / 2, Y + b * (s.sy / 2 - 0.4), s.zc - 0.6), 0.16, steel)));
        for (let i = 0; i < s.fans; i++) {
          const fx = X + (i - (s.fans - 1) / 2) * (s.sx / s.fans);
          const ring = new T.Mesh(new T.CylinderGeometry(2.1, 2.1, 0.9, 28, 1, true), new T.MeshStandardMaterial({ color: 0x5c8a86, side: T.DoubleSide })); ring.position.copy(P2V(fx, Y, s.zc + 0.9)); add(ring);
          const bl = new T.Mesh(new T.BoxGeometry(3.8, 0.06, 0.35), steel); bl.position.copy(P2V(fx, Y, s.zc + 0.9)); g.add(bl);
          const bl2 = bl.clone(); bl2.rotation.y = Math.PI / 2; g.add(bl2);
        }
        break;
      }
      default: break;
    }
    layers.equip.add(g);
    const lab = textSprite(e.id, { scale: 12, font: 34 }); lab.position.copy(P2V(X, Y, topOf(e) + 2.2)); layers.labels.add(lab);
    eqObjs[e.id] = { g: g, mats: mats, meshes: meshes, data: e, label: lab, top: topOf(e) };
  }
  D.equipment.forEach(buildEquipment);

  // ------------------------------------------------------------------ colour modes
  const CAT = { gas: '#e9b44c', gascold: '#79c3f2', liquid: '#2f6fdd', twophase: '#a66bd1', refrigerant: '#1fae96', water: '#8c8c8c' };
  function lerpColor(stops, v) {
    for (let i = 0; i < stops.length - 1; i++) {
      if (v <= stops[i + 1][0] || i === stops.length - 2) {
        const a = stops[i], b = stops[i + 1], t = Math.max(0, Math.min(1, (v - a[0]) / (b[0] - a[0])));
        return new T.Color(a[1]).lerp(new T.Color(b[1]), t);
      }
    }
    return new T.Color(0x888888);
  }
  const TSTOPS = [[-60, '#1741c9'], [-20, '#2aa6e8'], [20, '#38c172'], [60, '#f2c21b'], [115, '#d62828']];
  const PSTOPS = [[1, '#3b1e8a'], [6, '#2a78c8'], [17, '#2bb39a'], [30, '#f2c21b'], [45, '#d62828']];
  function streamColor(s, mode) {
    if (mode === 'temperature') return s.t_c == null ? new T.Color('#9aa5b1') : lerpColor(TSTOPS, s.t_c);
    if (mode === 'pressure') return s.p_bar == null ? new T.Color('#9aa5b1') : lerpColor(PSTOPS, s.p_bar);
    let c = s.cat; if (c === 'gas' && s.t_c != null && s.t_c < -29) c = 'gascold';
    return new T.Color(CAT[c] || '#999999');
  }

  // ------------------------------------------------------------------ pipes + flow particles + arrows
  const stObjs = {};
  const pipeScale = { v: 3 };
  const dotTex = (function () {
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
    if (g) { const gr = g.createRadialGradient(32, 32, 2, 32, 32, 30); gr.addColorStop(0, '#fff'); gr.addColorStop(0.6, '#fff'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); }
    return new T.CanvasTexture(c);
  })();
  const hitMat = new T.MeshBasicMaterial({ visible: false });
  function pipeRadius(s) { const od = s.od_mm ? s.od_mm / 1000 : 0.1; return Math.max(od / 2 * pipeScale.v, 0.11); }

  D.streams.forEach((s) => {
    const mat = new T.MeshStandardMaterial({ color: 0xcccccc, roughness: 0.4, metalness: 0.35, emissive: 0x000000 });
    const obj = { s: s, mat: mat, segs: [], joints: [], legs: [], arrows: [], pts: null, state: 'normal' };
    const ref = { t: 'st', id: s.id }; const all = [];
    s.legs.forEach((leg, li) => {
      const pts = leg.map((p) => P2V(p[0], p[1], p[2])); all.push.apply(all, pts);
      const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + pts[i].distanceTo(pts[i - 1]));
      obj.legs.push({ pts: pts, cum: cum, len: cum[cum.length - 1], parts: [] });
      for (let i = 0; i < pts.length - 1; i++) {
        const seg = between(pts[i], pts[i + 1], 1, mat); seg.userData.base = true; layers.pipes.add(seg); obj.segs.push(seg);
        const hit = between(pts[i], pts[i + 1], 1, hitMat); hit.userData.hit = true; hit.userData.ref = ref; hit.userData.seg = seg; layers.pipes.add(hit); pickables.push(hit); obj.segs.push(hit);
      }
      for (let i = 0; i < pts.length; i++) { const j = new T.Mesh(new T.SphereGeometry(1, 12, 8), mat); j.position.copy(pts[i]); layers.pipes.add(j); obj.joints.push(j); }
      // direction arrow on the longest segment
      let bi = 0, bl = 0; for (let i = 0; i < pts.length - 1; i++) { const d = pts[i].distanceTo(pts[i + 1]); if (d > bl) { bl = d; bi = i; } }
      const a = pts[bi], b = pts[bi + 1], mid = a.clone().lerp(b, 0.5);
      const cone = new T.Mesh(new T.ConeGeometry(1, 2.2, 10), mat); cone.position.copy(mid);
      cone.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), b.clone().sub(a).normalize()); obj.arrows.push(cone); layers.pipes.add(cone);
    });
    obj.pts = all;
    // flow particles
    const parts = []; const spacing = 4.0;
    obj.legs.forEach((lg, li) => { const n = Math.max(1, Math.floor(lg.len / spacing)); for (let k = 0; k < n; k++) parts.push({ li: li, d: (k + Math.random() * 0.4) * (lg.len / n) }); });
    obj.parts = parts;
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(new Float32Array(parts.length * 3), 3));
    obj.pm = new T.PointsMaterial({ size: 1.5, map: dotTex, transparent: true, alphaTest: 0.05, depthWrite: false, color: 0xffffff });
    obj.points = new T.Points(geo, obj.pm); obj.points.frustumCulled = false; layers.flow.add(obj.points);
    // number tag
    if (!s.unnumbered) {
      const lg = obj.legs[0]; let bi = 0, bl = 0; for (let i = 0; i < lg.pts.length - 1; i++) { const d = lg.pts[i].distanceTo(lg.pts[i + 1]); if (d > bl) { bl = d; bi = i; } }
      const p = lg.pts[bi].clone().lerp(lg.pts[bi + 1], bl > 30 ? 0.25 : 0.5); p.y += 2.4;
      const dm = diamondSprite(s.label); dm.position.copy(p); layers.labels.add(dm); obj.tag = dm;
    }
    stObjs[s.id] = obj;
  });
  function applyPipeScale() {
    Object.keys(stObjs).forEach((id) => {
      const o = stObjs[id], r = pipeRadius(o.s);
      o.segs.forEach((m) => { const hit = m.userData.hit; const rr = hit ? Math.max(r * 1.8, 0.8) : r; m.scale.set(rr, m.userData.len, rr); });
      o.joints.forEach((j) => j.scale.setScalar(r * 1.02));
      o.arrows.forEach((c) => c.scale.set(r * 1.7, r * 1.7, r * 1.7));
      o.pm.size = Math.max(1.3, r * 4.2);
    });
  }
  let colorMode = 'category';
  function paintStreams() {
    Object.keys(stObjs).forEach((id) => {
      const o = stObjs[id], c = streamColor(o.s, colorMode);
      o.mat.color.copy(c); o.pm.color.copy(c.clone().lerp(new T.Color(0xffffff), 0.55));
    });
    updateLegend();
  }
  const stateOf = (o) => (o.state);
  function setStreamState(id, state) {
    const o = stObjs[id]; if (!o) return; o.state = state;
    o.mat.emissive.set(state === 'hover' ? 0x666666 : (state === 'select' ? 0x884400 : 0x000000));
    o.mat.transparent = state === 'dim'; o.mat.opacity = state === 'dim' ? 0.16 : 1; o.mat.depthWrite = state !== 'dim';
    o.pm.opacity = state === 'dim' ? 0.1 : 1;
  }
  applyPipeScale(); paintStreams();

  // ------------------------------------------------------------------ flow devices
  const devObjs = [];
  (function devices() {
    const COL = { gate: 0x2a5db0, check: 0xc0392b, control: 0xe08a1e, globe: 0x2a5db0, orifice: 0x1ba3b8, strainer: 0x8c8c3a, psv: 0x2e9e3a };
    const X = new T.Vector3(1, 0, 0);
    D.devices.forEach((d, i) => {
      const grp = new T.Group(); const ref = { t: 'dev', i: i };
      const st = stObjs[d.stream]; const pr = st ? pipeRadius(st.s) : 0.3; const k = Math.max(pr * 2.2, 0.6);
      const m = stdMat(COL[d.type] || 0x555555, { metalness: 0.3 });
      const meshes = [];
      const put = (mesh, pick) => { grp.add(mesh); if (pick !== false) { mesh.userData.ref = ref; meshes.push(mesh); pickables.push(mesh); } return mesh; };
      const dirv = new T.Vector3(d.dir[0], d.dir[2], -d.dir[1]).normalize();
      const instr = ['PI', 'TI', 'FI', 'FIC', 'LIC'].indexOf(d.type) >= 0;
      if (d.type === 'gate' || d.type === 'control' || d.type === 'globe') {
        if (d.type === 'globe') { const b = new T.Mesh(new T.SphereGeometry(k * 0.75, 14, 10), m); put(b); }
        else [-1, 1].forEach((sg) => { const c = new T.Mesh(new T.ConeGeometry(k * 0.7, k * 0.85, 14), m); c.rotation.z = -sg * Math.PI / 2; c.position.x = sg * k * 0.42; put(c); });
        const stem = new T.Mesh(new T.CylinderGeometry(k * 0.09, k * 0.09, k * 1.3, 8), stdMat(0x333333)); stem.position.y = k * 0.9; put(stem);
        if (d.type === 'control') { const dome = new T.Mesh(new T.SphereGeometry(k * 0.62, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), stdMat(0x2e9e3a)); dome.position.y = k * 1.5; put(dome); }
        else { const wh = new T.Mesh(new T.TorusGeometry(k * 0.4, k * 0.06, 6, 16), stdMat(0x222222)); wh.rotation.x = Math.PI / 2; wh.position.y = k * 1.6; put(wh); }
      } else if (d.type === 'check') {
        const b = new T.Mesh(new T.SphereGeometry(k * 0.7, 14, 10), m); b.scale.x = 1.4; put(b);
        const c = new T.Mesh(new T.ConeGeometry(k * 0.45, k * 1.0, 12), stdMat(0x7a1f16)); c.rotation.z = -Math.PI / 2; c.position.x = k * 0.15; put(c);
      } else if (d.type === 'orifice') {
        [-0.3, 0.3].forEach((o) => { const f = new T.Mesh(new T.CylinderGeometry(k * 1.0, k * 1.0, k * 0.14, 20), m); f.rotation.z = Math.PI / 2; f.position.x = o * k; put(f); });
        const st2 = new T.Mesh(new T.CylinderGeometry(k * 0.07, k * 0.07, k * 1.2, 8), stdMat(0x333333)); st2.position.y = k * 1.1; put(st2);
      } else if (d.type === 'strainer') {
        const b = new T.Mesh(new T.CylinderGeometry(k * 0.5, k * 0.5, k * 1.2, 14), m); b.rotation.z = Math.PI / 2; put(b);
        const br = new T.Mesh(new T.CylinderGeometry(k * 0.4, k * 0.3, k * 1.1, 14), m); br.position.set(k * 0.2, -k * 0.7, 0); br.rotation.z = 0.5; put(br);
      } else if (d.type === 'psv') {
        const b = new T.Mesh(new T.ConeGeometry(k * 0.7, k * 1.4, 14), m); b.position.y = k * 0.7; put(b);
        const stack = new T.Mesh(new T.CylinderGeometry(k * 0.12, k * 0.12, 4.2, 8), m); stack.position.y = k * 1.4 + 2.1; put(stack);
        const fl = textSprite('to flare', { scale: 7, color: '#1d7a2a' }); fl.position.y = k * 1.4 + 4.8; grp.add(fl);
      } else if (instr) {
        const sph = new T.Sprite(new T.SpriteMaterial({ map: instrTexture(d.type), transparent: true })); sph.scale.set(2.6, 2.6, 1); sph.position.y = 0; sph.userData.ref = ref; sph.userData.noRay = false;
        const hitm = new T.Mesh(new T.SphereGeometry(1.5, 8, 6), hitMat); hitm.userData.ref = ref; grp.add(hitm); pickables.push(hitm); meshes.push(hitm);
        grp.add(sph);
      }
      const pos = P2V(d.pos[0], d.pos[1], d.pos[2]);
      grp.position.copy(pos);
      if (instr) {   // stand the bubble beside / above the pipe
        const up = Math.abs(dirv.y) > 0.9 ? new T.Vector3(1.8, 0.4, 0) : new T.Vector3(0, 2.2, 0);
        grp.position.add(up);
        const stem = new T.Line(new T.BufferGeometry().setFromPoints([pos.clone().sub(grp.position), new T.Vector3(0, 0, 0)]), new T.LineBasicMaterial({ color: 0x555555 })); grp.add(stem);
      } else if (d.stream) { grp.quaternion.setFromUnitVectors(X, dirv); }
      layers.devices.add(grp);
      devObjs.push({ d: d, g: grp, meshes: meshes, mat: m });
    });
  })();
  function instrTexture(type) {
    const c = document.createElement('canvas'); c.width = c.height = 96; const g = c.getContext('2d');
    if (g) { g.fillStyle = '#fff'; g.strokeStyle = type === 'PI' ? '#d6249f' : (type === 'TI' ? '#d9a400' : '#1f2d3d'); g.lineWidth = 7;
      g.beginPath(); g.arc(48, 48, 40, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#1f2d3d'; g.font = 'bold ' + (type.length > 2 ? 28 : 34) + 'px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(type, 48, 50); }
    return new T.CanvasTexture(c);
  }

  // ------------------------------------------------------------------ legend
  function updateLegend() {
    const el = $('legend'); let h = '';
    const sw = (c, t) => '<div><span class="sw" style="background:' + c + '"></span>' + t + '</div>';
    if (colorMode === 'category') {
      h = '<b>Stream colour = service</b>' + sw(CAT.gas, 'Gas / vapour') + sw(CAT.gascold, 'Cold gas (< −29 °C → stainless)') + sw(CAT.liquid, 'Liquid') + sw(CAT.twophase, 'Two-phase') + sw(CAT.refrigerant, 'Propane refrigerant') + sw(CAT.water, 'Water');
    } else {
      const stops = colorMode === 'temperature' ? TSTOPS : PSTOPS, unit = colorMode === 'temperature' ? '°C' : 'bar(a)';
      h = '<b>Stream colour = ' + colorMode + '</b><div class="bar" style="background:linear-gradient(90deg,' + stops.map((s) => s[1]).join(',') + ')"></div><div class="bl"><span>' + stops[0][0] + '</span><span>' + stops[stops.length - 1][0] + ' ' + unit + '</span></div>' + sw('#9aa5b1', 'no data');
    }
    el.innerHTML = h;
  }

  // ------------------------------------------------------------------ camera moves
  let tween = null;
  function flyTo(pos, target, ms) {
    tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos.clone(), t1: target.clone(), t: 0, ms: ms || 1200 };
  }
  const VIEWS = {
    iso: [P2V(-95, -120, 170), P2V(112, 100, 6)],
    plan: [P2V(112, 96, 470), P2V(112, 106, 0)],
    process: [P2V(92, -55, 85), P2V(92, 60, 10)],
    storage: [P2V(115, 70, 95), P2V(115, 160, 6)],
    pump: [P2V(140, 28, 34), P2V(106, 63, 10)],
    south: [P2V(105, -260, 40), P2V(105, 60, 16)],
  };
  function setView(k) { flyTo(VIEWS[k][0], VIEWS[k][1], 1300); }
  function boxOf(points) { const b = new T.Box3(); points.forEach((p) => b.expandByPoint(p)); return b; }
  function focusBox(b, minDist) {
    const c = b.getCenter(new T.Vector3()), size = b.getSize(new T.Vector3()), r = Math.max(size.x, size.z, size.y * 0.8, minDist || 14);
    const dir = new T.Vector3(-0.55, 0.55, 0.65).normalize(); flyTo(c.clone().addScaledVector(dir, r * 1.9 + 12), c, 1200);
  }
  function focusId(id) {
    if (eqObjs[id]) { const o = eqObjs[id]; const b = new T.Box3().setFromObject(o.g); focusBox(b, 20); select({ t: 'eq', id: id }); return true; }
    if (stObjs[id]) { focusBox(boxOf(stObjs[id].pts), 30); select({ t: 'st', id: id }); return true; }
    return false;
  }

  // ------------------------------------------------------------------ hover / select / tooltip / panel
  const ray = new T.Raycaster(), mouse = new T.Vector2(), tip = $('tip'), panel = $('panel'), status = $('status');
  let hover = null, selected = null, mouseX = 0, mouseY = 0, moved = false;
  function visibleDeep(o) { for (let p = o; p; p = p.parent) { if (p.visible === false) return false; } return true; }
  function pick() {
    ray.setFromCamera(mouse, camera);
    const list = pickables.filter((o) => visibleDeep(o));
    const hits = ray.intersectObjects(list, false);
    let first = null, firstD = 0;
    for (let i = 0; i < hits.length; i++) {
      const r = hits[i].object.userData.ref; if (!r) continue;
      if (!first) { first = r; firstD = hits[i].distance; if (r.t !== 'st') return r; continue; }
      if (r.t === 'dev' && hits[i].distance - firstD < 3.5) return r;      // a valve / instrument sitting on a pipe wins over the pipe
      if (hits[i].distance - firstD > 3.5) break;
    }
    return first;
  }
  const same = (a, b) => a && b && a.t === b.t && a.id === b.id && a.i === b.i;
  function tipHtml(r) {
    if (r.t === 'eq') { const e = eqObjs[r.id].data; return '<h4>' + esc(e.id) + ' – ' + esc(e.name) + '</h4>' + rowsHtml(e.tip.concat([['Elevation / data', 'click for the full data sheet']])); }
    if (r.t === 'st') { const s = stObjs[r.id].s; return '<h4>' + esc(s.title) + '</h4>' + rowsHtml(s.tip.concat([['', 'click for the full data sheet']])); }
    const d = D.devices[r.i];
    return '<h4>' + esc(d.tag) + ' – ' + esc(d.type) + '</h4>' + rowsHtml([['On', d.owner], ['Note', d.note], ['Source', d.source]]) + '<span class="chip c-' + esc(d.conf) + '">' + esc(d.conf || '—') + '</span>';
  }
  function rowsHtml(rows) { return '<table>' + rows.map((r) => '<tr><td>' + esc(r[0]) + '</td><td>' + esc(r[1]) + '</td></tr>').join('') + '</table>'; }
  function panelHtml(r) {
    let title, rows;
    if (r.t === 'eq') { const e = eqObjs[r.id].data; title = e.id + ' – ' + e.name; rows = e.rows; }
    else if (r.t === 'st') { const s = stObjs[r.id].s; title = s.title; rows = s.rows; }
    else { const d = D.devices[r.i]; title = d.tag + ' – ' + d.type; rows = [['On', d.owner], ['Note', d.note], ['Source', d.source], ['Confidence', d.conf]]; }
    return '<div class="ph"><b>' + esc(title) + '</b><span id="pclose">✕</span></div><table>' + rows.map((x) => x[1] === '' && /^—/.test(x[0]) ? '<tr><th colspan="2">' + esc(x[0].replace(/—/g, '').trim()) + '</th></tr>' : '<tr><td>' + esc(x[0]) + '</td><td>' + esc(x[1]) + '</td></tr>').join('') + '</table>';
  }
  function highlight(r, on, kind) {
    if (!r) return;
    if (r.t === 'eq') { eqObjs[r.id].mats.forEach((m) => m.emissive && m.emissive.set(on ? (kind === 'select' ? 0x7a4a00 : 0x555555) : 0x000000)); }
    else if (r.t === 'st') { if (!(tour.on && stObjs[r.id].state === 'select')) setStreamState(r.id, on ? (kind === 'select' ? 'select' : 'hover') : (selected && same(selected, r) && kind !== 'select' ? 'select' : 'normal')); }
    else { devObjs[r.i].mat.emissive && devObjs[r.i].mat.emissive.set(on ? 0x555555 : 0x000000); }
  }
  function select(r) {
    if (selected && !same(selected, r)) highlight(selected, false, 'select');
    selected = r;
    if (r) { highlight(r, true, 'select'); panel.innerHTML = panelHtml(r); panel.style.display = 'block'; const c = $('pclose'); if (c) c.onclick = () => { highlight(selected, false, 'select'); selected = null; panel.style.display = 'none'; }; }
    else panel.style.display = 'none';
  }
  function onMove(ev) {
    const rc = renderer.domElement.getBoundingClientRect();
    mouse.x = ((ev.clientX - rc.left) / rc.width) * 2 - 1; mouse.y = -((ev.clientY - rc.top) / rc.height) * 2 + 1; mouseX = ev.clientX - rc.left; mouseY = ev.clientY - rc.top; moved = true;
  }
  renderer.domElement.addEventListener('pointermove', onMove);
  renderer.domElement.addEventListener('click', (ev) => { onMove(ev); const r = pick(); if (r) select(r); });
  function updateHover() {
    if (!moved) return; moved = false;
    const r = pick();
    if (!same(r, hover)) { if (hover && !(selected && same(hover, selected))) highlight(hover, false, 'hover'); hover = r; if (r && !(selected && same(r, selected))) highlight(r, true, 'hover'); }
    if (r) {
      tip.innerHTML = tipHtml(r); tip.style.display = 'block';
      const w = tip.offsetWidth || 260, h = tip.offsetHeight || 120, W = wrap.clientWidth, H = wrap.clientHeight;
      tip.style.left = Math.min(W - w - 8, mouseX + 16) + 'px'; tip.style.top = Math.min(H - h - 8, mouseY + 16) + 'px';
      renderer.domElement.style.cursor = 'pointer';
      status.textContent = r.t === 'eq' ? r.id : (r.t === 'st' ? 'Stream ' + r.id : D.devices[r.i].tag);
    } else { tip.style.display = 'none'; renderer.domElement.style.cursor = 'default'; status.textContent = ''; }
  }

  // ------------------------------------------------------------------ UI wiring
  const tog = (id, layer) => { const c = $(id); if (!c) return; c.onchange = () => { layer.visible = c.checked; }; layer.visible = c.checked; };
  tog('t_equip', layers.equip); tog('t_pipes', layers.pipes); tog('t_dev', layers.devices); tog('t_lab', layers.labels);
  tog('t_flow', layers.flow); tog('t_racks', layers.racks); tog('t_site', layers.site); tog('t_grid', layers.grid); tog('t_guides', layers.guides);
  $('s_pipe').oninput = (e) => { pipeScale.v = parseFloat(e.target.value); applyPipeScale(); };
  let timeScale = 1.5; $('s_speed').oninput = (e) => { timeScale = parseFloat(e.target.value); };
  $('colorby').onchange = (e) => { colorMode = e.target.value; paintStreams(); };
  document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => setView(b.getAttribute('data-view')); });
  const list = $('ids'); if (list) { Object.keys(eqObjs).concat(Object.keys(stObjs)).forEach((id) => { const o = document.createElement('option'); o.value = id; list.appendChild(o); }); }
  $('search').onchange = (e) => { const v = e.target.value.trim(); if (!focusId(v) && !focusId(v.toUpperCase())) status.textContent = 'not found: ' + v; };
  $('panelbtn').onclick = () => { const c = $('ctrl'); c.style.display = c.style.display === 'none' ? 'block' : 'none'; };

  // ------------------------------------------------------------------ guided tour (follows the process)
  const tour = { on: false, i: 0, t: 0, order: D.tour.filter((id) => stObjs[id]), dwell: 6.5 };
  function tourStep(i) {
    tour.i = (i + tour.order.length) % tour.order.length; tour.t = 0;
    const id = tour.order[tour.i];
    Object.keys(stObjs).forEach((k) => setStreamState(k, k === id ? 'select' : 'dim'));
    focusBox(boxOf(stObjs[id].pts), 26);
    selected = { t: 'st', id: id }; panel.innerHTML = panelHtml(selected); panel.style.display = 'block'; const c = $('pclose'); if (c) c.onclick = stopTour;
    $('tourcap').textContent = 'Tour ' + (tour.i + 1) + '/' + tour.order.length + ' – Stream ' + id + ': ' + (stObjs[id].s.rows[0][1] || '');
  }
  function startTour() { tour.on = true; $('tour').textContent = '■ Stop tour'; $('tourbar').style.display = 'flex'; $('t_flow').checked = true; layers.flow.visible = true; tourStep(0); }
  function stopTour() {
    tour.on = false; $('tour').textContent = '▶ Process tour'; $('tourbar').style.display = 'none';
    Object.keys(stObjs).forEach((k) => setStreamState(k, 'normal')); selected = null; panel.style.display = 'none';
  }
  $('tour').onclick = () => (tour.on ? stopTour() : startTour());
  $('tprev').onclick = () => tourStep(tour.i - 1); $('tnext').onclick = () => tourStep(tour.i + 1);

  // ------------------------------------------------------------------ animation loop
  const clock = new T.Clock();
  const tmp = new T.Vector3();
  function legPoint(lg, d, out) {
    const c = lg.cum; let i = 1; while (i < c.length - 1 && c[i] < d) i++;
    const t = (d - c[i - 1]) / ((c[i] - c[i - 1]) || 1); return out.copy(lg.pts[i - 1]).lerp(lg.pts[i], Math.max(0, Math.min(1, t)));
  }
  function animate() {
    requestAnimationFrame(animate);
    const dt = Math.min(clock.getDelta(), 0.1);
    if (tween) {
      tween.t += dt * 1000 / tween.ms; const k = Math.min(tween.t, 1), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      camera.position.lerpVectors(tween.p0, tween.p1, e); controls.target.lerpVectors(tween.t0, tween.t1, e); if (k >= 1) tween = null;
    }
    if (tour.on && !tween) { tour.t += dt; if (tour.t > tour.dwell) tourStep(tour.i + 1); }
    controls.update();
    if (layers.flow.visible) {
      Object.keys(stObjs).forEach((id) => {
        const o = stObjs[id]; const sp = Math.max(1.2, Math.min(34, o.s.v_ms * timeScale)); const arr = o.points.geometry.attributes.position.array;
        for (let i = 0; i < o.parts.length; i++) {
          const p = o.parts[i], lg = o.legs[p.li]; p.d += sp * dt; if (p.d > lg.len) p.d -= lg.len;
          legPoint(lg, p.d, tmp); arr[i * 3] = tmp.x; arr[i * 3 + 1] = tmp.y; arr[i * 3 + 2] = tmp.z;
        }
        o.points.geometry.attributes.position.needsUpdate = true;
      });
    }
    updateHover();
    renderer.render(scene, camera);
  }
  function resize() { const w = wrap.clientWidth || 800, h = wrap.clientHeight || 600; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  window.addEventListener('resize', resize); resize();
  camera.position.copy(VIEWS.iso[0]); controls.target.copy(VIEWS.iso[1]);
  if (INIT.view && VIEWS[INIT.view]) { camera.position.copy(VIEWS[INIT.view][0]); controls.target.copy(VIEWS[INIT.view][1]); }
  if (INIT.focus) setTimeout(() => focusId(INIT.focus), 400);
  if (INIT.tour) setTimeout(startTour, 800);
  window.__PLANT_TEST__ = { scene, camera, pickables, eqObjs, stObjs, devObjs, pick, mouse, select, focusId, flyTo, setView, tour, tourStep, layers, renderer, animate, paintStreams, ray };
  animate();
})();
