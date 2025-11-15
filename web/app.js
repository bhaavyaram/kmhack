import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf8f8f8);

const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.1, 1000);
camera.position.set(10, 12, 10);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(devicePixelRatio);
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

// Lights
scene.add(new THREE.AmbientLight(0xffffff, 0.8));
const light = new THREE.DirectionalLight(0xffffff, 0.7);
light.position.set(10, 20, 10);
light.castShadow = true;
scene.add(light);
scene.add(new THREE.GridHelper(30, 30));

// Materials
const wallMat = new THREE.MeshStandardMaterial({ color: 0xcccccc });
const floorMat = new THREE.MeshStandardMaterial({ color: 0xf5f5f5 });
const edgeMat = new THREE.LineBasicMaterial({ color: 0x000000 });

function addEdges(mesh) {
  const edges = new THREE.EdgesGeometry(mesh.geometry);
  const line = new THREE.LineSegments(edges, edgeMat);
  mesh.add(line);
}

// Build
function build(data) {
  const walls = data.walls || [];
  const rooms = data.rooms || [];

  // Clear
  scene.children = scene.children.filter(o => 
    o.type.includes('Light') || o.type === 'GridHelper'
  );

  // Center
  let xs = [], zs = [];
  walls.forEach(w => { xs.push(w.from[0], w.to[0]); zs.push(w.from[1], w.to[1]); });
  if (xs.length === 0) rooms.forEach(r => { xs.push(r.position[0], r.position[0]+r.width); zs.push(r.position[1], r.position[1]+r.depth); });
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
  const cz = (Math.min(...zs) + Math.max(...zs)) / 2;

  // Rooms
  rooms.forEach(r => {
    const geom = new THREE.PlaneGeometry(r.width, r.depth);
    const mesh = new THREE.Mesh(geom, floorMat);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set(r.position[0] - cx, 0.01, r.position[1] - cz);
    mesh.receiveShadow = true;
    scene.add(mesh);
  });

  // Walls
  walls.forEach(w => {
    const x1 = w.from[0] - cx, z1 = w.from[1] - cz;
    const x2 = w.to[0] - cx, z2 = w.to[1] - cz;
    const len = Math.hypot(x2 - x1, z2 - z1);
    const wall = new THREE.Mesh(
      new THREE.BoxGeometry(len, 2.8, 0.1),
      wallMat
    );
    wall.position.set((x1 + x2) / 2, 1.4, (z1 + z2) / 2);
    wall.rotation.y = Math.atan2(z2 - z1, x2 - x1);
    wall.castShadow = wall.receiveShadow = true;
    addEdges(wall);
    scene.add(wall);
  });
}

// Upload
document.getElementById("fileInput").onchange = async e => {
  const file = e.target.files[0];
  if (!file) return;
  document.getElementById("status").textContent = "Processing...";

  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/extract", { method: "POST", body: form });
  const data = await res.json();
  build(data);
  document.getElementById("status").textContent = "Done!";
};

// Load static
fetch("./floorplan.json?" + Date.now())
  .then(r => r.json())
  .then(build)
  .catch(() => {});

// Resize & Animate
window.addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

(function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
})();