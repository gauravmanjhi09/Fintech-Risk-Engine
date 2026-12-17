import * as THREE from "three";

const canvas = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  alpha: true,
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x0b0b0b, 0.05);
const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);

const N = 70,
  SIZE = 26; // lower N (e.g. 45) if your laptop stutters
const geo = new THREE.PlaneGeometry(SIZE, SIZE, N, N);
geo.rotateX(-Math.PI / 2);
const lineMat = new THREE.MeshBasicMaterial({
  color: 0xd4ff3f,
  wireframe: true,
  transparent: true,
  opacity: 0.2,
});
const dotMat = new THREE.PointsMaterial({
  color: 0xf4f4f0,
  size: 0.045,
  transparent: true,
  opacity: 0.5,
});
const surface = new THREE.Group();
surface.add(new THREE.Mesh(geo, lineMat), new THREE.Points(geo, dotMat));
scene.add(surface);

const MOODS = {
  CALM: { color: new THREE.Color(0xd4ff3f), amp: 0.7 },
  ELEVATED: { color: new THREE.Color(0xff8a5b), amp: 1.3 },
  STRESSED: { color: new THREE.Color(0xff2da8), amp: 2.3 },
};
const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let amp = MOODS.CALM.amp;
const mouse = { x: 0, y: 0 };
window.addEventListener("mousemove", (e) => {
  mouse.x = e.clientX / innerWidth - 0.5;
  mouse.y = e.clientY / innerHeight - 0.5;
});

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resize);
resize();

const pos = geo.attributes.position;
function height(x, z, t, a) {
  const ripple = Math.sin(x * 0.45 + t) * Math.cos(z * 0.38 + t * 0.7);
  const swell = Math.sin(x * 0.18 - t * 0.4 + z * 0.12) * 0.8;
  const peak = Math.exp(-((x - 3) ** 2 + (z + 2) ** 2) / 18) * 1.6; // a "shock" at one point
  return (ripple * 0.6 + swell * 0.5 + peak) * a;
}

const clock = new THREE.Clock();
function frame() {
  const t = reduce ? 0 : clock.getElapsedTime() * 0.6;
  const mood = MOODS[window.__mood] || MOODS.CALM;

  const boost = { LOW: 1, MEDIUM: 1.15, HIGH: 1.4 }[window.__mrisk] || 1;
  amp += (mood.amp * boost - amp) * 0.03;

  //   amp += (mood.amp - amp) * 0.03; // ease towards the current mood
  //   lineMat.color.lerp(mood.color, 0.04);

  for (let i = 0; i < pos.count; i++) {
    pos.setY(i, height(pos.getX(i), pos.getZ(i), t, amp));
  }
  pos.needsUpdate = true;

  const scroll = Math.min(
    1,
    scrollY / Math.max(1, document.body.scrollHeight - innerHeight),
  );
  camera.position.set(
    mouse.x * 2.2,
    4.2 - scroll * 2.2 - mouse.y * 1.2,
    11 - scroll * 5,
  );
  camera.lookAt(0, 0, 0);
  surface.rotation.y = scroll * 0.9 + mouse.x * 0.12;

  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
frame();
