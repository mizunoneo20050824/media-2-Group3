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
const orbitHint = document.querySelector("#orbit-hint");
let model = null;
let mapSvg = "";
let arenaReady = false;
let seatView = false;
let orbitMode = true;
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
let activeBlockSpread = (Math.PI / 180) * 4.5;
let activeBlockMinDiff = -(Math.PI / 180) * 2.25;
let activeBlockMaxDiff = (Math.PI / 180) * 2.25;
let seatMeshes = [];
const seatMeta = [];
const tierBlocksMap = { T1: [], T2: [], T3: [] };
let activeBlockBounds = null;
const raycaster = new THREE.Raycaster();
const downDir = new THREE.Vector3(0, -1, 0);
const EYE_HEIGHT = 0.60; // 身長165cmの着席時目線（座面+約0.77m）に対し、背もたれ上面ヒット分を考慮した高さ

const tiers = {
  T1: { label: "下段", innerX: 43, innerZ: 75, outerX: 73, outerZ: 112, y: 2.0,  rise: 1.1,  rayMinY: 0,    rayMaxY: 11.5, slices: [[2.6, 3.2], [5.8, 6.4], [9.4, 10.4]] },
  T2: { label: "中段", innerX: 60, innerZ: 60, outerX: 83, outerZ: 122, y: 13.0, rise: 1.45, rayMinY: 11.5, rayMaxY: 22.2, slices: [[13.2, 13.8], [16.5, 17.2], [19.8, 20.5]] },
  T3: { label: "上段", innerX: 70, innerZ: 70, outerX: 97, outerZ: 130, y: 23.0, rise: 2.7,  rayMinY: 22.2, rayMaxY: 42.0, slices: [[22.5, 24.0], [27.5, 28.5], [34.5, 35.5]] }
};
const sectors = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];

scene.add(new THREE.HemisphereLight(0xffffff, 0x88909a, 2));
const keyLight = new THREE.DirectionalLight(0xffffff, 2.5);
keyLight.position.set(-80, 120, 90);
scene.add(keyLight);

function updateControlsUi() {
  orbitToggle.textContent = `回転操作: ${orbitMode ? "ON" : "OFF"}`;
  orbitToggle.setAttribute("aria-pressed", String(orbitMode));
  orbitToggle.disabled = !arenaReady || seatView;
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

function showOverview() {
  seatView = false;
  movingToSeat = false;
  activeBlock = null;
  seatMap.classList.remove("is-detail");
  seatMap.hidden = false;
  seatViewBack.hidden = true;
  seatMap.innerHTML = mapSvg;
  const svg = seatMap.querySelector("svg");
  seatMap.querySelectorAll("[data-block]").forEach((block) => {
    const bounds = block.getBBox();
    const localCenter = new DOMPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
    const point = localCenter.matrixTransform(
      svg.getScreenCTM().inverse().multiply(block.getScreenCTM())
    );
    const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
    label.setAttribute("class", "block-label");
    label.setAttribute("x", point.x);
    label.setAttribute("y", point.y);
    label.setAttribute("transform", `translate(0 ${point.y * 2}) scale(1 -1)`);
    label.setAttribute("text-anchor", "middle");
    label.setAttribute("dominant-baseline", "central");
    label.textContent = block.dataset.block;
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
  // national_stadium_seat_blocks.svg 上のピッチ実中心 (556, 383) と 3D(X,Z) 縦横比補正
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

  // getBBox()の4隅ではなく、SVGパス外周上の24点をサンプルしてブロックの真の角度幅を算出
  let diffs = [];
  if (typeof blockElement.getTotalLength === "function") {
    const totalLen = blockElement.getTotalLength();
    const samples = 24;
    for (let s = 0; s < samples; s++) {
      const p = blockElement.getPointAtLength((totalLen * s) / samples);
      const pt = new DOMPoint(p.x, p.y).matrixTransform(ctm);
      let diff = Math.atan2((pt.x - centerX) * scaleZ, (pt.y - centerY) * scaleX) - sectorIndex;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      diffs.push(diff);
    }
  } else {
    diffs = [-(Math.PI / 180) * 2.2, (Math.PI / 180) * 2.2];
  }
  // 3Dモデルから検出した実ブロックのうち、SVGブロックの角度に最も近いものに紐づける
  const detected = tierBlocksMap[tierId] || [];
  if (detected.length > 0) {
    let best = detected[0];
    let bestDist = Infinity;
    for (const b of detected) {
      let d = b.center - sectorIndex;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      if (Math.abs(d) < bestDist) {
        bestDist = Math.abs(d);
        best = b;
      }
    }
    activeBlockBounds = best;
  } else {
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
      const theta = seatTheta(sectorIndex, col, seatCount, rowT);
      const t = 0.2 + row * 0.15;
      const radii = seatRadii(tier, t);
      const position = new THREE.Vector3(radii.x * Math.cos(theta), tier.y + row * tier.rise, radii.z * Math.sin(theta));
      markers.push(`<g class="seat-choice" data-seat-index="${index}" tabindex="0" role="button" aria-label="${row + 1}列 ${col + 1}番"><circle cx="${x}" cy="${y}" r="18"/><text x="${x}" y="${y + 1}">${col + 1}</text><title>${row + 1}列 ${col + 1}番</title></g>`);
      seatPositions[index] = position;
      seatMeta[index] = { blockAngle: sectorIndex, colRatio: seatCount > 1 ? col / (seatCount - 1) : 0.5, theta, t };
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
      const theta = seatTheta(sectorIndex, col, count, 0.95);
      const radii = seatRadii(tier, 0.9);
      const wheelchairClass = id.startsWith("WA-") ? "wheelchair-seat wheelchair-seat-fwa" : "wheelchair-seat";
      const sizeClass = id.startsWith("W-") ? " wheelchair-seat-fw" : "";
      markers.push(`<g class="seat-choice ${wheelchairClass}${sizeClass}" data-seat-index="${index}" tabindex="0" role="button" aria-label="車椅子席 ${id}"><rect x="${x}" y="${y}" width="${size.width}" height="${size.height}" rx="3"/><text x="${x + size.width / 2}" y="29">${id}</text><title>車椅子席 ${id}</title></g>`);
      seatPositions[index] = new THREE.Vector3(
        radii.x * Math.cos(theta),
        tier.y + rowCount * tier.rise * 0.12,
        radii.z * Math.sin(theta)
      );
      seatMeta[index] = { blockAngle: sectorIndex, colRatio: count > 1 ? col / (count - 1) : 0.5, theta, t: 0.95 };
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
    for (let col = 0; col < count; col++) {
      const x = startX + visibleSlotIndexes[col] * (seatWidth + colGap);
      const rowT = (rowNumber - 1) / Math.max(totalRows - 1, 1);
      let seatColRatio = count > 1 ? col / (count - 1) : 0.5;
      if (layout.rowSlotCounts?.[row - 1]) {
        seatColRatio = slotCount > 1 ? visibleSlotIndexes[col] / (slotCount - 1) : 0.5;
      } else if (layout.narrowRows && row <= layout.narrowRows) {
        seatColRatio = layout.narrowSide === "right" ? 0.5 + seatColRatio * 0.5 : seatColRatio * 0.5;
      }
      const theta = seatTheta(sectorIndex, col, count, rowT, seatColRatio);
      const t = 0.2 + rowT * 0.65;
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
      let colRatio = count > 1 ? col / (count - 1) : 0.5;
      if (layout.rowSlotCounts?.[row - 1]) {
        colRatio = slotCount > 1 ? visibleSlotIndexes[col] / (slotCount - 1) : 0.5;
      } else if (layout.narrowRows && row <= layout.narrowRows) {
        const halfRatio = colRatio * 0.5;
        colRatio = layout.narrowSide === "right" ? 0.5 + halfRatio : halfRatio;
      }
      seatMeta[index] = { blockAngle: sectorIndex, colRatio, theta, t: (rowNumber - 1) / Math.max(totalRows - 1, 1) };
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
function lerpAngleRange(a, b, alpha) {
  return {
    minAngle: a.minAngle + (b.minAngle - a.minAngle) * alpha,
    maxAngle: a.maxAngle + (b.maxAngle - a.maxAngle) * alpha,
  };
}

function seatTheta(blockAngle, col, count, rowT = 0.5, customRatio = null) {
  const ratio = customRatio !== null ? customRatio : (count > 1 ? col / (count - 1) : 0.5);
  if (activeBlockBounds) {
    const f = activeBlockBounds.front || activeBlockBounds;
    const m = activeBlockBounds.mid || activeBlockBounds;
    const b = activeBlockBounds.back || activeBlockBounds;
    const range = rowT <= 0.5
      ? lerpAngleRange(f, m, rowT * 2)
      : lerpAngleRange(m, b, (rowT - 0.5) * 2);
    const span = range.maxAngle - range.minAngle;
    const margin = span * 0.10;
    const leftAngle = range.maxAngle - margin;
    const rightAngle = range.minAngle + margin;
    return leftAngle + (rightAngle - leftAngle) * ratio;
  }
  return blockAngle;
}
function seatRadii(tier, t) {
  return { x: tier.innerX + (tier.outerX - tier.innerX) * t, z: tier.innerZ + (tier.outerZ - tier.innerZ) * t };
}

function snapToSeatSurface(pos, tier, meta) {
  if (!tier || seatMeshes.length === 0) return pos;
  const angle = meta ? meta.theta : Math.atan2(pos.z, pos.x);
  const t = meta ? meta.t : 0.5;
  const dirX = Math.cos(angle);
  const dirZ = Math.sin(angle);

  // この角度における実際の座席メッシュの前端(rMin)と後端(rMax)をスキャン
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
          return new THREE.Vector3(x, hits[0].point.y + EYE_HEIGHT, z);
        }
      }
    }
  }
  return pos;
}

function enterSeat(index) {
  if (!model || !seatPositions[index]) return;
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
  updateControlsUi();
}

seatViewBack.addEventListener("click", () => {
  seatView = false;
  movingToSeat = false;
  seatMap.hidden = false;
  seatViewBack.hidden = true;
  updateControlsUi();
});

orbitToggle.addEventListener("click", () => {
  orbitMode = !orbitMode;
  updateControlsUi();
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



function loadModel() {
  const dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath("https://www.gstatic.com/draco/versioned/decoders/1.5.7/");

  const loader = new GLTFLoader();
  loader.setDRACOLoader(dracoLoader);

  loader.load(MODEL_URL, (gltf) => {
    model = gltf.scene;
    seatMeshes = [];
    const tierAngles = { T1: [[], [], []], T2: [[], [], []], T3: [[], [], []] };
    const vTemp = new THREE.Vector3();
    model.traverse((obj) => {
      const name = obj.name || obj.parent?.name || "";
      if (obj.isMesh && /^(Seats_Tier|Wheelchair_Platforms)/.test(name)) {
        seatMeshes.push(obj);
      }
      if (obj.isMesh && /^Seats_Tier([123])_/.test(name)) {
        const tierKey = "T" + name.match(/^Seats_Tier([123])_/)[1];
        const tierCfg = tiers[tierKey];
        const posAttr = obj.geometry?.attributes?.position;
        if (posAttr && tierCfg?.slices) {
          obj.updateWorldMatrix(true, false);
          for (let i = 0; i < posAttr.count; i++) {
            vTemp.fromBufferAttribute(posAttr, i).applyMatrix4(obj.matrixWorld);
            for (let si = 0; si < 3; si++) {
              if (vTemp.y >= tierCfg.slices[si][0] && vTemp.y <= tierCfg.slices[si][1]) {
                let a = Math.atan2(vTemp.z, vTemp.x);
                if (a < 0) a += Math.PI * 2;
                tierAngles[tierKey][si].push(a);
              }
            }
          }
        }
      }
    });

    const tierGapDeg = { T1: 0.34, T2: 0.22, T3: 0.26 };
    const minBlockWidth = (Math.PI / 180) * 1.8;
    const extractSliceBlocks = (angles, gapThresh) => {
      const arr = angles.sort((a, b) => a - b);
      const list = [];
      if (arr.length === 0) return list;
      let st = 0;
      for (let i = 0; i < arr.length - 1; i++) {
        if (arr[i + 1] - arr[i] > gapThresh) {
          if (arr[i] - arr[st] > minBlockWidth) {
            list.push({ minAngle: arr[st], maxAngle: arr[i], center: (arr[st] + arr[i]) * 0.5 });
          }
          st = i + 1;
        }
      }
      if (arr[arr.length - 1] - arr[st] > minBlockWidth) {
        list.push({ minAngle: arr[st], maxAngle: arr[arr.length - 1], center: (arr[st] + arr[arr.length - 1]) * 0.5 });
      }
      if (list.length >= 2 && (Math.PI * 2 - list[list.length - 1].maxAngle + list[0].minAngle) <= gapThresh) {
        const last = list.pop();
        const first = list.shift();
        const minA = last.minAngle;
        const maxA = first.maxAngle + Math.PI * 2;
        list.push({ minAngle: minA, maxAngle: maxA, center: (minA + maxA) * 0.5 });
      }
      return list;
    };

    const findClosestSliceBlock = (targetCenter, sliceList, fallback) => {
      let best = fallback;
      let bestDist = (Math.PI / 180) * 5.0;
      for (const b of sliceList) {
        let d = b.center - targetCenter;
        while (d > Math.PI) d -= Math.PI * 2;
        while (d < -Math.PI) d += Math.PI * 2;
        if (Math.abs(d) < bestDist) {
          bestDist = Math.abs(d);
          best = { minAngle: targetCenter + d - (b.maxAngle - b.minAngle) * 0.5, maxAngle: targetCenter + d + (b.maxAngle - b.minAngle) * 0.5 };
        }
      }
      return best;
    };

    const hasCloseBlock = (center, list) => {
      const tol = (Math.PI / 180) * 3.8;
      return list.some((b) => {
        let d = b.center - center;
        while (d > Math.PI) d -= Math.PI * 2;
        while (d < -Math.PI) d += Math.PI * 2;
        return Math.abs(d) < tol;
      });
    };

    for (const tierKey of ["T1", "T2", "T3"]) {
      const gapThresh = (Math.PI / 180) * tierGapDeg[tierKey];
      const frontList = extractSliceBlocks(tierAngles[tierKey][0], gapThresh);
      const midList = extractSliceBlocks(tierAngles[tierKey][1], gapThresh);
      const backList = extractSliceBlocks(tierAngles[tierKey][2], gapThresh);

      // 中列をベースにしつつ、ゲート上(後列のみ)やスクリーン前(前列のみ)のブロックも補完
      const combined = [...midList];
      for (const f of frontList) {
        if (!hasCloseBlock(f.center, combined)) combined.push(f);
      }
      for (const b of backList) {
        if (!hasCloseBlock(b.center, combined)) combined.push(b);
      }

      tierBlocksMap[tierKey] = combined.map((m) => ({
        center: m.center,
        minAngle: m.minAngle,
        maxAngle: m.maxAngle,
        front: findClosestSliceBlock(m.center, frontList, m),
        mid: m,
        back: findClosestSliceBlock(m.center, backList, m),
      }));
    }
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