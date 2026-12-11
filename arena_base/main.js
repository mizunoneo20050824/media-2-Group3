import * as THREE from "three";
import { OrbitControls } from
  "https://cdn.jsdelivr.net/npm/three@0.180.0/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from
  "https://cdn.jsdelivr.net/npm/three@0.180.0/examples/jsm/loaders/GLTFLoader.js";
import { DRACOLoader } from
  "https://cdn.jsdelivr.net/npm/three@0.180.0/examples/jsm/loaders/DRACOLoader.js";
import { seatLayouts } from "./seat-layouts.js";

const MODEL_URL = "./test.glb";
const MAP_URL = "./national_stadium_seat_blocks.svg";
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf0f3f7);

const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.1, 2000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.minDistance = 4;
controls.maxDistance = 500;
controls.zoomSpeed = 1.5;
const seatMap = document.querySelector("#seat-map-container");
const seatViewBack = document.querySelector("#seat-view-back");
const orbitControls = document.querySelector("#orbit-controls");
const orbitToggle = document.querySelector("#orbit-toggle");
const spectatorToggle = document.querySelector("#spectator-toggle");
const heightControls = document.querySelector("#height-controls");
const myHeightSlider = document.querySelector("#my-height-slider");
const myHeightValue = document.querySelector("#my-height-value");
const spectatorHeightSlider = document.querySelector("#spectator-height-slider");
const spectatorHeightValue = document.querySelector("#spectator-height-value");
const orbitHint = document.querySelector("#orbit-hint");

let model = null;
let mapSvg = "";
let arenaReady = false;
let seatView = false;
let orbitMode = true;
let showSpectators = true;
let currentSeatIndex = null;
let myHeightCm = 165;
let spectatorHeightCm = 165;
let baseSeatFloorY = 0;

let pointerDown = false;
let lastPointerX = 0;
let lastPointerY = 0;
let yaw = 0;
let pitch = 0;
let activeBlock = null;
let moveStartPosition = new THREE.Vector3();
let moveStartTarget = new THREE.Vector3();
let seatPosition = new THREE.Vector3();
let seatTarget = new THREE.Vector3();
let moveStartedAt = 0;
let movingToSeat = false;
let activeTier = null;
let seatMeshes = [];
const seatMeta = [];
const tierBlocksMap = { T1: [], T2: [], T3: [] };
const svgBlockAngles = { T1: [], T2: [], T3: [] };
const blockClusterMap = new Map();
let activeBlockBounds = null;
let activeBlockCluster = null;
const raycaster = new THREE.Raycaster();
const downDir = new THREE.Vector3(0, -1, 0);

// ==========================================
// 全座席の実際の3D椅子中心座標キャッシュ（空間ハッシュ）
// ==========================================
const CHAIR_CELL_SIZE = 2.0; // 2m四方セル
const chairSpatialHash = new Map(); // cellKey -> Array<{ x, y, z, yaw, tierId }>
let totalExtractedChairs = 0;

function chairCellKey(ix, iz) {
  return ((ix + 512) & 0xFFFF) | (((iz + 512) & 0xFFFF) << 16);
}

function addChairToSpatialHash(chair) {
  const ix = Math.floor(chair.x / CHAIR_CELL_SIZE);
  const iz = Math.floor(chair.z / CHAIR_CELL_SIZE);
  const key = chairCellKey(ix, iz);
  let bucket = chairSpatialHash.get(key);
  if (!bucket) {
    bucket = [];
    chairSpatialHash.set(key, bucket);
  }
  bucket.push(chair);
  totalExtractedChairs++;
}

// 1つのメッシュ（または椅子1脚）から3D椅子の中心座標と向きを抽出
function extractChairsFromTierMeshes(tierMeshesMap) {
  chairSpatialHash.clear();
  totalExtractedChairs = 0;

  const vA = new THREE.Vector3();
  const vB = new THREE.Vector3();
  const vC = new THREE.Vector3();
  const vTmp = new THREE.Vector3();
  const cross = new THREE.Vector3();
  const ab = new THREE.Vector3();
  const ac = new THREE.Vector3();

  for (const tierId of ["T1", "T2", "T3"]) {
    const meshes = tierMeshesMap[tierId];
    if (!meshes || meshes.length === 0) continue;

    for (const m of meshes) {
      const pos = m.geometry?.attributes?.position;
      if (!pos || pos.count === 0) continue;
      m.updateWorldMatrix(true, false);
      const mat = m.matrixWorld;
      const idx = m.geometry.index;

      // 1) バウンディングボックスが1脚分（幅・奥行が1.2m未満）の独立メッシュの場合
      if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
      const bb = m.geometry.boundingBox.clone().applyMatrix4(mat);
      const sizeX = bb.max.x - bb.min.x;
      const sizeZ = bb.max.z - bb.min.z;
      if (sizeX < 1.2 && sizeZ < 1.2 && sizeX > 0.15 && sizeZ > 0.15) {
        const cx = (bb.min.x + bb.max.x) * 0.5;
        const cz = (bb.min.z + bb.max.z) * 0.5;
        const topY = bb.max.y;
        addChairToSpatialHash({
          x: cx,
          y: topY,
          z: cz,
          yaw: Math.atan2(-cx, -cz),
          tierId
        });
        continue;
      }

      // 2) 結合メッシュの場合：水平な面（座面・背もたれ上端ポリゴン）の重心から椅子1脚ごとの座標を抽出
      const triCount = idx ? Math.floor(idx.count / 3) : Math.floor(pos.count / 3);
      if (triCount === 0) continue;

      // 局所セル（0.38mグリッド）で同一椅子のポリゴンを統合し、椅子1脚1座標に集約
      const localChairMap = new Map();
      const subCell = 0.38;

      for (let t = 0; t < triCount; t++) {
        const i0 = idx ? idx.getX(t * 3) : t * 3;
        const i1 = idx ? idx.getX(t * 3 + 1) : t * 3 + 1;
        const i2 = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;

        vA.fromBufferAttribute(pos, i0).applyMatrix4(mat);
        vB.fromBufferAttribute(pos, i1).applyMatrix4(mat);
        vC.fromBufferAttribute(pos, i2).applyMatrix4(mat);

        ab.subVectors(vB, vA);
        ac.subVectors(vC, vA);
        cross.crossVectors(ab, ac);
        const area2 = cross.length();
        if (area2 < 1e-6) continue;

        // 上向きポリゴン（ny > 0.75：座面または背もたれ上端）のみ対象
        const ny = cross.y / area2;
        if (ny < 0.75) continue;

        const cx = (vA.x + vB.x + vC.x) / 3;
        const cy = (vA.y + vB.y + vC.y) / 3;
        const cz = (vA.z + vB.z + vC.z) / 3;

        const gx = Math.floor(cx / subCell);
        const gy = Math.floor(cy / 0.35);
        const gz = Math.floor(cz / subCell);
        const lKey = `${gx}_${gy}_${gz}`;

        let entry = localChairMap.get(lKey);
        if (!entry) {
          entry = { sumX: 0, sumZ: 0, maxY: -Infinity, minY: Infinity, weight: 0 };
          localChairMap.set(lKey, entry);
        }
        entry.sumX += cx * area2;
        entry.sumZ += cz * area2;
        if (cy > entry.maxY) entry.maxY = cy;
        if (cy < entry.minY) entry.minY = cy;
        entry.weight += area2;
      }

      for (const entry of localChairMap.values()) {
        if (entry.weight <= 0) continue;
        const cx = entry.sumX / entry.weight;
        const cz = entry.sumZ / entry.weight;
        // レイキャスト基準（背もたれ上端基準）と揃えるため、最高面を基準高さに採用
        const hitRefY = entry.maxY;
        const radial = Math.hypot(cx, cz) || 1;
        // 椅子中心（背もたれより約14cm内側＝ピッチ寄り）へ座面中心を微補正
        const seatCenterX = cx + (-cx / radial) * 0.14;
        const seatCenterZ = cz + (-cz / radial) * 0.14;

        addChairToSpatialHash({
          x: seatCenterX,
          y: hitRefY,
          z: seatCenterZ,
          yaw: Math.atan2(-seatCenterX, -seatCenterZ),
          tierId
        });
      }
    }
  }
}

function getEyeHeightOffset(heightCm) {
  return 0.60 + (heightCm - 165) * 0.0052;
}

const tiers = {
  T1: { id: "T1", label: "下段", innerX: 43, innerZ: 75, outerX: 73, outerZ: 112, y: 2.0,  rise: 1.1,  rayMinY: 0,    rayMaxY: 11.5 },
  T2: { id: "T2", label: "中段", innerX: 60, innerZ: 60, outerX: 83, outerZ: 122, y: 13.0, rise: 1.45, rayMinY: 11.5, rayMaxY: 22.2 },
  T3: { id: "T3", label: "上段", innerX: 70, innerZ: 70, outerX: 97, outerZ: 130, y: 23.0, rise: 2.7,  rayMinY: 21.0, rayMaxY: 42.0 }
};

scene.add(new THREE.HemisphereLight(0xffffff, 0x88909a, 2));
const keyLight = new THREE.DirectionalLight(0xffffff, 2.5);
keyLight.position.set(-80, 120, 90);
scene.add(keyLight);

const spectatorGroup = new THREE.Group();
scene.add(spectatorGroup);

const spectatorTorsoGeo = new THREE.CylinderGeometry(0.16, 0.19, 0.50, 10);
spectatorTorsoGeo.scale(1.22, 1.0, 0.65);
spectatorTorsoGeo.translate(0, 0.25, 0);

const spectatorHeadGeo = new THREE.SphereGeometry(0.105, 12, 12);
spectatorHeadGeo.scale(0.92, 1.08, 0.98);
spectatorHeadGeo.translate(0, 0.615, 0.01);

const spectatorTorsoMat = new THREE.MeshStandardMaterial({
  roughness: 0.85,
  metalness: 0.05
});
const spectatorHeadMat = new THREE.MeshStandardMaterial({
  color: 0xffffff,
  roughness: 0.75,
  metalness: 0.05
});

let currentSpectatorSlots = [];
const SPECTATOR_PALETTE = [0x1e293b, 0x334155, 0x475569, 0x1d4ed8, 0xb91c1c, 0x0f172a];

function clearSpectatorMeshes() {
  while (spectatorGroup.children.length > 0) {
    spectatorGroup.remove(spectatorGroup.children[0]);
  }
}

function applySpectatorScaleAndRender() {
  clearSpectatorMeshes();
  spectatorGroup.visible = showSpectators && seatView;
  if (!spectatorGroup.visible || currentSpectatorSlots.length === 0) return;

  const count = currentSpectatorSlots.length;
  const torsoInst = new THREE.InstancedMesh(spectatorTorsoGeo, spectatorTorsoMat, count);
  const headInst = new THREE.InstancedMesh(spectatorHeadGeo, spectatorHeadMat, count);

  const scaleRatio = spectatorHeightCm / 165;
  const headTopOffsetFromHit = 0.89 * scaleRatio - 0.17;
  const heightScale = headTopOffsetFromHit / 0.72;

  const dummy = new THREE.Object3D();
  const color = new THREE.Color();

  for (let i = 0; i < count; i++) {
    const slot = currentSpectatorSlots[i];
    dummy.position.set(slot.x, slot.y, slot.z);
    dummy.rotation.set(0, slot.yaw, 0);
    dummy.scale.set(1.0, heightScale, 1.0);
    dummy.updateMatrix();

    torsoInst.setMatrixAt(i, dummy.matrix);
    headInst.setMatrixAt(i, dummy.matrix);

    color.setHex(slot.colorHex);
    torsoInst.setColorAt(i, color);
  }

  torsoInst.instanceMatrix.needsUpdate = true;
  headInst.instanceMatrix.needsUpdate = true;
  if (torsoInst.instanceColor) torsoInst.instanceColor.needsUpdate = true;

  spectatorGroup.add(torsoInst);
  spectatorGroup.add(headInst);
}

// 空間ハッシュから自分の席の前方10m以内にある「実際の3D椅子座標」を瞬時検索（レイキャスト0回）
function buildFrontSpectatorsForSeat(seatPos, tier) {
  currentSpectatorSlots = [];
  if (!seatPos || !tier || totalExtractedChairs === 0) {
    clearSpectatorMeshes();
    return;
  }

  const viewerBaseY = baseSeatFloorY;
  const radialDist = Math.hypot(seatPos.x, seatPos.z);
  if (radialDist < 1) return;

  // ピッチ中心（0,0）方向を前方ベクトルとする
  const forwardX = -seatPos.x / radialDist;
  const forwardZ = -seatPos.z / radialDist;
  const rightX = -forwardZ;
  const rightZ = forwardX;

  const maxDist = 10.5;
  const minCellX = Math.floor((seatPos.x - maxDist) / CHAIR_CELL_SIZE);
  const maxCellX = Math.floor((seatPos.x + maxDist) / CHAIR_CELL_SIZE);
  const minCellZ = Math.floor((seatPos.z - maxDist) / CHAIR_CELL_SIZE);
  const maxCellZ = Math.floor((seatPos.z + maxDist) / CHAIR_CELL_SIZE);

  // 同一椅子の重複配置を防ぐための近接フィルタ
  const placed = [];
  const minChairDistSq = 0.36 * 0.36;

  for (let ix = minCellX; ix <= maxCellX; ix++) {
    for (let iz = minCellZ; iz <= maxCellZ; iz++) {
      const bucket = chairSpatialHash.get(chairCellKey(ix, iz));
      if (!bucket) continue;

      for (let k = 0; k < bucket.length; k++) {
        const chair = bucket[k];
        if (chair.tierId !== tier.id) continue;

        const dx = chair.x - seatPos.x;
        const dz = chair.z - seatPos.z;
        const distSq = dx * dx + dz * dz;
        if (distSq > maxDist * maxDist || distSq < 0.35 * 0.35) continue;

        // 自分の席より前方（ピッチ側）の椅子のみ対象
        const fwd = dx * forwardX + dz * forwardZ;
        if (fwd < 0.35) continue;

        // 視野角（左右約55度以内）に入る前方座席のみ表示
        const side = Math.abs(dx * rightX + dz * rightZ);
        if (side > fwd * 1.35 + 1.2) continue;

        // 高さは自分の座面より下〜同列付近（上限+0.15m、下限-6.0m）
        const dy = chair.y - viewerBaseY;
        if (dy > 0.15 || dy < -6.0) continue;

        // 既に追加された椅子と近すぎる重複を除外
        let isDup = false;
        for (let p = 0; p < placed.length; p++) {
          const pdx = placed[p].x - chair.x;
          const pdz = placed[p].z - chair.z;
          if (pdx * pdx + pdz * pdz < minChairDistSq && Math.abs(placed[p].y - chair.y) < 0.25) {
            isDup = true;
            break;
          }
        }
        if (isDup) continue;

        placed.push(chair);
        const colorIdx = Math.abs(Math.round(chair.x * 7 + chair.z * 13 + chair.y * 5)) % SPECTATOR_PALETTE.length;
        currentSpectatorSlots.push({
          x: chair.x,
          y: chair.y,
          z: chair.z,
          yaw: chair.yaw,
          colorHex: SPECTATOR_PALETTE[colorIdx]
        });
      }
    }
  }

  applySpectatorScaleAndRender();
}

function normalizeAngleDiff(a, b) {
  let d = a - b;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
}

function updateControlsUi() {
  orbitToggle.textContent = `回転操作: ${orbitMode ? "ON" : "OFF"}`;
  orbitToggle.setAttribute("aria-pressed", String(orbitMode));
  orbitToggle.disabled = !arenaReady || seatView;

  spectatorToggle.textContent = `前方観客：${showSpectators ? "ON" : "OFF"}`;
  spectatorToggle.setAttribute("aria-pressed", String(showSpectators));
  spectatorToggle.disabled = !arenaReady;

  heightControls.hidden = !seatView;
  orbitHint.hidden = !orbitMode || seatView;
  controls.enabled = arenaReady && orbitMode && !seatView && !movingToSeat;
}

function loadMap() {
  fetch(MAP_URL)
    .then((response) => {
      if (!response.ok) throw new Error(`座席図の読み込みに失敗しました: ${response.status}`);
      return response.text();
    })
    .then((svg) => {
      mapSvg = svg;
      showOverview();
    })
    .catch((error) => showMapError(error));
}

function showMapError(error) {
  console.error(error);
  seatMap.hidden = false;
  seatMap.textContent = error.message;
}

function linkSvgTo3dBlocks() {
  for (const tierId of ["T1", "T2", "T3"]) {
    const svgList = svgBlockAngles[tierId];
    const clusters = tierBlocksMap[tierId];
    if (!svgList.length || !clusters.length) continue;

    const sortedSvg = [...svgList].sort((a, b) => a.angle - b.angle);
    const sorted3d = [...clusters].sort((a, b) => a.center - b.center);

    if (sortedSvg.length === sorted3d.length) {
      const n = sortedSvg.length;
      let bestShift = 0;
      let bestErr = Infinity;
      for (let shift = 0; shift < n; shift++) {
        let err = 0;
        for (let i = 0; i < n; i++) {
          err += Math.abs(normalizeAngleDiff(sorted3d[(i + shift) % n].center, sortedSvg[i].angle));
        }
        if (err < bestErr) {
          bestErr = err;
          bestShift = shift;
        }
      }
      for (let i = 0; i < n; i++) {
        blockClusterMap.set(String(sortedSvg[i].id), sorted3d[(i + bestShift) % n]);
      }
    } else {
      for (const s of sortedSvg) {
        let best = sorted3d[0];
        let bestDist = Infinity;
        for (const c of sorted3d) {
          const d = Math.abs(normalizeAngleDiff(c.center, s.angle));
          if (d < bestDist) {
            bestDist = d;
            best = c;
          }
        }
        blockClusterMap.set(String(s.id), best);
      }
    }
  }
}

function showOverview() {
  seatView = false;
  movingToSeat = false;
  activeBlock = null;
  currentSeatIndex = null;
  currentSpectatorSlots = [];
  clearSpectatorMeshes();
  spectatorGroup.visible = false;

  seatMap.classList.remove("is-detail");
  seatMap.hidden = false;
  seatViewBack.hidden = true;
  seatMap.innerHTML = mapSvg;
  const svg = seatMap.querySelector("svg");
  const centerX = 556;
  const centerY = 383;
  const scaleMap = {
    T1: { z: 0.355, x: 0.340 },
    T2: { z: 0.340, x: 0.315 },
    T3: { z: 0.325, x: 0.290 },
  };
  svgBlockAngles.T1 = [];
  svgBlockAngles.T2 = [];
  svgBlockAngles.T3 = [];

  seatMap.querySelectorAll("[data-block]").forEach((block) => {
    const blockId = block.dataset.block;
    const tierId = block.dataset.tier || `T${String(blockId)[0]}`;
    const bounds = block.getBBox();
    const localCenter = new DOMPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
    const point = localCenter.matrixTransform(
      svg.getScreenCTM().inverse().multiply(block.getScreenCTM())
    );
    const sc = scaleMap[tierId] || scaleMap.T3;
    let ang = Math.atan2((point.x - centerX) * sc.z, (point.y - centerY) * sc.x);
    if (ang < 0) ang += Math.PI * 2;
    if (svgBlockAngles[tierId]) {
      svgBlockAngles[tierId].push({ id: blockId, angle: ang });
    }

    const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
    label.setAttribute("class", "block-label");
    label.setAttribute("x", point.x);
    label.setAttribute("y", point.y);
    label.setAttribute("transform", `translate(0 ${point.y * 2}) scale(1 -1)`);
    label.setAttribute("text-anchor", "middle");
    label.setAttribute("dominant-baseline", "central");
    label.textContent = blockId;
    svg.appendChild(label);

    const star = document.createElementNS("http://www.w3.org/2000/svg", "text");
    star.setAttribute("class", "block-star");
    star.setAttribute("x", point.x);
    star.setAttribute("y", point.y);
    star.setAttribute("transform", `translate(0 ${point.y * 2}) scale(1 -1)`);
    star.setAttribute("text-anchor", "middle");
    star.setAttribute("dominant-baseline", "central");
    star.textContent = "★";
    svg.appendChild(star);
    svg.appendChild(label);

    const showStar = () => star.classList.add("visible");
    const hideStar = () => star.classList.remove("visible");
    block.addEventListener("pointerenter", showStar);
    block.addEventListener("pointerleave", hideStar);
    block.addEventListener("focus", showStar);
    block.addEventListener("blur", hideStar);
  });
  seatMap.querySelectorAll("[data-block]").forEach((block) => {
    block.addEventListener("click", () => showBlock(block.dataset.block, block));
    block.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        showBlock(block.dataset.block, block);
      }
    });
  });
  linkSvgTo3dBlocks();
  updateControlsUi();
}

function showBlock(blockId, blockElement) {
  activeBlock = blockId;
  seatMap.querySelectorAll(".block.selected").forEach((element) => element.classList.remove("selected"));
  blockElement.classList.add("selected");
  const tierId = blockElement.dataset.tier || `T${String(blockId)[0]}`;
  const tier = tiers[tierId] || tiers.T1;
  activeTier = tier;
  const bounds = blockElement.getBBox();
  const svg = blockElement.ownerSVGElement;
  const centerX = 556;
  const centerY = 383;
  const scaleMap = {
    T1: { z: 0.355, x: 0.340 },
    T2: { z: 0.340, x: 0.315 },
    T3: { z: 0.325, x: 0.290 },
  };
  const scaleZ = (scaleMap[tierId] || scaleMap.T3).z;
  const scaleX = (scaleMap[tierId] || scaleMap.T3).x;
  const ctm = svg.getScreenCTM().inverse().multiply(blockElement.getScreenCTM());
  const blockCenter = new DOMPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2).matrixTransform(ctm);
  const sectorIndex = Math.atan2((blockCenter.x - centerX) * scaleZ, (blockCenter.y - centerY) * scaleX);

  activeBlockCluster = blockClusterMap.get(String(blockId)) || null;
  if (activeBlockCluster) {
    activeBlockBounds = activeBlockCluster;
  } else {
    let diffs = [];
    if (typeof blockElement.getTotalLength === "function") {
      const totalLen = blockElement.getTotalLength();
      const samples = 24;
      for (let s = 0; s < samples; s++) {
        const p = blockElement.getPointAtLength((totalLen * s) / samples);
        const pt = new DOMPoint(p.x, p.y).matrixTransform(ctm);
        diffs.push(normalizeAngleDiff(Math.atan2((pt.x - centerX) * scaleZ, (pt.y - centerY) * scaleX), sectorIndex));
      }
    } else {
      diffs = [-(Math.PI / 180) * 2.2, (Math.PI / 180) * 2.2];
    }
    const minDiff = Math.min(...diffs) * 0.88;
    const maxDiff = Math.max(...diffs) * 0.88;
    activeBlockBounds = { minAngle: sectorIndex + minDiff, maxAngle: sectorIndex + maxDiff, center: sectorIndex };
  }

  const seatLayout = seatLayouts[String(blockId)];
  if (seatLayout) {
    showCustomBlock(blockId, seatLayout, tier, sectorIndex);
    return;
  }
  const rowCount = 5;
  const seatCount = 8;
  const markers = [];
  for (let row = 0; row < rowCount; row++) {
    for (let col = 0; col < seatCount; col++) {
      const index = row * seatCount + col;
      const x = 90 + col * 74;
      const y = 100 + row * 82;
      const rowT = rowCount > 1 ? row / (rowCount - 1) : 0.5;
      const colRatio = seatCount > 1 ? col / (seatCount - 1) : 0.5;
      const theta = seatTheta(sectorIndex, col, seatCount, rowT, colRatio);
      const t = 0.2 + row * 0.15;
      const radii = seatRadii(tier, t);
      const position = new THREE.Vector3(radii.x * Math.cos(theta), tier.y + row * tier.rise, radii.z * Math.sin(theta));
      markers.push(`<g class="seat-choice" data-seat-index="${index}" tabindex="0" role="button" aria-label="${row + 1}列 ${col + 1}番"><circle cx="${x}" cy="${y}" r="18"/><text x="${x}" y="${y + 1}">${col + 1}</text><title>${row + 1}列 ${col + 1}番</title></g>`);
      seatPositions[index] = position;
      seatMeta[index] = { blockAngle: sectorIndex, colRatio, theta, t: rowT };
    }
  }
  seatMap.classList.add("is-detail");
  seatMap.innerHTML = `<div class="seat-map-header"><button class="map-back" type="button">ブロック図へ戻る</button><strong>${blockId} の座席</strong><span>${rowCount}列・${seatCount}席（試作）</span></div><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 540" role="group" aria-label="${blockId} 座席図"><style>.seat-choice circle{fill:#9ec5e8;stroke:#315878;stroke-width:2;cursor:pointer}.seat-choice:hover circle,.seat-choice:focus circle{fill:#f39b52}.seat-choice text{font:700 12px system-ui,sans-serif;fill:#20384c;text-anchor:middle;dominant-baseline:middle;pointer-events:none}.row-label{font:14px system-ui,sans-serif;fill:#586b7b;text-anchor:end;dominant-baseline:middle}</style><text x="350" y="38" text-anchor="middle" font-family="system-ui" font-weight="700">フィールド側</text>${Array.from({ length: rowCount }, (_, row) => `<text class="row-label" x="62" y="${101 + row * 82}">${row + 1}列</text>`).join("")}${markers.join("")}</svg>`;
  seatMap.querySelector(".map-back").addEventListener("click", showOverview);
  seatMap.querySelectorAll("[data-seat-index]").forEach((seat) => {
    seat.addEventListener("click", () => enterSeat(Number(seat.dataset.seatIndex)));
    seat.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") enterSeat(Number(seat.dataset.seatIndex));
    });
  });
  updateControlsUi();
}

function showCustomBlock(blockId, layout, tier, sectorIndex) {
  const rowCount = layout.rowSeatCounts.length;
  const svgWidth = 1000;
  const grayRectY = layout.grayRectY ?? 55;
  const grayRectHeight = layout.grayRectHeight ?? 1140;
  const svgHeight = layout.svgHeight || (layout.grayRectHeight
    ? grayRectY + grayRectHeight + 55
    : layout.grayBottomY
      ? layout.grayBottomY + 55
      : 1220);
  const seatWidth = layout.seatWidth || 30;
  const seatHeight = 32;
  const colGap = layout.seatGap ?? 7;
  const rowGap = 16;
  const markers = [];
  let index = 0;

  const wheelchairIds = layout.wheelchairIdsFromRight || [];
  if (wheelchairIds.length) {
    const count = wheelchairIds.length;
    const idsLeftToRight = [...wheelchairIds].reverse();
    const wheelchairSeatSizes = idsLeftToRight.map((id) => id.startsWith("W-")
      ? { width: seatWidth * 1.5, height: seatHeight * 1.5 }
      : { width: seatWidth, height: seatHeight });
    const totalWidth = wheelchairSeatSizes.reduce((sum, size) => sum + size.width, 0) + (count - 1) * colGap;
    const startX = (svgWidth - totalWidth) / 2;
    let nextX = startX;
    for (let col = 0; col < count; col++) {
      const id = idsLeftToRight[col];
      const size = wheelchairSeatSizes[col];
      const x = nextX;
      const y = 29 - size.height / 2;
      const colRatio = count > 1 ? col / (count - 1) : 0.5;
      const theta = seatTheta(sectorIndex, col, count, 0.98, colRatio);
      const radii = seatRadii(tier, 0.9);
      const wheelchairClass = id.startsWith("WA-") ? "wheelchair-seat wheelchair-seat-fwa" : "wheelchair-seat";
      const sizeClass = id.startsWith("W-") ? " wheelchair-seat-fw" : "";
      markers.push(`<g class="seat-choice ${wheelchairClass}${sizeClass}" data-seat-index="${index}" tabindex="0" role="button" aria-label="車椅子席 ${id}"><rect x="${x}" y="${y}" width="${size.width}" height="${size.height}" rx="3"/><text x="${x + size.width / 2}" y="29">${id}</text><title>車椅子席 ${id}</title></g>`);
      seatPositions[index] = new THREE.Vector3(
        radii.x * Math.cos(theta),
        tier.y + rowCount * tier.rise * 0.12,
        radii.z * Math.sin(theta)
      );
      seatMeta[index] = { blockAngle: sectorIndex, colRatio, theta, t: 0.98, isWheelchair: true };
      index++;
      nextX += size.width + colGap;
    }
    const wheelchairIconY = 29;
    const wheelchairIconX = startX - 34;
    const wheelchairIconRightX = startX + totalWidth + 34;
    const wheelchairIcon = (x) => `<g class="wheelchair-icon" transform="translate(${x - 16} ${wheelchairIconY - 16}) scale(0.32)" aria-hidden="true"><rect width="100" height="100" fill="#084b9a"/><circle cx="38" cy="17" r="8" fill="#fff"/><path d="M34 29l3 27h32l14 25 14-6M38 41h25M37 43C17 50 12 72 25 87c14 16 42 11 45-10" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>`;
    markers.push(wheelchairIcon(wheelchairIconX), wheelchairIcon(wheelchairIconRightX));
  }

  for (let row = 1; row <= rowCount; row++) {
    const count = layout.rowSeatCounts[row - 1];
    const rowNumber = layout.firstRowNumber ? layout.firstRowNumber + row - 1 : row;
    const totalRows = layout.totalRows || rowCount;
    const slotCount = layout.rowSlotCounts?.[row - 1] || count;
    const removedSlotNumbers = layout.rowRemovedFromRight?.[row - 1] || [];
    const removedSlotIndexes = new Set(removedSlotNumbers.map((number) => slotCount - number));
    const visibleSlotIndexes = Array.from({ length: slotCount }, (_, slot) => slot)
      .filter((slot) => !removedSlotIndexes.has(slot));
    const totalWidth = slotCount * seatWidth + (slotCount - 1) * colGap;
    const rowCenterX = layout.narrowRows && row <= layout.narrowRows
      ? (layout.narrowSeatCenterXByRow?.[row - 1] ?? layout.narrowSeatCenterX)
      : layout.lowerSeatCenterX || svgWidth / 2;
    const startX = rowCenterX - totalWidth / 2;
    const y = 57 + (totalRows - rowNumber) * (seatHeight + rowGap) + (layout.seatYOffset || 0);
    const blockRowT = rowCount > 1 ? (row - 1) / (rowCount - 1) : 0.5;
    for (let col = 0; col < count; col++) {
      const x = startX + visibleSlotIndexes[col] * (seatWidth + colGap);
      let seatColRatio = count > 1 ? col / (count - 1) : 0.5;
      if (layout.rowSlotCounts?.[row - 1]) {
        seatColRatio = slotCount > 1 ? visibleSlotIndexes[col] / (slotCount - 1) : 0.5;
      } else if (layout.narrowRows && row <= layout.narrowRows) {
        seatColRatio = layout.narrowSide === "right" ? 0.5 + seatColRatio * 0.5 : seatColRatio * 0.5;
      }
      const theta = seatTheta(sectorIndex, col, count, blockRowT, seatColRatio);
      const t = 0.2 + blockRowT * 0.65;
      const radii = seatRadii(tier, t);
      const position = new THREE.Vector3(
        radii.x * Math.cos(theta),
        tier.y + (rowNumber - 1) * tier.rise * 0.12,
        radii.z * Math.sin(theta)
      );
      const idNumber = layout.rowSeatNumbers?.[row - 1]?.[col]
        ?? (layout.firstSeatNumberAtLeft !== undefined
          ? layout.firstSeatNumberAtLeft - col
          : layout.seatNumberDirection === "ascending"
            ? (layout.rowFirstSeatNumbers?.[row - 1] ?? layout.firstSeatNumberAtRight) + (count - 1 - col)
            : layout.firstSeatNumberAtRight - (count - 1 - col));
      const id = `${blockId}-${rowNumber}-${idNumber}`;
      markers.push(`<g class="seat-choice" data-seat-index="${index}" tabindex="0" role="button" aria-label="${id}"><rect x="${x}" y="${y}" width="${seatWidth}" height="${seatHeight}" rx="3"/><text x="${x + seatWidth / 2}" y="${y + seatHeight / 2}">${id}</text><title>${id}</title></g>`);
      seatPositions[index] = position;
      seatMeta[index] = { blockAngle: sectorIndex, colRatio: seatColRatio, theta, t: blockRowT };
      index++;
    }
  }

  seatMap.classList.add("is-detail");
  const seatCounts = [...new Set(layout.rowSeatCounts)].sort((a, b) => a - b).join("〜");
  const wheelchairSummary = wheelchairIds.length ? `・車椅子席${wheelchairIds.length}席` : "";
  const grayRectWidth = layout.grayRectWidth || 920;
  const grayRectX = (svgWidth - grayRectWidth) / 2;
  const grayRectRight = grayRectX + grayRectWidth;
  const grayShape = layout.backgroundPath
    ? `<path d="${layout.backgroundPath}" fill="#b0b0b0" stroke="#17394c" stroke-width="4"/>`
    : layout.narrowRows
    ? layout.narrowSide === "right"
      ? `<path d="M${grayRectX} 55H${grayRectRight}V${layout.grayBottomY || 1195}H${layout.narrowLeftX}V${layout.grayTransitionY}H${grayRectX}Z" fill="#b0b0b0" stroke="#17394c" stroke-width="4"/>`
      : `<path d="M${grayRectX} 55H${grayRectRight}V${layout.grayTransitionY}H${layout.narrowLeftX + layout.narrowWidth}V${layout.grayBottomY || 1195}H${layout.narrowLeftX}V${layout.grayTransitionY}H${grayRectX}Z" fill="#b0b0b0" stroke="#17394c" stroke-width="4"/>`
    : `<rect x="${grayRectX}" y="${grayRectY}" width="${grayRectWidth}" height="${grayRectHeight}" fill="#b0b0b0" stroke="#17394c" stroke-width="4"/>`;
  const fieldSideX = layout.narrowRows ? layout.narrowSeatCenterX : layout.lowerSeatCenterX || svgWidth / 2;
  const fieldSideY = layout.grayRectHeight
    ? grayRectY + grayRectHeight + 25
    : layout.grayBottomY
      ? layout.grayBottomY + 25
      : 1210;
  const topExtensions = layout.hideTopExtensions ? "" : `<path d="M${grayRectX} 55V20h22v35M${grayRectRight} 55V20h-22v35" fill="#d8d8d8" stroke="#17394c" stroke-width="4"/>`;
  seatMap.innerHTML = `<div class="seat-map-header"><button class="map-back" type="button">ブロック図へ戻る</button><strong>${blockId} の座席</strong><span>${rowCount}行・${seatCounts}席${wheelchairSummary}</span></div><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${svgWidth} ${svgHeight}" role="group" aria-label="${blockId} 座席図"><style>.seat-choice rect{fill:#9ec5e8;stroke:#315878;stroke-width:1.5;cursor:pointer}.wheelchair-seat rect{fill:#ffe08a;stroke:#8a6820}.wheelchair-seat-fwa rect{fill:#f3a6c8;stroke:#983d68}.seat-choice:hover rect,.seat-choice:focus rect{fill:#f39b52}.seat-choice text{font:600 6.5px system-ui,sans-serif;fill:#20384c;text-anchor:middle;dominant-baseline:middle;pointer-events:none}.wheelchair-seat-fw text{font-size:9.75px}</style>${grayShape}${topExtensions}${markers.join("")}<text x="${fieldSideX}" y="${fieldSideY}" text-anchor="middle" font-family="system-ui" font-weight="700" font-size="14">フィールド側</text></svg>`;
  seatMap.querySelector(".map-back").addEventListener("click", showOverview);
  seatMap.querySelectorAll("[data-seat-index]").forEach((seat) => {
    seat.addEventListener("click", () => enterSeat(Number(seat.dataset.seatIndex)));
    seat.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") enterSeat(Number(seat.dataset.seatIndex));
    });
  });
  updateControlsUi();
}

const seatPositions = [];
function seatTheta(blockAngle, col, count, rowT = 0.5, customRatio = null) {
  const ratio = customRatio !== null ? customRatio : (count > 1 ? col / (count - 1) : 0.5);
  if (activeBlockBounds && activeBlockBounds.minAngle !== undefined && activeBlockBounds.maxAngle !== undefined) {
    const span = activeBlockBounds.maxAngle - activeBlockBounds.minAngle;
    const margin = span * 0.05;
    const leftAngle = activeBlockBounds.minAngle + margin;
    const rightAngle = activeBlockBounds.maxAngle - margin;
    return leftAngle + (rightAngle - leftAngle) * ratio;
  }
  return blockAngle;
}
function seatRadii(tier, t) {
  return { x: tier.innerX + (tier.outerX - tier.innerX) * t, z: tier.innerZ + (tier.outerZ - tier.innerZ) * t };
}

function snapToSeatSurface(pos, tier, meta) {
  const eyeOffset = getEyeHeightOffset(myHeightCm);
  if (!tier || seatMeshes.length === 0) {
    baseSeatFloorY = pos.y - eyeOffset;
    return pos;
  }

  if (activeBlockCluster && activeBlockCluster.samples && activeBlockCluster.samples.length > 0 && meta) {
    const cl = activeBlockCluster;
    const samples = cl.samples;
    const count = samples.length / 4;
    const ySpan = Math.max(cl.yMax - cl.yMin, 0.5);
    const targetY = cl.yMin + ySpan * THREE.MathUtils.clamp(meta.t, 0, 1);
    const yTol = Math.max(0.65, ySpan * 0.12);

    let rowMinAng = Infinity;
    let rowMaxAng = -Infinity;
    const rowCandidates = [];
    for (let i = 0; i < count; i++) {
      const y = samples[i * 4 + 1];
      if (Math.abs(y - targetY) <= yTol) {
        const relAng = samples[i * 4 + 3];
        if (relAng < rowMinAng) rowMinAng = relAng;
        if (relAng > rowMaxAng) rowMaxAng = relAng;
        rowCandidates.push(i);
      }
    }

    if (rowCandidates.length > 0) {
      const blockMinRel = cl.minAngle - cl.center;
      const blockMaxRel = cl.maxAngle - cl.center;
      const angSpan = blockMaxRel > blockMinRel ? (blockMaxRel - blockMinRel) : (rowMaxAng - rowMinAng);
      const baseMinAng = blockMaxRel > blockMinRel ? blockMinRel : rowMinAng;
      const margin = angSpan * 0.03;
      const targetRelAng = (baseMinAng + margin) + (angSpan - margin * 2) * THREE.MathUtils.clamp(meta.colRatio, 0, 1);

      let bestIdx = rowCandidates[0];
      let bestScore = Infinity;
      for (const idx of rowCandidates) {
        const dy = Math.abs(samples[idx * 4 + 1] - targetY);
        const da = Math.abs(samples[idx * 4 + 3] - targetRelAng);
        const score = da * 20.0 + dy;
        if (score < bestScore) {
          bestScore = score;
          bestIdx = idx;
        }
      }

      const bx = samples[bestIdx * 4];
      const by = samples[bestIdx * 4 + 1];
      const bz = samples[bestIdx * 4 + 2];
      const rayStartY = by + 2.5;
      raycaster.near = 0;
      raycaster.far = 6.0;

      for (const [dx, dz] of [[0, 0], [0.25, 0], [-0.25, 0], [0, 0.25], [0, -0.25], [0.45, 0.45], [-0.45, -0.45]]) {
        raycaster.set(new THREE.Vector3(bx + dx, rayStartY, bz + dz), downDir);
        const hits = raycaster.intersectObjects(seatMeshes, false);
        if (hits.length > 0) {
          baseSeatFloorY = hits[0].point.y;
          return new THREE.Vector3(bx + dx, baseSeatFloorY + eyeOffset, bz + dz);
        }
      }
      baseSeatFloorY = by;
      return new THREE.Vector3(bx, baseSeatFloorY + eyeOffset, bz);
    }
  }

  const angle = meta ? meta.theta : Math.atan2(pos.z, pos.x);
  const t = meta ? meta.t : 0.5;
  const dirX = Math.cos(angle);
  const dirZ = Math.sin(angle);
  let rMin = Infinity;
  let rMax = -Infinity;
  raycaster.near = 0;
  raycaster.far = tier.rayMaxY - tier.rayMinY;

  for (let r = 35; r <= 145; r += 1.5) {
    raycaster.set(new THREE.Vector3(dirX * r, tier.rayMaxY, dirZ * r), downDir);
    const hits = raycaster.intersectObjects(seatMeshes, false);
    if (hits.length > 0) {
      if (r < rMin) rMin = r;
      if (r > rMax) rMax = r;
    }
  }

  if (rMin <= rMax) {
    const targetR = rMin + (rMax - rMin) * t;
    for (const dAng of [0, 0.015, -0.015, 0.03, -0.03]) {
      const a = angle + dAng;
      const ax = Math.cos(a);
      const az = Math.sin(a);
      for (const offset of [0, 0.8, -0.8, 1.8, -1.8, 3.0, -3.0]) {
        const r = targetR + offset;
        const x = ax * r;
        const z = az * r;
        raycaster.set(new THREE.Vector3(x, tier.rayMaxY, z), downDir);
        const hits = raycaster.intersectObjects(seatMeshes, false);
        if (hits.length > 0) {
          baseSeatFloorY = hits[0].point.y;
          return new THREE.Vector3(x, baseSeatFloorY + eyeOffset, z);
        }
      }
    }
  }
  baseSeatFloorY = pos.y - eyeOffset;
  return pos;
}

function enterSeat(index) {
  if (!model || !seatPositions[index]) return;
  currentSeatIndex = index;
  seatPosition.copy(snapToSeatSurface(seatPositions[index], activeTier, seatMeta[index]));
  seatTarget.set(0, 3, 0);
  moveStartPosition.copy(camera.position);
  moveStartTarget.copy(controls.target);
  moveStartedAt = performance.now();
  movingToSeat = true;
  seatView = true;
  seatMap.hidden = true;
  seatViewBack.hidden = false;
  seatViewBack.textContent = "座席図に戻る";
  buildFrontSpectatorsForSeat(seatPosition, activeTier);
  updateControlsUi();
}

seatViewBack.addEventListener("click", () => {
  seatView = false;
  movingToSeat = false;
  currentSeatIndex = null;
  currentSpectatorSlots = [];
  clearSpectatorMeshes();
  spectatorGroup.visible = false;
  seatMap.hidden = false;
  seatViewBack.hidden = true;
  updateControlsUi();
});

orbitToggle.addEventListener("click", () => {
  orbitMode = !orbitMode;
  updateControlsUi();
});

spectatorToggle.addEventListener("click", () => {
  showSpectators = !showSpectators;
  if (showSpectators && seatView && currentSpectatorSlots.length === 0) {
    buildFrontSpectatorsForSeat(seatPosition, activeTier);
  } else {
    spectatorGroup.visible = showSpectators && seatView;
  }
  updateControlsUi();
});

myHeightSlider.addEventListener("input", () => {
  myHeightCm = Number(myHeightSlider.value);
  myHeightValue.textContent = `${myHeightCm} cm`;
  if (seatView && currentSeatIndex !== null) {
    const newEyeY = baseSeatFloorY + getEyeHeightOffset(myHeightCm);
    seatPosition.y = newEyeY;
    if (!movingToSeat) {
      camera.position.y = newEyeY;
      applyLookDirection();
    }
  }
});

spectatorHeightSlider.addEventListener("input", () => {
  spectatorHeightCm = Number(spectatorHeightSlider.value);
  spectatorHeightValue.textContent = `${spectatorHeightCm} cm`;
  if (seatView) {
    applySpectatorScaleAndRender();
  }
});

function syncLookAngles() {
  const direction = new THREE.Vector3();
  camera.getWorldDirection(direction);
  yaw = Math.atan2(direction.x, direction.z);
  pitch = Math.asin(THREE.MathUtils.clamp(direction.y, -1, 1));
}
function applyLookDirection() {
  const direction = new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
  camera.lookAt(camera.position.clone().add(direction));
}
renderer.domElement.addEventListener("pointerdown", (event) => {
  if (!seatView || movingToSeat || event.button !== 0) return;
  pointerDown = true;
  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  syncLookAngles();
  renderer.domElement.setPointerCapture(event.pointerId);
});
renderer.domElement.addEventListener("pointermove", (event) => {
  if (!pointerDown || !seatView || movingToSeat) return;
  yaw += (event.clientX - lastPointerX) * 0.004;
  pitch = THREE.MathUtils.clamp(pitch - (event.clientY - lastPointerY) * 0.004, -1.1, 1.1);
  lastPointerX = event.clientX;
  lastPointerY = event.clientY;
  applyLookDirection();
});
function stopLook(event) {
  pointerDown = false;
  if (renderer.domElement.hasPointerCapture(event.pointerId)) renderer.domElement.releasePointerCapture(event.pointerId);
}
renderer.domElement.addEventListener("pointerup", stopLook);
renderer.domElement.addEventListener("pointercancel", stopLook);

function extractTierClusters3D(meshes, radius) {
  let totalVerts = 0;
  for (const m of meshes) {
    const pos = m.geometry?.attributes?.position;
    if (pos) totalVerts += pos.count;
  }
  if (totalVerts === 0) return [];

  let maxPoints = meshes.length;
  for (const m of meshes) {
    const idx = m.geometry?.index;
    const pos = m.geometry?.attributes?.position;
    if (!pos) continue;
    maxPoints += idx ? Math.ceil(idx.count / 3) : Math.ceil(pos.count / 4);
  }
  const px = new Float32Array(maxPoints);
  const py = new Float32Array(maxPoints);
  const pz = new Float32Array(maxPoints);
  const vTemp = new THREE.Vector3();
  let n = 0;
  let hasIndexed = false;

  for (const m of meshes) {
    const pos = m.geometry?.attributes?.position;
    if (!pos) continue;
    const idx = m.geometry.index;
    m.updateWorldMatrix(true, false);
    const mat = m.matrixWorld;
    if (idx) {
      hasIndexed = true;
      const count = idx.count;
      for (let i = 0; i + 2 < count; i += 3) {
        let sx = 0, sy = 0, sz = 0;
        for (let k = 0; k < 3; k++) {
          vTemp.fromBufferAttribute(pos, idx.getX(i + k)).applyMatrix4(mat);
          sx += vTemp.x;
          sy += vTemp.y;
          sz += vTemp.z;
        }
        px[n] = sx / 3;
        py[n] = sy / 3;
        pz[n] = sz / 3;
        n++;
      }
    } else {
      const count = pos.count;
      for (let i = 0; i + 3 < count; i += 4) {
        let sx = 0, sy = 0, sz = 0;
        for (let k = 0; k < 4; k++) {
          vTemp.fromBufferAttribute(pos, i + k).applyMatrix4(mat);
          sx += vTemp.x;
          sy += vTemp.y;
          sz += vTemp.z;
        }
        px[n] = sx * 0.25;
        py[n] = sy * 0.25;
        pz[n] = sz * 0.25;
        n++;
      }
    }
  }
  if (n === 0) return [];

  const invCell = 1.0 / radius;
  const rSq = radius * radius;
  const cellMap = new Map();
  const next = new Int32Array(n);
  next.fill(-1);

  const cellKey = (ix, iy, iz) => ((ix + 512) & 0x3FF) | (((iy + 512) & 0x3FF) << 10) | (((iz + 512) & 0x3FF) << 20);

  for (let i = 0; i < n; i++) {
    const ix = Math.floor(px[i] * invCell);
    const iy = Math.floor(py[i] * invCell);
    const iz = Math.floor(pz[i] * invCell);
    const key = cellKey(ix, iy, iz);
    const head = cellMap.get(key);
    next[i] = head !== undefined ? head : -1;
    cellMap.set(key, i);
  }

  const parent = new Int32Array(n);
  for (let i = 0; i < n; i++) parent[i] = i;
  const find = (x) => {
    while (parent[x] !== x) {
      parent[x] = parent[parent[x]];
      x = parent[x];
    }
    return x;
  };
  const unite = (a, b) => {
    const ra = find(a);
    const rb = find(b);
    if (ra !== rb) parent[rb] = ra;
  };

  for (let i = 0; i < n; i++) {
    const x = px[i], y = py[i], z = pz[i];
    const ix = Math.floor(x * invCell);
    const iy = Math.floor(y * invCell);
    const iz = Math.floor(z * invCell);
    for (let dx = -1; dx <= 1; dx++) {
      for (let dy = -1; dy <= 1; dy++) {
        for (let dz = -1; dz <= 1; dz++) {
          let j = cellMap.get(cellKey(ix + dx, iy + dy, iz + dz));
          while (j !== undefined && j !== -1) {
            if (j > i) {
              const ddx = px[j] - x;
              const ddy = py[j] - y;
              const ddz = pz[j] - z;
              if (ddx * ddx + ddy * ddy + ddz * ddz <= rSq) {
                unite(i, j);
              }
            }
            j = next[j];
          }
        }
      }
    }
  }

  const groups = new Map();
  for (let i = 0; i < n; i++) {
    const r = find(i);
    let g = groups.get(r);
    if (!g) {
      g = { indices: [], sumX: 0, sumZ: 0, yMin: Infinity, yMax: -Infinity };
      groups.set(r, g);
    }
    g.indices.push(i);
    g.sumX += px[i];
    g.sumZ += pz[i];
    if (py[i] < g.yMin) g.yMin = py[i];
    if (py[i] > g.yMax) g.yMax = py[i];
  }

  const clusters = [];
  for (const g of groups.values()) {
    const cnt = g.indices.length;
    const minClusterCount = hasIndexed ? 400 : 150;
    if (cnt < minClusterCount) continue;
    const mx = g.sumX / cnt;
    const mz = g.sumZ / cnt;
    let centerAngle = Math.atan2(mz, mx);
    if (centerAngle < 0) centerAngle += Math.PI * 2;

    const stride = Math.max(1, Math.floor(cnt / 450));
    const sampleCount = Math.ceil(cnt / stride);
    const samples = new Float32Array(sampleCount * 4);
    let minRel = Infinity;
    let maxRel = -Infinity;
    let sIdx = 0;
    for (let k = 0; k < cnt; k += stride) {
      const idx = g.indices[k];
      const ang = Math.atan2(pz[idx], px[idx]);
      const relAng = normalizeAngleDiff(ang, centerAngle);
      if (relAng < minRel) minRel = relAng;
      if (relAng > maxRel) maxRel = relAng;
      samples[sIdx * 4] = px[idx];
      samples[sIdx * 4 + 1] = py[idx];
      samples[sIdx * 4 + 2] = pz[idx];
      samples[sIdx * 4 + 3] = relAng;
      sIdx++;
    }

    clusters.push({
      center: centerAngle,
      minAngle: centerAngle + minRel,
      maxAngle: centerAngle + maxRel,
      yMin: g.yMin,
      yMax: g.yMax,
      samples: samples.subarray(0, sIdx * 4),
    });
  }
  return clusters;
}

function recomputeClusterStats(cl) {
  const samples = cl.samples;
  const count = samples.length / 4;
  if (count === 0) return;
  let sx = 0, sz = 0, yMin = Infinity, yMax = -Infinity;
  for (let i = 0; i < count; i++) {
    sx += samples[i * 4];
    const y = samples[i * 4 + 1];
    sz += samples[i * 4 + 2];
    if (y < yMin) yMin = y;
    if (y > yMax) yMax = y;
  }
  let centerAngle = Math.atan2(sz / count, sx / count);
  if (centerAngle < 0) centerAngle += Math.PI * 2;
  let minRel = Infinity;
  let maxRel = -Infinity;
  for (let i = 0; i < count; i++) {
    const ang = Math.atan2(samples[i * 4 + 2], samples[i * 4]);
    const relAng = normalizeAngleDiff(ang, centerAngle);
    samples[i * 4 + 3] = relAng;
    if (relAng < minRel) minRel = relAng;
    if (relAng > maxRel) maxRel = relAng;
  }
  cl.center = centerAngle;
  cl.minAngle = centerAngle + minRel;
  cl.maxAngle = centerAngle + maxRel;
  cl.yMin = yMin;
  cl.yMax = yMax;
}

function splitGateTopClusters(clusters) {
  const gateTops = clusters.filter((c) => c.yMin > 4.5);
  const fullBlocks = clusters.filter((c) => c.yMin <= 4.5);
  if (gateTops.length === 0 || fullBlocks.length === 0) return;

  for (const g of gateTops) {
    let bestNb = null;
    let bestDist = Infinity;
    for (const nb of fullBlocks) {
      const d = Math.abs(normalizeAngleDiff(nb.center, g.center));
      if (d < bestDist) {
        bestDist = d;
        bestNb = nb;
      }
    }
    if (!bestNb) continue;

    const gCount = g.samples.length / 4;
    const nbCount = bestNb.samples.length / 4;
    let gx = 0, gz = 0, nx = 0, nz = 0;
    for (let i = 0; i < gCount; i++) {
      gx += g.samples[i * 4];
      gz += g.samples[i * 4 + 2];
    }
    gx /= gCount;
    gz /= gCount;
    for (let i = 0; i < nbCount; i++) {
      nx += bestNb.samples[i * 4];
      nz += bestNb.samples[i * 4 + 2];
    }
    nx /= nbCount;
    nz /= nbCount;

    const vx = gx - nx;
    const vz = gz - nz;
    const len = Math.hypot(vx, vz) || 1;
    const ux = vx / len;
    const uz = vz / len;

    const nearPts = [];
    const farPts = [];
    for (let i = 0; i < gCount; i++) {
      const x = g.samples[i * 4];
      const y = g.samples[i * 4 + 1];
      const z = g.samples[i * 4 + 2];
      const proj = (x - gx) * ux + (z - gz) * uz;
      if (proj < 0) nearPts.push(x, y, z, 0);
      else farPts.push(x, y, z, 0);
    }

    if (nearPts.length > 0 && farPts.length > 0) {
      const merged = new Float32Array(bestNb.samples.length + nearPts.length);
      merged.set(bestNb.samples, 0);
      merged.set(nearPts, bestNb.samples.length);
      bestNb.samples = merged;
      g.samples = new Float32Array(farPts);
      recomputeClusterStats(bestNb);
      recomputeClusterStats(g);
    }
  }
}

function loadModel() {
  const dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath("https://www.gstatic.com/draco/versioned/decoders/1.5.7/");

  const loader = new GLTFLoader();
  loader.setDRACOLoader(dracoLoader);

  loader.load(MODEL_URL, (gltf) => {
    model = gltf.scene;
    seatMeshes = [];
    const tierMeshes = { T1: [], T2: [], T3: [] };
    model.traverse((obj) => {
      const name = obj.name || obj.parent?.name || "";
      if (obj.isMesh && /^(Seats_Tier|Wheelchair_Platforms)/.test(name)) {
        seatMeshes.push(obj);
      }
      const m = name.match(/^Seats_Tier([123])_/);
      if (obj.isMesh && m) {
        tierMeshes["T" + m[1]].push(obj);
      }
    });

    // ロード時に1回だけ全座席の実際の3D中心座標を抽出して空間ハッシュにキャッシュ
    extractChairsFromTierMeshes(tierMeshes);

    tierBlocksMap.T1 = extractTierClusters3D(tierMeshes.T1, 0.75);
    splitGateTopClusters(tierBlocksMap.T1);
    tierBlocksMap.T2 = extractTierClusters3D(tierMeshes.T2, 0.75);
    tierBlocksMap.T3 = extractTierClusters3D(tierMeshes.T3, 0.60);
    linkSvgTo3dBlocks();

    scene.add(model);
    const bounds = new THREE.Box3().setFromObject(model);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const distance = Math.max(size.x, size.z) * 0.9;
    controls.target.copy(center);
    camera.position.set(center.x + distance, center.y + distance * 0.45, center.z + distance);
    camera.far = Math.max(size.length() * 4, 1000);
    camera.updateProjectionMatrix();
    camera.lookAt(center);
    controls.update();
    arenaReady = true;
    updateControlsUi();
  }, undefined, (error) => showMapError(new Error(`test.glb の読み込みに失敗しました: ${error.message || error}`)));
}

window.addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
function animate() {
  requestAnimationFrame(animate);
  if (movingToSeat) {
    const t = Math.min((performance.now() - moveStartedAt) / 800, 1);
    const eased = t * t * (3 - 2 * t);
    camera.position.lerpVectors(moveStartPosition, seatPosition, eased);
    controls.target.lerpVectors(moveStartTarget, seatTarget, eased);
    camera.lookAt(controls.target);
    if (t >= 1) {
      movingToSeat = false;
      controls.enabled = false;
      syncLookAngles();
      updateControlsUi();
    }
  }
  if (controls.enabled) controls.update();
  renderer.render(scene, camera);
}

loadMap();
loadModel();
updateControlsUi();
animate();
