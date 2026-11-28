/** GLTFLoader stores extras in userData. These helpers have no paid dependencies. */
export function setFoldFraction(root, fraction, bank = null) {
  const t = Math.max(0, Math.min(1, fraction));
  root.traverse(o => {
    const e = o.userData;
    if (!e.fold_hinge || (bank && e.bank !== bank)) return;
    const a = t * e.max_degrees * Math.PI / 180 * e.coefficient;
    o.quaternion.set(0, Math.sin(a / 2), 0, Math.cos(a / 2));
  });
  root.updateMatrixWorld(true);
}

export function partsOfFace(root, face) {
  const result = [];
  root.traverse(o => { if (o.isMesh && o.userData.face === face) result.push(o); });
  return result;
}

export function applyNeutralCatalog(root, catalog) {
  const bySlot = new Map(catalog.materials.map(x => [x.slot, x]));
  const done = new Set();
  root.traverse(o => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m || done.has(m)) continue;
      done.add(m);
      const r = bySlot.get(m.name.replace(/\.\d+$/, ''));
      if (!r) continue;
      m.color.setRGB(...r.preview_rgba_linear.slice(0, 3)); // Linear RGB
      m.roughness = r.roughness;
      m.metalness = r.metallic;
      m.userData = { ...m.userData, colour_status: '非核定色号', evidence: r.evidence };
      m.needsUpdate = true;
    }
  });
}

// Choose ONE motion driver: this function OR gltf.animations[0] in AnimationMixer.
// For Remotion, setFoldFraction(root, easedProgress) is deterministic at every frame.
// Whole building: load bauhaus_1926_round3.glb + site.glb + trees.glb once each.
// Local hero assets are alternatives, not extra layers to overlay on the combined building.
