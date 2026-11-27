/**
 * SynDex — 3D Weapon Scene (Three.js)
 * AWM Sniper + M4A1 + Desert Eagle + Knife wireframe scene
 */
(function () {
  "use strict";
  const canvas = document.getElementById("gun-canvas");
  if (!canvas || typeof THREE === "undefined") return;

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);
  camera.position.set(0, 0, 4.5);

  scene.add(new THREE.AmbientLight(0xffffff, 0.15));

  const redLight = new THREE.PointLight(0xff1a3e, 8, 12);
  redLight.position.set(2, 2, 3);
  scene.add(redLight);

  const blueLight = new THREE.PointLight(0x4466ff, 4, 10);
  blueLight.position.set(-3, -1, 2);
  scene.add(blueLight);

  const rimLight = new THREE.DirectionalLight(0xffffff, 0.6);
  rimLight.position.set(0, 5, 3);
  scene.add(rimLight);

  function solidMat(col) {
    return new THREE.MeshStandardMaterial({
      color: col || 0x0a0a18, metalness: 0.9, roughness: 0.15,
      transparent: true, opacity: 0.92,
      emissive: new THREE.Color(0xff1a3e), emissiveIntensity: 0.08
    });
  }
  function wireMat(col, op) {
    return new THREE.MeshBasicMaterial({ color: col || 0xff1a3e, wireframe: true, transparent: true, opacity: op || 0.8 });
  }
  function glowMat(col) {
    return new THREE.MeshBasicMaterial({ color: col || 0xff1a3e, transparent: true, opacity: 0.5 });
  }

  /* AWM Sniper */
  function buildSniper() {
    const g = new THREE.Group();
    const bGeo = new THREE.CylinderGeometry(0.045, 0.055, 2.8, 10);
    const b = new THREE.Mesh(bGeo, solidMat(0x111111)); b.rotation.z = Math.PI/2; b.position.x = 0.5; g.add(b);
    const bw = new THREE.Mesh(bGeo, wireMat(0xff1a3e, 0.3)); bw.rotation.z = Math.PI/2; bw.position.x = 0.5; g.add(bw);
    const mGeo = new THREE.CylinderGeometry(0.08, 0.065, 0.22, 8);
    const m = new THREE.Mesh(mGeo, solidMat(0x222222)); m.rotation.z = Math.PI/2; m.position.x = 1.95; g.add(m);
    const mw = new THREE.Mesh(mGeo, wireMat(0xff4444, 0.5)); mw.rotation.z = Math.PI/2; mw.position.x = 1.95; g.add(mw);
    const bodyGeo = new THREE.BoxGeometry(1.2, 0.22, 0.18);
    g.add(new THREE.Mesh(bodyGeo, solidMat(0x0a0a18)));
    const byw = new THREE.Mesh(bodyGeo, wireMat(0xff1a3e, 0.35)); g.add(byw);
    const magGeo = new THREE.BoxGeometry(0.14, 0.45, 0.16);
    const mag = new THREE.Mesh(magGeo, solidMat(0x1a1a1a)); mag.position.set(-0.1,-0.32,0); g.add(mag);
    const magw = new THREE.Mesh(magGeo, wireMat(0xff1a3e, 0.6)); magw.position.set(-0.1,-0.32,0); g.add(magw);
    const stkGeo = new THREE.BoxGeometry(0.65, 0.18, 0.14);
    const stk = new THREE.Mesh(stkGeo, solidMat(0x161616)); stk.position.x = -1.1; g.add(stk);
    const stkw = new THREE.Mesh(stkGeo, wireMat(0x882222, 0.4)); stkw.position.x = -1.1; g.add(stkw);
    const scpGeo = new THREE.CylinderGeometry(0.07, 0.07, 0.55, 12);
    const scp = new THREE.Mesh(scpGeo, solidMat(0x050508)); scp.rotation.z = Math.PI/2; scp.position.set(0.1,0.18,0); g.add(scp);
    const lensGeo = new THREE.CylinderGeometry(0.055, 0.055, 0.06, 12);
    const lens = new THREE.Mesh(lensGeo, glowMat(0x66aaff)); lens.rotation.z = Math.PI/2; lens.position.set(0.41,0.18,0); g.add(lens);
    [-0.06, 0.06].forEach(z => {
      const lGeo = new THREE.CylinderGeometry(0.012, 0.012, 0.38, 6);
      const l = new THREE.Mesh(lGeo, wireMat(0xff4444, 0.7)); l.position.set(1.4,-0.28,z); l.rotation.z = 0.3; g.add(l);
    });
    return g;
  }

  /* M4A1 */
  function buildM4() {
    const g = new THREE.Group();
    const bGeo = new THREE.CylinderGeometry(0.038, 0.05, 1.9, 8);
    const bm = new THREE.Mesh(bGeo, solidMat(0x111111)); bm.rotation.z = Math.PI/2; bm.position.x = 0.55; g.add(bm);
    const bw = new THREE.Mesh(bGeo, wireMat(0xff1a3e, 0.3)); bw.rotation.z = Math.PI/2; bw.position.x = 0.55; g.add(bw);
    const uGeo = new THREE.BoxGeometry(1.0, 0.2, 0.17);
    const um = new THREE.Mesh(uGeo, solidMat(0x0d0d1a)); um.position.x = -0.05; g.add(um);
    const uw = new THREE.Mesh(uGeo, wireMat(0xff1a3e, 0.35)); uw.position.x = -0.05; g.add(uw);
    const gGeo = new THREE.BoxGeometry(0.12, 0.3, 0.14);
    const gm = new THREE.Mesh(gGeo, solidMat(0x1a1a1a)); gm.position.set(-0.25,-0.3,0); gm.rotation.z = 0.2; g.add(gm);
    const gw = new THREE.Mesh(gGeo, wireMat(0xff1a3e, 0.5)); gw.position.set(-0.25,-0.3,0); gw.rotation.z = 0.2; g.add(gw);
    const mGeo = new THREE.BoxGeometry(0.13, 0.4, 0.15);
    const mm = new THREE.Mesh(mGeo, solidMat(0x1a1a1a)); mm.position.set(0.05,-0.35,0); mm.rotation.z = -0.08; g.add(mm);
    const mw = new THREE.Mesh(mGeo, wireMat(0xff1a3e, 0.6)); mw.position.set(0.05,-0.35,0); mw.rotation.z = -0.08; g.add(mw);
    const sGeo = new THREE.BoxGeometry(0.48, 0.14, 0.13);
    const sm = new THREE.Mesh(sGeo, solidMat(0x141414)); sm.position.x = -0.9; g.add(sm);
    const rdsGeo = new THREE.BoxGeometry(0.24, 0.09, 0.09);
    const rds = new THREE.Mesh(rdsGeo, glowMat(0x4466ff)); rds.position.set(0.2,0.17,0); g.add(rds);
    return g;
  }

  /* Desert Eagle */
  function buildDeagle() {
    const g = new THREE.Group();
    const slGeo = new THREE.BoxGeometry(0.96, 0.22, 0.16);
    const sl = new THREE.Mesh(slGeo, solidMat(0x111111)); sl.position.x = 0.04; g.add(sl);
    const slw = new THREE.Mesh(slGeo, wireMat(0xff1a3e, 0.4)); slw.position.x = 0.04; g.add(slw);
    const tGeo = new THREE.CylinderGeometry(0.05, 0.048, 0.2, 8);
    const tm = new THREE.Mesh(tGeo, solidMat(0x080808)); tm.rotation.z = Math.PI/2; tm.position.x = 0.57; g.add(tm);
    const tw = new THREE.Mesh(tGeo, wireMat(0xff4444, 0.5)); tw.rotation.z = Math.PI/2; tw.position.x = 0.57; g.add(tw);
    const frGeo = new THREE.BoxGeometry(0.75, 0.18, 0.155);
    const fr = new THREE.Mesh(frGeo, solidMat(0x0d0d1a)); fr.position.y = -0.12; g.add(fr);
    const grGeo = new THREE.BoxGeometry(0.18, 0.45, 0.14);
    const grm = new THREE.Mesh(grGeo, solidMat(0x1a1a1a)); grm.position.set(-0.35,-0.28,0); grm.rotation.z = 0.12; g.add(grm);
    const grw = new THREE.Mesh(grGeo, wireMat(0xff1a3e, 0.55)); grw.position.set(-0.35,-0.28,0); grw.rotation.z = 0.12; g.add(grw);
    const sGeo = new THREE.BoxGeometry(0.04, 0.06, 0.18);
    const sight = new THREE.Mesh(sGeo, glowMat(0xff4444)); sight.position.set(-0.38,0.16,0); g.add(sight);
    return g;
  }

  /* Knife */
  function buildKnife() {
    const g = new THREE.Group();
    const pts = [new THREE.Vector3(-0.8,0,0),new THREE.Vector3(0,0.06,0),new THREE.Vector3(0.7,0.02,0),new THREE.Vector3(0.85,0,0)];
    const blGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 30, 0.022, 6);
    g.add(new THREE.Mesh(blGeo, solidMat(0x111111)));
    g.add(new THREE.Mesh(blGeo, wireMat(0xff1a3e, 0.5)));
    const gdGeo = new THREE.BoxGeometry(0.04, 0.22, 0.06);
    const gd = new THREE.Mesh(gdGeo, wireMat(0xff4444, 0.7)); gd.position.x = -0.82; g.add(gd);
    const hGeo = new THREE.CylinderGeometry(0.04, 0.038, 0.35, 8);
    const hm = new THREE.Mesh(hGeo, solidMat(0x1a1a1a)); hm.rotation.z = Math.PI/2; hm.position.x = -1.0; g.add(hm);
    const hw = new THREE.Mesh(hGeo, wireMat(0x882222, 0.5)); hw.rotation.z = Math.PI/2; hw.position.x = -1.0; g.add(hw);
    return g;
  }

  const weapons = [buildSniper(), buildM4(), buildDeagle(), buildKnife()];
  const weaponNames = ["AWM SNIPER", "M4A1 ASSAULT", "DESERT EAGLE", "COMBAT KNIFE"];
  let cur = 0;
  weapons.forEach((w,i) => { w.visible = (i===0); scene.add(w); });

  const ringGeo = new THREE.TorusGeometry(1.55, 0.008, 3, 80);
  const ring1 = new THREE.Mesh(ringGeo, wireMat(0xff1a3e, 0.22)); ring1.rotation.x = 0.5; scene.add(ring1);
  const ring2Geo = new THREE.TorusGeometry(1.85, 0.006, 3, 80);
  const ring2 = new THREE.Mesh(ring2Geo, wireMat(0x4444ff, 0.15)); ring2.rotation.x = -0.3; ring2.rotation.y = 0.8; scene.add(ring2);

  const sparklePts = [];
  for (let i = 0; i < 120; i++) {
    sparklePts.push((Math.random()-0.5)*6, (Math.random()-0.5)*4, (Math.random()-0.5)*3);
  }
  const sparkGeo = new THREE.BufferGeometry();
  sparkGeo.setAttribute("position", new THREE.Float32BufferAttribute(sparklePts, 3));
  const sparkMat = new THREE.PointsMaterial({ color: 0xff3355, size: 0.025, transparent: true, opacity: 0.7 });
  scene.add(new THREE.Points(sparkGeo, sparkMat));

  let mX = 0, mY = 0, tRX = 0, tRY = 0;
  document.addEventListener("mousemove", e => {
    mX = (e.clientX/window.innerWidth - 0.5) * 2;
    mY = (e.clientY/window.innerHeight - 0.5) * 2;
  });

  function resize() {
    const wrap = document.getElementById("hero-image-wrap");
    const w = wrap ? wrap.clientWidth || 520 : 520;
    const h = wrap ? wrap.clientHeight || 480 : 480;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  window.addEventListener("resize", resize);

  let switchTimer = 0;
  const nameEl = document.getElementById("gun-name-cycle");
  function switchWeapon() {
    weapons[cur].visible = false;
    cur = (cur + 1) % weapons.length;
    weapons[cur].visible = true;
    if (nameEl) {
      nameEl.style.opacity = "0";
      setTimeout(() => { nameEl.textContent = weaponNames[cur]; nameEl.style.opacity = "1"; }, 200);
    }
  }

  let t = 0, last = performance.now();
  function animate() {
    requestAnimationFrame(animate);
    const now = performance.now();
    const dt = now - last; last = now; t += dt * 0.001;
    switchTimer += dt;
    if (switchTimer >= 4500) { switchTimer = 0; switchWeapon(); }
    tRY += (mX * 0.35 - tRY) * 0.06;
    tRX += (-mY * 0.2 - tRX) * 0.06;
    const w = weapons[cur];
    w.rotation.y = tRY + Math.sin(t * 0.5) * 0.12;
    w.rotation.x = tRX + Math.sin(t * 0.35) * 0.06;
    w.position.y = Math.sin(t * 0.7) * 0.08;
    ring1.rotation.z = t * 0.25;
    ring2.rotation.z = -t * 0.18;
    ring2.rotation.x = Math.sin(t * 0.3) * 0.4;
    sparkMat.opacity = 0.4 + Math.sin(t * 1.2) * 0.3;
    redLight.intensity = 6 + Math.sin(t * 2.1) * 2.5;
    redLight.position.x = Math.cos(t * 0.8) * 2.5;
    redLight.position.y = Math.sin(t * 0.6) * 1.5;
    renderer.render(scene, camera);
  }

  function tryStart() {
    if (document.body.classList.contains("intro-completed")) { resize(); animate(); }
    else setTimeout(tryStart, 200);
  }
  tryStart();
})();
