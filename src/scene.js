import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { codeScreen, agentsScreen, intranetScreen, phoneScreen, windowView } from './screens.js';
const B = (x, y, z) => new THREE.Vector3(x, z, -y); // repere Blender -> three
const DOTS = ['#22d3ee', '#38bdf8', '#2dd4bf', '#60a5fa', '#34d399', '#a78bfa'], FOV = 36;
// une etape par section : cible, direction de la camera, largeur/hauteur (m) a garder visibles, cote libre de l'ecran
const STOPS = [
  { t: B(.12, 1.7, 1.12), d: B(-1.25, -3, 1.12), dm: B(-.75, -3, 1.05), w: 2.7, h: 2.15, side: 1 },
  { t: B(-2.0, 2.36, 1.6), d: B(.5, -2.2, .22), w: 1.9, h: 1.3, side: 1 },
  { t: B(2.15, 1.85, 1.02), d: B(-.85, -2.85, .34), w: 1.2, h: 2.25, side: -1 },
  { t: B(-2.8, .3, 1.46), d: B(2.45, -.18, .16), w: 2.2, h: 1.6, side: 1 },
  { t: B(-2.12, -1.38, .72), d: B(1.9, 1.05, .82), w: 1.9, h: 1.9, side: 1 }];
const smooth = x => x * x * (3 - 2 * x), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));

export async function createScene(host, { base, reduced, getProgress, onProjectClick }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setClearColor('#0a1524'); host.appendChild(renderer.domElement);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(FOV, 1, .05, 30), tl = new THREE.TextureLoader();
  const tex = u => tl.loadAsync(base + u).then(t => { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; });
  const [gltf, ...maps] = await Promise.all([new GLTFLoader().loadAsync(base + 'chambre.glb'), ...['room', 'desk', 'props', 'fine'].map(a => tex(`lumiere_${a}.webp`)), document.fonts ? document.fonts.load('500 20px "JetBrains Mono"').catch(() => 0) : 0]);
  const mats = Object.fromEntries(['room', 'desk', 'props', 'fine'].map((a, i) => [a, new THREE.MeshBasicMaterial({ map: maps[i] })]));
  const code = codeScreen(), agents = agentsScreen(), scr = { screen_L: code, screen_R: agents, screen_intranet: intranetScreen(), screen_phone: phoneScreen(), screen_window: windowView() };
  const nodes = {}, projects = {}, ledPos = [];
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(o => {
    nodes[o.name] = o;
    if (o.isMesh) o.material = scr[o.name] ? new THREE.MeshBasicMaterial({ map: scr[o.name].tex }) : mats[o.userData.atlas] || mats.room;
    if (o.name.startsWith('proj_')) { projects[o.name.slice(5)] = o; o.userData.y = o.position.y; o.userData.k = 0; }
    const m = /^led_(\d)_(\d)$/.exec(o.name); if (m) ledPos.push([+m[1], +m[2], o.getWorldPosition(new THREE.Vector3())]);
  });
  if (nodes.screen_phone && projects['kzn-street']) projects['kzn-street'].attach(nodes.screen_phone);
  scene.add(gltf.scene); code.draw(0); agents.draw(0);

  const leds = new THREE.InstancedMesh(new THREE.BoxGeometry(.017, .011, .006), new THREE.MeshBasicMaterial(), ledPos.length), mt = new THREE.Matrix4(), col = new THREE.Color();
  ledPos.forEach(([, , p], i) => leds.setMatrixAt(i, mt.makeTranslation(p.x, p.y, p.z))); scene.add(leds);
  const blink = t => { ledPos.forEach(([u, k], i) => leds.setColorAt(i, col.set(DOTS[u]).multiplyScalar(Math.sin(t * (1.3 + (k * 7 + u * 3) % 5) + k * 2.1 + u) > -.2 ? 1 : .14))); leds.instanceColor.needsUpdate = true; };

  // cables lumineux : le signal part du bureau et allume l'etape visitee
  const cables = [[1, '#22d3ee', [[-.4, 2.485, .95], [-1.1, 2.485, .95], [-1.27, 2.485, 1.1], [-1.27, 2.485, 1.41]]], [2, '#2dd4bf', [[.4, 2.485, .95], [1.15, 2.485, .95], [1.4, 2.485, .8], [1.4, 2.485, .3], [1.76, 2.485, .3]]],
    [3, '#fbbf24', [[-2.72, 2.485, 1.3], [-2.985, 2.485, 1.3], [-2.985, 1.9, 1.3], [-2.985, 1.21, 1.3]]], [4, '#ff9d5c', [[-2.985, -.61, 1.2], [-2.985, -.78, 1.05], [-2.985, -.8, .25], [-2.96, -.85, .02], [-2.8, -.95, .02]]]].map(([stop, c, pts]) => {
    const curve = new THREE.CatmullRomCurve3(pts.map(p => B(...p)), false, 'catmullrom', .08);
    const m = new THREE.ShaderMaterial({ uniforms: { t: { value: 0 }, on: { value: 0 }, c: { value: new THREE.Color(c) } }, vertexShader: 'varying float u;void main(){u=uv.x;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: 'varying float u;uniform float t,on;uniform vec3 c;void main(){float p=pow(1.-fract(t*.55-u*1.3),6.);gl_FragColor=vec4(mix(vec3(.012,.02,.035),c,clamp(on*(.3+p)+p*.12,0.,1.)),1.);\n#include <colorspace_fragment>\n}' });
    scene.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 60, .008, 6), m)); return { stop, m };
  });

  const pc = document.createElement('canvas'); pc.width = pc.height = 64; const pg = pc.getContext('2d'), gr = pg.createRadialGradient(32, 32, 2, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); pg.fillStyle = gr; pg.fillRect(0, 0, 64, 64); const pt = new THREE.CanvasTexture(pc);
  const steam = nodes.steam && !reduced ? [0, 1, 2, 3].map(() => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: pt, transparent: true, depthWrite: false })); s.userData.o = nodes.steam.getWorldPosition(new THREE.Vector3()); scene.add(s); return s; }) : [];

  let W = 1, H = 1, dpr = 1, poses = [], mobile = false; const maxDpr = () => Math.min(devicePixelRatio || 1, mobile ? 1.5 : 1.75);
  function resize() {
    const w0 = W; W = host.clientWidth || innerWidth; H = host.clientHeight || innerHeight; mobile = W <= 1020; if (w0 !== W) dpr = maxDpr();
    renderer.setPixelRatio(dpr); renderer.setSize(W, H);
    const rw = mobile ? W : W * .5, rh = mobile ? H * .42 : H * .86, tan = Math.tan(FOV * Math.PI / 360);
    poses = STOPS.map(s => { // recule la camera jusqu'a ce que le sujet tienne dans la zone libre
      const mpp = Math.max(s.w / rw, s.h / rh), dist = mpp * H / (2 * tan);
      return { p: s.t.clone().addScaledVector((mobile && s.dm || s.d).clone().normalize(), dist), t: s.t, ox: mobile ? 0 : -s.side * W * .235, oy: mobile ? H * .23 : 0 };
    });
  }
  const mouse = { x: 0, y: 0, sx: 0, sy: 0 }, ray = new THREE.Raycaster(), ndc = new THREE.Vector2(9, 9), pos = new THREE.Vector3(), tgt = new THREE.Vector3();
  let cur = getProgress(), hovered = null, fromCard = null, raf = null, last = 0, clock = 0, tick = 0, slow = 0;
  addEventListener('pointermove', e => { mouse.x = e.clientX / innerWidth * 2 - 1; mouse.y = e.clientY / innerHeight * 2 - 1; ndc.set(mouse.x, -mouse.y); if (e.target !== renderer.domElement) ndc.set(9, 9); }, { passive: true });
  renderer.domElement.addEventListener('click', e => { ndc.set(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); pick(); if (hovered) onProjectClick(hovered); });
  function pick() {
    hovered = null; if (Math.abs(cur - 3) < .5 && ndc.x < 2) { ray.setFromCamera(ndc, camera); const h = ray.intersectObjects(Object.values(projects), true)[0]; if (h) { let o = h.object; while (o && !o.name.startsWith('proj_')) o = o.parent; hovered = o && o.name.slice(5); } }
    renderer.domElement.style.cursor = hovered ? 'pointer' : '';
  }
  function place() {
    const i = clamp(Math.floor(cur), 0, STOPS.length - 2), k = smooth(clamp(cur - i)), a = poses[i], b = poses[i + 1];
    pos.lerpVectors(a.p, b.p, k); tgt.lerpVectors(a.t, b.t, k); pos.y += Math.sin(k * Math.PI) * .25;
    if (!mobile) { pos.x += mouse.sx * .1; pos.y -= mouse.sy * .06; }
    camera.position.copy(pos); camera.aspect = W / H; camera.setViewOffset(W, H, a.ox + (b.ox - a.ox) * k, a.oy + (b.oy - a.oy) * k, W, H); camera.lookAt(tgt); camera.updateProjectionMatrix();
  }
  function render(t, dt) {
    place(); blink(t);
    cables.forEach(c => { c.m.uniforms.t.value = t; c.m.uniforms.on.value = clamp(1.25 - Math.abs(cur - c.stop) * 1.6); });
    const act = hovered || fromCard;
    for (const [id, o] of Object.entries(projects)) { const u = o.userData; u.k += ((id === act ? 1 : 0) - u.k) * (reduced ? 1 : 1 - Math.exp(-dt * 9)); o.position.y = u.y + u.k * .035; o.scale.setScalar(1 + u.k * .1); o.rotation.y = reduced ? 0 : u.k * Math.sin(t * 2.2) * .35; }
    renderer.render(scene, camera);
  }
  function frame(now) {
    raf = requestAnimationFrame(frame); const raw = Math.max(0, (now - last) / 1000), dt = Math.min(.05, raw); last = now; clock += dt; tick++;
    if (raw < .5) { slow = slow * .95 + raw * .05; if (tick > 90 && slow > 1 / 36 && dpr > 1) { dpr = Math.max(1, dpr - .25); slow = 1 / 60; tick = 0; renderer.setPixelRatio(dpr); renderer.setSize(W, H); } }
    cur += (getProgress() - cur) * (1 - Math.exp(-dt * 5)); mouse.sx += (mouse.x - mouse.sx) * dt * 3; mouse.sy += (mouse.y - mouse.sy) * dt * 3;
    if (tick % 6 === 0) pick();
    if (cur < 1.3 || (cur > 1.4 && cur < 2.6)) { if (tick % 4 === 0) code.draw(clock); if (tick % 4 === 2) agents.draw(clock); }
    const h = nodes.anim_head; if (h) { h.rotation.y = -mouse.sx * .22 + Math.sin(clock * .5) * .07; h.rotation.x = Math.sin(clock * 1.1) * .018 + mouse.sy * .06; }
    [['anim_hand_L', 9.5], ['anim_hand_R', 11.3]].forEach(([n, f], i) => { const o = nodes[n]; if (!o) return; if (o.userData.y0 === undefined) { o.userData.y0 = o.position.y; o.userData.x0 = o.position.x; } const on = Math.sin(clock * .7 + i) > -.5 ? 1 : .1; o.position.y = o.userData.y0 + Math.abs(Math.sin(clock * f)) * .007 * on; o.position.x = o.userData.x0 + Math.sin(clock * 1.7 + i * 2) * .012 * on; });
    steam.forEach((s, i) => { const u = (clock * .28 + i / steam.length) % 1; s.position.copy(s.userData.o).add(new THREE.Vector3(Math.sin(u * 5 + i) * .014, u * .2, 0)); s.scale.setScalar(.03 + u * .06); s.material.opacity = Math.sin(u * Math.PI) * .32; });
    render(clock, dt);
  }
  const still = () => { cur = Math.round(getProgress()); render(0, 0); };
  resize(); if (reduced) still(); else render(0, 0);
  let on = false;
  addEventListener('resize', () => { resize(); if (on && reduced) still(); }); if (reduced) addEventListener('scroll', () => on && still(), { passive: true });
  return {
    capture: () => { render(clock, 0); return new Promise(r => renderer.domElement.toBlob(r, "image/webp", .88)); },
    start() { on = true; if (reduced) { still(); return; } if (raf === null) { last = performance.now(); raf = requestAnimationFrame(frame); } },
    stop() { on = false; if (raf !== null) cancelAnimationFrame(raf); raf = null; },
    highlight(id) { fromCard = id; if (on && reduced) still(); },
    stats: () => ({ dpr, tris: renderer.info.render.triangles, calls: renderer.info.render.calls, ms: slow * 1000, cur })
  };
}
