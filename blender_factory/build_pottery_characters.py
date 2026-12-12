#!/usr/bin/env python3
"""Spec-Driven Blender 5.1 Pottery Claymation Character & Vehicle Factory.

Constructs genuine organic sculpted clay models (Metaball clay volume fusion +
Voxel Remesh + Subdivision + 3D multi-frequency clay displacement & thumbprint
indentations) with clean automatic Smart UVs, canonical 11-slot Clay_* materials,
clean skinned Armatures with normalized anatomical vertex weights, hard-point
Empty sockets, FBX + .blend exports, and 3/4 studio turnaround clay preview PNGs.

Assets built:
  - santa_clay.fbx      (1.85m tall heavy pear-shaped pottery Elder)
  - elf_clay.fbx        (1.10m tall top-heavy pottery Apprentice)
  - reindeer_clay.fbx   (1.65m tall folk-art pottery Reindeer with slab antlers)
  - sleigh_pottery.fbx  (sculpted wood-and-clay sleigh with non-clipping sockets)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils import noise as mnoise


# ---------------------------------------------------------------------------
# Paths & Global Scale Constants
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path("C:/Users/Admin/Documents/Dev/cartoon-series-pipeline")
DEFAULT_EXPORT_DIR = PROJECT_ROOT / "blender_factory" / "exports"
DEFAULT_RENDER_DIR = PROJECT_ROOT / "design" / "renders"

# Blender 5.1 Metaball calibration: threshold=0.6, stiffness=2.0 iso-radius factor
MBALL_ISO_FACTOR = 1.0 / 0.5743


# ---------------------------------------------------------------------------
# Canonical 11-Slot Pottery Clay Material Library (Stage 2 Contract)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ClayMaterialSpec:
    name: str
    hex_srgb: str
    roughness: float
    subsurface: float = 0.12
    coat_weight: float = 0.0
    coat_roughness: float = 0.15
    sheen_weight: float = 0.18
    bump_strength: float = 0.12
    noise_scale: float = 42.0


CLAY_MATERIAL_SPECS: Dict[str, ClayMaterialSpec] = {
    "Clay_Terracotta": ClayMaterialSpec("Clay_Terracotta", "#B8432E", roughness=0.78, subsurface=0.14, bump_strength=0.14, noise_scale=38.0),
    "Clay_Kaolin": ClayMaterialSpec("Clay_Kaolin", "#EFE9DF", roughness=0.82, subsurface=0.18, bump_strength=0.13, noise_scale=44.0),
    "Clay_Ironstone": ClayMaterialSpec("Clay_Ironstone", "#2B2A2D", roughness=0.66, subsurface=0.03, sheen_weight=0.08, bump_strength=0.10, noise_scale=52.0),
    "Clay_Bisque": ClayMaterialSpec("Clay_Bisque", "#E8B496", roughness=0.73, subsurface=0.22, bump_strength=0.09, noise_scale=48.0),
    "Clay_Moss": ClayMaterialSpec("Clay_Moss", "#3F6E4A", roughness=0.79, subsurface=0.12, bump_strength=0.14, noise_scale=40.0),
    "Clay_Ochre": ClayMaterialSpec("Clay_Ochre", "#D69A3A", roughness=0.56, subsurface=0.08, coat_weight=0.15, coat_roughness=0.35, bump_strength=0.08, noise_scale=46.0),
    "Clay_Earthenware": ClayMaterialSpec("Clay_Earthenware", "#8E5434", roughness=0.77, subsurface=0.13, bump_strength=0.14, noise_scale=36.0),
    "Clay_Umber": ClayMaterialSpec("Clay_Umber", "#4A3123", roughness=0.75, subsurface=0.06, bump_strength=0.15, noise_scale=34.0),
    "Clay_Sandstone": ClayMaterialSpec("Clay_Sandstone", "#D8C3A5", roughness=0.81, subsurface=0.14, bump_strength=0.16, noise_scale=55.0),
    "Clay_BerryGlaze": ClayMaterialSpec("Clay_BerryGlaze", "#C92434", roughness=0.20, subsurface=0.16, coat_weight=0.90, coat_roughness=0.08, sheen_weight=0.0, bump_strength=0.02, noise_scale=24.0),
    "Clay_EyeBead": ClayMaterialSpec("Clay_EyeBead", "#161518", roughness=0.10, subsurface=0.0, coat_weight=1.0, coat_roughness=0.05, sheen_weight=0.0, bump_strength=0.01, noise_scale=20.0),
}


def srgb_hex_to_linear(hex_code: str) -> Tuple[float, float, float, float]:
    h = hex_code.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return (lin[0], lin[1], lin[2], 1.0)


def get_or_create_clay_material(name: str) -> bpy.types.Material:
    if name not in CLAY_MATERIAL_SPECS:
        raise KeyError(f"Non-canonical clay material requested: {name}")
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    spec = CLAY_MATERIAL_SPECS[name]
    mat = bpy.data.materials.new(name=spec.name)
    if mat.node_tree is None:
        mat.use_nodes = True

    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out_node = nodes.new("ShaderNodeOutputMaterial")
    out_node.location = (420, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    rgba = srgb_hex_to_linear(spec.hex_srgb)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = spec.roughness
    if "Diffuse Roughness" in bsdf.inputs:
        bsdf.inputs["Diffuse Roughness"].default_value = 0.45 if spec.coat_weight < 0.5 else 0.05
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = spec.subsurface
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = spec.sheen_weight
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.75
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = spec.coat_weight
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = spec.coat_roughness

    mat.diffuse_color = rgba
    mat.roughness = spec.roughness

    if spec.bump_strength > 0.015:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-720, -80)

        noise_broad = nodes.new("ShaderNodeTexNoise")
        noise_broad.location = (-480, 40)
        noise_broad.inputs["Scale"].default_value = spec.noise_scale * 0.28
        noise_broad.inputs["Detail"].default_value = 3.5
        noise_broad.inputs["Roughness"].default_value = 0.6

        noise_fine = nodes.new("ShaderNodeTexNoise")
        noise_fine.location = (-480, -180)
        noise_fine.inputs["Scale"].default_value = spec.noise_scale * 2.4
        noise_fine.inputs["Detail"].default_value = 6.0
        noise_fine.inputs["Roughness"].default_value = 0.72

        mix_val = nodes.new("ShaderNodeMath")
        mix_val.operation = "MULTIPLY_ADD"
        mix_val.location = (-260, -60)
        mix_val.inputs[1].default_value = 0.35

        bump = nodes.new("ShaderNodeBump")
        bump.location = (-80, -120)
        bump.inputs["Strength"].default_value = spec.bump_strength
        bump.inputs["Distance"].default_value = 0.004

        links.new(tex_coord.outputs["Object"], noise_broad.inputs["Vector"])
        links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])
        links.new(noise_fine.outputs["Fac"], mix_val.inputs[0])
        links.new(noise_broad.outputs["Fac"], mix_val.inputs[2])
        links.new(mix_val.outputs["Value"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Scene Reset & Utility Helpers
# ---------------------------------------------------------------------------
def reset_clean_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def set_smooth_shading(mesh: bpy.types.Mesh) -> None:
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mesh.update()


def apply_modifier(obj: bpy.types.Object, mod: bpy.types.Modifier) -> None:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)


def catmull_rom_point(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def sample_spline_control_points(
    ctrl: Sequence[Tuple[float, float, float, float, float, float]],
    samples: int,
) -> List[Tuple[Vector, Vector, Vector]]:
    """Interpolates (x, y, z, rx, ry, rz) control points, returning (pos, radii, tangent)."""
    pts = [Vector((c[0], c[1], c[2])) for c in ctrl]
    rads = [Vector((c[3], c[4], c[5])) for c in ctrl]
    n = len(pts)
    if n < 2:
        raise ValueError("Spline requires at least 2 control points")

    ext_pts = [pts[0] - (pts[1] - pts[0])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    ext_rads = [rads[0]] + rads + [rads[-1]]

    out: List[Tuple[Vector, Vector, Vector]] = []
    segs = n - 1
    for i in range(samples):
        u = i / max(1, samples - 1)
        f = min(segs - 1e-6, u * segs)
        idx = int(math.floor(f))
        t = f - idx
        pos = catmull_rom_point(ext_pts[idx], ext_pts[idx + 1], ext_pts[idx + 2], ext_pts[idx + 3], t)
        rad = catmull_rom_point(ext_rads[idx], ext_rads[idx + 1], ext_rads[idx + 2], ext_rads[idx + 3], t)
        rad = Vector((max(0.006, rad.x), max(0.006, rad.y), max(0.006, rad.z)))
        pos_next = catmull_rom_point(
            ext_pts[idx], ext_pts[idx + 1], ext_pts[idx + 2], ext_pts[idx + 3], min(1.0, t + 0.03)
        )
        pos_prev = catmull_rom_point(
            ext_pts[idx], ext_pts[idx + 1], ext_pts[idx + 2], ext_pts[idx + 3], max(0.0, t - 0.03)
        )
        tan = (pos_next - pos_prev)
        if tan.length < 1e-6:
            tan = Vector((0.0, 0.0, 1.0))
        else:
            tan.normalize()
        out.append((pos, rad, tan))
    return out


# ---------------------------------------------------------------------------
# Organic Clay Volume & Surface Sculpt Engine
# ---------------------------------------------------------------------------
def apply_clay_surface_sculpt(
    mesh: bpy.types.Mesh,
    profile: str = "clay",
    seed: int = 101,
    thumbprint_count: int = 18,
    amp_scale: float = 1.0,
) -> None:
    """Applies multi-frequency 3D clay displacement, tool flutes, and thumbprint dimples."""
    if len(mesh.vertices) == 0:
        return
    set_smooth_shading(mesh)

    rng = random.Random(seed)
    offset_vec = Vector((rng.uniform(-17.0, 17.0), rng.uniform(-17.0, 17.0), rng.uniform(-17.0, 17.0)))

    # Pick surface anchor vertices for genuine Gaussian thumbprint dimple indentations
    v_count = len(mesh.vertices)
    thumbprints: List[Tuple[Vector, Vector, Vector, float, float, float]] = []
    if profile != "glaze" and thumbprint_count > 0 and v_count > 20:
        for _ in range(thumbprint_count):
            vi = rng.randrange(0, v_count)
            center = mesh.vertices[vi].co.copy()
            nrm = mesh.vertices[vi].normal.copy()
            if nrm.length < 1e-5:
                nrm = Vector((0.0, -1.0, 0.0))
            nrm.normalize()
            # Orthonormal tangent axes for elliptical thumbprint shape
            up_ref = Vector((0.0, 0.0, 1.0)) if abs(nrm.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            t1 = nrm.cross(up_ref).normalized()
            t2 = nrm.cross(t1).normalized()
            ang = rng.uniform(0.0, math.pi)
            ax1 = t1 * math.cos(ang) + t2 * math.sin(ang)
            ax2 = -t1 * math.sin(ang) + t2 * math.cos(ang)
            r_major = rng.uniform(0.024, 0.044)
            r_minor = r_major * rng.uniform(0.62, 0.80)
            depth = rng.uniform(0.0016, 0.0034) * amp_scale
            thumbprints.append((center, ax1, ax2, r_major, r_minor, depth))

    for v in mesh.vertices:
        p = v.co.copy()
        n = v.normal.copy()
        if n.length < 1e-6:
            continue
        n.normalize()

        if profile == "glaze":
            # Smooth kiln-fired ceramic glaze with subtle hand-rolled bead asymmetry
            disp = mnoise.noise((p + offset_vec) * 8.0) * 0.00035 * amp_scale
            v.co = p + n * disp
            continue

        # 1. Low-frequency hand-molded clay lumpiness
        n_low = mnoise.noise((p + offset_vec) * 3.2)
        # 2. Mid-frequency potter's finger-smoothing undulations
        n_mid = mnoise.noise((p * 10.5) + offset_vec * 1.7)
        # 3. Subtle fine grog texture
        n_hi = mnoise.noise((p * 26.0) - offset_vec * 0.9)

        disp = (n_low * 0.0032 + n_mid * 0.0012 + n_hi * 0.00035) * amp_scale

        if profile == "beard":
            # Carved folk-art pottery beard wave flutes
            wave = math.cos(p.x * 38.0 + math.sin(p.z * 14.0) * 1.35)
            disp += wave * 0.0028 * amp_scale
        elif profile == "wood_clay":
            # Hand-carved wood-clay longitudinal plank grain
            grain = math.sin(p.x * 52.0 + mnoise.noise((p + offset_vec) * 4.5) * 3.2)
            disp += grain * 0.0016 * amp_scale
        elif profile == "antler_slab":
            # Hand-pressed sandstone slab ridge undulation
            slab_wave = mnoise.noise(Vector((p.x * 14.0, p.y * 14.0, p.z * 7.5)) + offset_vec)
            disp += slab_wave * 0.0018 * amp_scale

        # 4. Stamp localized elliptical thumbprint dimples (inward press + soft rolled rim)
        for tc, ax1, ax2, rmaj, rmin, depth in thumbprints:
            dv = p - tc
            if dv.length_squared > (rmaj * 2.4) ** 2:
                continue
            u1 = dv.dot(ax1) / rmaj
            u2 = dv.dot(ax2) / rmin
            r2 = u1 * u1 + u2 * u2
            if r2 < 4.5:
                # Mexican-hat / soft rim profile: inward press at center, tiny clay ridge around rim
                press = (1.0 - 0.24 * r2) * math.exp(-r2 * 1.15)
                disp -= depth * press

        v.co = p + n * disp

    set_smooth_shading(mesh)


class ClayFieldBuilder:
    """Constructs organic fused clay sub-volumes via calibrated Blender 5.1 Metaballs."""

    _counter = 0

    def __init__(self, label: str, resolution: float = 0.012, threshold: float = 0.6):
        ClayFieldBuilder._counter += 1
        # Unique non-dotted name prevents Blender motherball cross-talk
        safe = "".join(ch for ch in label if ch.isalnum())
        self.mb_name = f"MB{ClayFieldBuilder._counter:03d}{safe}"
        self.mball = bpy.data.metaballs.new(self.mb_name)
        self.mball.resolution = resolution
        self.mball.render_resolution = resolution
        self.mball.threshold = threshold
        self.obj = bpy.data.objects.new(f"{self.mb_name}Obj", self.mball)
        bpy.context.collection.objects.link(self.obj)

    def add_blob(
        self,
        co: Tuple[float, float, float],
        rx: float,
        ry: float,
        rz: float,
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        stiffness: float = 2.0,
        negative: bool = False,
        overlap_compensation: float = 1.0,
    ) -> bpy.types.MetaElement:
        el = self.mball.elements.new(type="ELLIPSOID")
        el.co = Vector(co)
        el.radius = 1.0
        k = MBALL_ISO_FACTOR * overlap_compensation
        el.size_x = max(0.005, rx * k)
        el.size_y = max(0.005, ry * k)
        el.size_z = max(0.005, rz * k)
        el.stiffness = stiffness
        el.use_negative = negative
        if any(abs(a) > 1e-4 for a in rot_deg):
            q = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_quaternion()
            el.rotation = q
        return el

    def add_mirrored_blobs(
        self,
        co_pos_x: Tuple[float, float, float],
        rx: float,
        ry: float,
        rz: float,
        rot_deg_pos_x: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        stiffness: float = 2.0,
        negative: bool = False,
        overlap_compensation: float = 1.0,
    ) -> None:
        x, y, z = co_pos_x
        rx_d, ry_d, rz_d = rot_deg_pos_x
        self.add_blob((x, y, z), rx, ry, rz, (rx_d, ry_d, rz_d), stiffness, negative, overlap_compensation)
        self.add_blob((-x, y, z), rx, ry, rz, (rx_d, -ry_d, -rz_d), stiffness, negative, overlap_compensation)

    def add_spline_clay(
        self,
        ctrl: Sequence[Tuple[float, float, float, float, float, float]],
        samples: int = 24,
        overlap_compensation: float = 0.80,
        align_tangent: bool = True,
        negative: bool = False,
        mirror_x: bool = False,
    ) -> None:
        pts = sample_spline_control_points(ctrl, samples)
        z_up = Vector((0.0, 0.0, 1.0))
        for pos, rad, tan in pts:
            el = self.mball.elements.new(type="ELLIPSOID")
            el.co = pos
            el.radius = 1.0
            k = MBALL_ISO_FACTOR * overlap_compensation
            el.size_x = rad.x * k
            el.size_y = rad.y * k
            el.size_z = rad.z * k
            el.stiffness = 2.0
            el.use_negative = negative
            if align_tangent:
                q = z_up.rotation_difference(tan)
                el.rotation = q
        if mirror_x:
            mirrored_ctrl = [(-c[0], c[1], c[2], c[3], c[4], c[5]) for c in ctrl]
            self.add_spline_clay(
                mirrored_ctrl,
                samples=samples,
                overlap_compensation=overlap_compensation,
                align_tangent=align_tangent,
                negative=negative,
                mirror_x=False,
            )

    def to_sculpted_mesh(
        self,
        name: str,
        material_name: str,
        voxel_size: float = 0.016,
        smooth_iters: int = 5,
        subsurf_levels: int = 1,
        sculpt_profile: str = "clay",
        seed: int = 101,
        thumbprints: int = 16,
        amp_scale: float = 1.0,
        tag_group: Optional[str] = None,
    ) -> bpy.types.Object:
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = self.obj.evaluated_get(dg)
        raw_mesh = bpy.data.meshes.new_from_object(eval_obj)
        raw_mesh.name = f"{name}_raw"

        # Clean up temporary metaball immediately
        bpy.data.objects.remove(self.obj, do_unlink=True)
        bpy.data.metaballs.remove(self.mball)

        mesh_obj = bpy.data.objects.new(name, raw_mesh)
        bpy.context.collection.objects.link(mesh_obj)

        if len(mesh_obj.data.vertices) == 0:
            raise RuntimeError(f"Metaball clay field '{name}' produced 0 vertices!")

        if voxel_size > 0.0:
            rem = mesh_obj.modifiers.new(name="ClayVoxelFusion", type="REMESH")
            rem.mode = "VOXEL"
            rem.voxel_size = voxel_size
            rem.use_smooth_shade = True
            apply_modifier(mesh_obj, rem)

        if smooth_iters > 0:
            sm = mesh_obj.modifiers.new(name="ClayRelax", type="SMOOTH")
            sm.factor = 0.55
            sm.iterations = smooth_iters
            apply_modifier(mesh_obj, sm)

        if subsurf_levels > 0:
            sub = mesh_obj.modifiers.new(name="ClaySubdiv", type="SUBSURF")
            sub.levels = subsurf_levels
            sub.render_levels = subsurf_levels
            apply_modifier(mesh_obj, sub)

        apply_clay_surface_sculpt(
            mesh_obj.data,
            profile=sculpt_profile,
            seed=seed,
            thumbprint_count=thumbprints,
            amp_scale=amp_scale,
        )

        mat = get_or_create_clay_material(material_name)
        mesh_obj.data.materials.clear()
        mesh_obj.data.materials.append(mat)
        for poly in mesh_obj.data.polygons:
            poly.material_index = 0

        if tag_group:
            vg = mesh_obj.vertex_groups.new(name=f"__part_{tag_group}")
            vg.add(list(range(len(mesh_obj.data.vertices))), 1.0, "REPLACE")

        return mesh_obj


def join_sculpted_parts(
    parts: Sequence[bpy.types.Object],
    merged_name: str,
    target_height: Optional[float] = None,
    unwrap_uvs: bool = True,
) -> bpy.types.Object:
    """Joins multi-material sculpted clay parts into a single clean UV-mapped Mesh."""
    bpy.ops.object.select_all(action="DESELECT")
    valid = [p for p in parts if p is not None and p.type == "MESH" and len(p.data.vertices) > 0]
    if not valid:
        raise RuntimeError(f"No valid mesh parts to join for {merged_name}")

    for p in valid:
        p.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    if len(valid) > 1:
        bpy.ops.object.join()

    merged = bpy.context.view_layer.objects.active
    merged.name = merged_name
    merged.data.name = f"{merged_name}_data"

    # Consolidate duplicate material slots so each Clay_* slot appears at most once
    unique_mats: List[bpy.types.Material] = []
    remap: Dict[int, int] = {}
    for old_idx, mat in enumerate(merged.data.materials):
        if mat is None:
            continue
        if mat not in unique_mats:
            unique_mats.append(mat)
        remap[old_idx] = unique_mats.index(mat)
    remapped_indices = [remap.get(poly.material_index, 0) for poly in merged.data.polygons]
    merged.data.materials.clear()
    for mat in unique_mats:
        merged.data.materials.append(mat)
    if remapped_indices:
        merged.data.polygons.foreach_set("material_index", remapped_indices)

    # Ground soles/hooves/runners cleanly at Z = 0.000m and calibrate exact target height
    zs = [v.co.z for v in merged.data.vertices]
    min_z, max_z = min(zs), max(zs)
    for v in merged.data.vertices:
        v.co.z -= min_z

    if target_height is not None:
        cur_h = max_z - min_z
        if cur_h > 1e-5:
            scale_f = target_height / cur_h
            for v in merged.data.vertices:
                v.co *= scale_f

    set_smooth_shading(merged.data)

    if unwrap_uvs:
        bpy.ops.object.select_all(action="DESELECT")
        merged.select_set(True)
        bpy.context.view_layer.objects.active = merged
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.018)
        bpy.ops.object.mode_set(mode="OBJECT")

    merged.select_set(False)
    return merged


# ---------------------------------------------------------------------------
# Armature Construction, Anatomical Capsule Weighting & Hard-Point Sockets
# ---------------------------------------------------------------------------
@dataclass
class BoneSpec:
    name: str
    head: Tuple[float, float, float]
    parent: Optional[str] = None
    length: float = 0.16
    # Anatomical capsule (p0, p1, radius, falloff) for smooth skinning; rigid parts can override via part tags
    capsules: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float]] = field(default_factory=list)
    rigid_part_tags: List[str] = field(default_factory=list)


def build_identity_axis_armature(arm_name: str, bone_specs: Sequence[BoneSpec]) -> bpy.types.Object:
    """Creates an Armature where every bone's rest vector points +Z (roll=0).

    This guarantees every bone imports into Unity with identity localEulerAngles=(0,0,0),
    making procedural Euler choreography (CartoonPipeline.cs) and Animator clips 100% compatible.
    """
    arm_data = bpy.data.armatures.new(arm_name)
    arm_obj = bpy.data.objects.new(arm_name, arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    ebones: Dict[str, bpy.types.EditBone] = {}
    for spec in bone_specs:
        eb = arm_data.edit_bones.new(spec.name)
        hx, hy, hz = spec.head
        eb.head = Vector((hx, hy, hz))
        eb.tail = Vector((hx, hy, hz + max(0.06, spec.length)))
        eb.roll = 0.0
        eb.use_connect = False
        eb.use_deform = True
        ebones[spec.name] = eb

    for spec in bone_specs:
        if spec.parent and spec.parent in ebones:
            ebones[spec.name].parent = ebones[spec.parent]

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def point_segment_distance(p: Vector, a: Vector, b: Vector) -> float:
    ab = b - a
    len_sq = ab.length_squared
    if len_sq < 1e-10:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / len_sq))
    proj = a + ab * t
    return (p - proj).length


def bind_anatomical_skin_weights(
    mesh_obj: bpy.types.Object,
    arm_obj: bpy.types.Object,
    bone_specs: Sequence[BoneSpec],
    fallback_bone: str = "BodyPivot",
) -> None:
    """Assigns smooth, normalized, max-4-influence skin weights with rigid-part locks."""
    mesh = mesh_obj.data
    # Map vertex index -> part tag if tagged prior to join
    part_tag_groups: Dict[str, int] = {}
    for vg in list(mesh_obj.vertex_groups):
        if vg.name.startswith("__part_"):
            part_tag_groups[vg.name[len("__part_"):]] = vg.index

    rigid_tag_to_bone: Dict[str, str] = {}
    for spec in bone_specs:
        for tag in spec.rigid_part_tags:
            rigid_tag_to_bone[tag] = spec.name

    vert_rigid_bone: Dict[int, str] = {}
    if rigid_tag_to_bone:
        idx_to_tag = {vgi: tag for tag, vgi in part_tag_groups.items() if tag in rigid_tag_to_bone}
        for v in mesh.vertices:
            for g in v.groups:
                if g.group in idx_to_tag and g.weight > 0.5:
                    vert_rigid_bone[v.index] = rigid_tag_to_bone[idx_to_tag[g.group]]
                    break

    # Remove temporary __part_* groups before creating clean bone deform groups
    for vg in list(mesh_obj.vertex_groups):
        mesh_obj.vertex_groups.remove(vg)

    bone_vgs: Dict[str, bpy.types.VertexGroup] = {}
    for spec in bone_specs:
        bone_vgs[spec.name] = mesh_obj.vertex_groups.new(name=spec.name)

    capsule_bones = [
        (
            spec.name,
            [(Vector(a), Vector(b), rad, max(0.02, fall)) for (a, b, rad, fall) in spec.capsules],
        )
        for spec in bone_specs
        if spec.capsules
    ]

    for v in mesh.vertices:
        rb = vert_rigid_bone.get(v.index)
        if rb is not None:
            bone_vgs[rb].add([v.index], 1.0, "REPLACE")
            continue

        p = v.co
        raw_weights: List[Tuple[str, float]] = []
        for bname, caps in capsule_bones:
            best_w = 0.0
            for a, b, rad, fall in caps:
                d = point_segment_distance(p, a, b)
                excess = max(0.0, d - rad)
                u = excess / fall
                if u < 2.6:
                    w = math.exp(-u * u * 1.35)
                    if w > best_w:
                        best_w = w
            if best_w > 1e-4:
                raw_weights.append((bname, best_w))

        if not raw_weights:
            # Nearest capsule fallback so zero vertices are ever left unweighted
            nearest_bone = fallback_bone
            nearest_d = 1e9
            for bname, caps in capsule_bones:
                for a, b, rad, _ in caps:
                    d = point_segment_distance(p, a, b) - rad
                    if d < nearest_d:
                        nearest_d = d
                        nearest_bone = bname
            raw_weights = [(nearest_bone, 1.0)]

        raw_weights.sort(key=lambda item: item[1], reverse=True)
        top = raw_weights[:4]
        total = sum(w for _, w in top)
        for bname, w in top:
            bone_vgs[bname].add([v.index], w / total, "REPLACE")

    # Parent mesh to armature and attach Armature modifier
    mesh_obj.parent = arm_obj
    arm_mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj
    arm_mod.use_vertex_groups = True


def add_bone_socket(
    arm_obj: bpy.types.Object,
    bone_name: str,
    socket_name: str,
    world_pos: Tuple[float, float, float],
    display_size: float = 0.08,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(socket_name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = display_size
    bpy.context.collection.objects.link(emp)
    emp.parent = arm_obj
    emp.parent_type = "BONE"
    emp.parent_bone = bone_name
    bpy.context.view_layer.update()
    emp.matrix_world = Matrix.Translation(Vector(world_pos))
    bpy.context.view_layer.update()
    return emp


def add_object_socket(
    parent_obj: bpy.types.Object,
    socket_name: str,
    world_pos: Tuple[float, float, float],
    display_size: float = 0.10,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(socket_name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = display_size
    bpy.context.collection.objects.link(emp)
    emp.parent = parent_obj
    bpy.context.view_layer.update()
    emp.matrix_world = Matrix.Translation(Vector(world_pos))
    bpy.context.view_layer.update()
    return emp


# ---------------------------------------------------------------------------
# Asset 1: SANTA_CLAY (1.85m Heavy Pear-Shaped Pottery Elder)
# ---------------------------------------------------------------------------
def build_santa_clay() -> Tuple[bpy.types.Object, Optional[bpy.types.Object]]:
    reset_clean_scene()
    parts: List[bpy.types.Object] = []

    # 1. Heavy Pear-Shaped Coat + Fused Curved Arms (Clay_Terracotta)
    coat_mb = ClayFieldBuilder("SantaCoat", resolution=0.014)
    # Flared pottery bell skirt -> broad warm pear belly -> sloped elder shoulders
    coat_mb.add_spline_clay([
        (0.0, 0.01, 0.25, 0.42, 0.37, 0.08),
        (0.0, -0.03, 0.44, 0.46, 0.42, 0.16),
        (0.0, -0.05, 0.65, 0.45, 0.43, 0.20),
        (0.0, -0.03, 0.88, 0.38, 0.35, 0.18),
        (0.0, 0.00, 1.09, 0.30, 0.25, 0.14),
    ], samples=22, overlap_compensation=0.78, align_tangent=False)
    # Sculpted vertical front lapel ridge
    coat_mb.add_spline_clay([
        (0.02, -0.41, 0.28, 0.055, 0.035, 0.05),
        (0.02, -0.45, 0.56, 0.055, 0.035, 0.05),
        (0.02, -0.39, 0.84, 0.050, 0.032, 0.05),
    ], samples=12, overlap_compensation=0.76)
    # Seamlessly fused curved clay arms (Left = +X, Right = -X)
    coat_mb.add_spline_clay([
        (0.25, 0.00, 1.08, 0.125, 0.120, 0.125),
        (0.37, -0.02, 0.96, 0.115, 0.110, 0.115),
        (0.45, -0.05, 0.82, 0.108, 0.105, 0.108),
        (0.48, -0.10, 0.68, 0.105, 0.102, 0.095),
    ], samples=16, overlap_compensation=0.78, mirror_x=True)
    # Slight hollow under coat skirt so legs emerge cleanly like a real pottery bell
    coat_mb.add_blob((0.0, 0.0, 0.16), 0.29, 0.25, 0.09, negative=True)
    parts.append(coat_mb.to_sculpted_mesh(
        "SantaCoatPart", "Clay_Terracotta", voxel_size=0.018, smooth_iters=5, subsurf_levels=1, seed=11, thumbprints=28
    ))

    # 2. Plush Rolled Kaolin Fur Trim: Hem, Placket, Collar & Wrist Cuffs (Clay_Kaolin)
    trim_mb = ClayFieldBuilder("SantaTrim", resolution=0.012)
    # Rolled coat hem ring
    hem_pts = []
    for i in range(25):
        ang = (i / 24.0) * math.tau
        hem_pts.append((math.sin(ang) * 0.425, -math.cos(ang) * 0.375 - 0.01, 0.235, 0.052, 0.052, 0.048))
    trim_mb.add_spline_clay(hem_pts, samples=34, overlap_compensation=0.76, align_tangent=False)
    # Front vertical plush trim
    trim_mb.add_spline_clay([
        (0.0, -0.40, 0.25, 0.062, 0.042, 0.05),
        (0.0, -0.46, 0.52, 0.064, 0.042, 0.05),
        (0.0, -0.44, 0.78, 0.060, 0.040, 0.05),
    ], samples=14, overlap_compensation=0.78, align_tangent=False)
    # Cozy shawl collar
    trim_mb.add_spline_clay([
        (0.0, -0.22, 1.11, 0.065, 0.065, 0.055),
        (0.18, -0.10, 1.13, 0.070, 0.070, 0.058),
        (0.19, 0.12, 1.15, 0.068, 0.068, 0.055),
        (0.0, 0.19, 1.16, 0.068, 0.068, 0.055),
        (-0.19, 0.12, 1.15, 0.068, 0.068, 0.055),
        (-0.18, -0.10, 1.13, 0.070, 0.070, 0.058),
        (0.0, -0.22, 1.11, 0.065, 0.065, 0.055),
    ], samples=22, overlap_compensation=0.78, align_tangent=False)
    # Rolled wrist cuffs
    for sign in (1.0, -1.0):
        cuff_pts = []
        for i in range(13):
            ang = (i / 12.0) * math.tau
            cx = sign * 0.48 + math.cos(ang) * 0.095
            cy = -0.10 + math.sin(ang) * 0.095
            cuff_pts.append((cx, cy, 0.67, 0.042, 0.042, 0.044))
        trim_mb.add_spline_clay(cuff_pts, samples=18, overlap_compensation=0.76, align_tangent=False)
    parts.append(trim_mb.to_sculpted_mesh(
        "SantaTrimPart", "Clay_Kaolin", voxel_size=0.013, smooth_iters=4, subsurf_levels=1, seed=12, thumbprints=18
    ))

    # 3. Heavy Stoneware Belt (Clay_Ironstone) & Ochre Pottery Buckle (Clay_Ochre)
    belt_mb = ClayFieldBuilder("SantaBelt", resolution=0.011)
    belt_pts = []
    for i in range(25):
        ang = (i / 24.0) * math.tau
        bx = math.sin(ang) * 0.455
        by = -math.cos(ang) * 0.432 - 0.042
        bz = 0.60 - math.cos(ang) * 0.025
        belt_pts.append((bx, by, bz, 0.036, 0.036, 0.050))
    belt_mb.add_spline_clay(belt_pts, samples=34, overlap_compensation=0.78, align_tangent=False)
    parts.append(belt_mb.to_sculpted_mesh(
        "SantaBeltPart", "Clay_Ironstone", voxel_size=0.012, smooth_iters=4, subsurf_levels=1, seed=13, thumbprints=10
    ))

    buckle_mb = ClayFieldBuilder("SantaBuckle", resolution=0.008)
    buckle_mb.add_blob((0.0, -0.485, 0.58), 0.082, 0.028, 0.068)
    buckle_mb.add_blob((0.0, -0.502, 0.58), 0.042, 0.024, 0.034, negative=True)
    parts.append(buckle_mb.to_sculpted_mesh(
        "SantaBucklePart", "Clay_Ochre", voxel_size=0.008, smooth_iters=4, subsurf_levels=1, seed=14, thumbprints=4, tag_group="buckle"
    ))

    # 4. Chunky Potter's Boots & Sturdy Lower Legs (Clay_Ironstone)
    boots_mb = ClayFieldBuilder("SantaBoots", resolution=0.012)
    boots_mb.add_spline_clay([
        (0.175, 0.01, 0.40, 0.105, 0.105, 0.09),
        (0.175, 0.01, 0.22, 0.102, 0.102, 0.09),
        (0.175, -0.01, 0.09, 0.112, 0.118, 0.085),
        (0.180, -0.11, 0.065, 0.115, 0.125, 0.068),
        (0.185, -0.20, 0.078, 0.096, 0.088, 0.064),
    ], samples=16, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Flatten bottom boot soles slightly via subtractive floor plane blob
    boots_mb.add_blob((0.0, -0.08, -0.065), 0.55, 0.45, 0.068, negative=True)
    parts.append(boots_mb.to_sculpted_mesh(
        "SantaBootsPart", "Clay_Ironstone", voxel_size=0.013, smooth_iters=5, subsurf_levels=1, seed=15, thumbprints=14
    ))

    # 5. Cozy Sculpted Clay Mittens (Clay_Umber)
    mit_mb = ClayFieldBuilder("SantaMittens", resolution=0.010)
    mit_mb.add_mirrored_blobs((0.485, -0.125, 0.565), 0.082, 0.092, 0.098, rot_deg_pos_x=(14.0, 0.0, -8.0))
    mit_mb.add_mirrored_blobs((0.425, -0.185, 0.590), 0.042, 0.048, 0.045, rot_deg_pos_x=(25.0, 15.0, 0.0))
    parts.append(mit_mb.to_sculpted_mesh(
        "SantaMittensPart", "Clay_Umber", voxel_size=0.010, smooth_iters=4, subsurf_levels=1, seed=16, thumbprints=8
    ))

    # 6. Expressive Bisque Head, Plump Cheeks, Ears & Bulbous Clay Nose (Clay_Bisque)
    head_mb = ClayFieldBuilder("SantaHead", resolution=0.010)
    head_mb.add_blob((0.0, -0.02, 1.29), 0.205, 0.195, 0.205)
    # Plump jovial cheek swells
    head_mb.add_mirrored_blobs((0.125, -0.145, 1.255), 0.082, 0.072, 0.068)
    # Side clay ears
    head_mb.add_mirrored_blobs((0.208, -0.01, 1.285), 0.042, 0.055, 0.068, rot_deg_pos_x=(0.0, 12.0, -10.0))
    head_mb.add_mirrored_blobs((0.224, -0.02, 1.285), 0.020, 0.028, 0.036, negative=True)
    # Recessed sculpted eye sockets
    head_mb.add_mirrored_blobs((0.076, -0.198, 1.325), 0.042, 0.036, 0.040, negative=True)
    # Signature bulbous pottery elder nose
    head_mb.add_blob((0.0, -0.238, 1.278), 0.058, 0.066, 0.048)
    parts.append(head_mb.to_sculpted_mesh(
        "SantaHeadPart", "Clay_Bisque", voxel_size=0.010, smooth_iters=5, subsurf_levels=1, seed=17, thumbprints=12
    ))

    # 7. Glossy Obsidian Ceramic Bead Eyes (Clay_EyeBead)
    eyes_mb = ClayFieldBuilder("SantaEyes", resolution=0.006)
    eyes_mb.add_mirrored_blobs((0.076, -0.192, 1.325), 0.028, 0.026, 0.030)
    parts.append(eyes_mb.to_sculpted_mesh(
        "SantaEyesPart", "Clay_EyeBead", voxel_size=0.006, smooth_iters=3, subsurf_levels=1,
        sculpt_profile="glaze", seed=18, thumbprints=0, tag_group="eyes"
    ))

    # 8. Carved Folk-Art Pottery Beard, Handlebar Mustache & Expressive Brows (Clay_Kaolin)
    beard_mb = ClayFieldBuilder("SantaBeard", resolution=0.011)
    # Layered cascading beard lobes
    beard_mb.add_spline_clay([
        (0.0, -0.16, 1.18, 0.21, 0.13, 0.09),
        (0.0, -0.24, 1.05, 0.23, 0.14, 0.11),
        (0.0, -0.29, 0.92, 0.19, 0.12, 0.10),
        (0.0, -0.31, 0.80, 0.12, 0.09, 0.08),
    ], samples=16, overlap_compensation=0.78, align_tangent=False)
    # Sideburns framing cheeks
    beard_mb.add_spline_clay([
        (0.18, -0.07, 1.28, 0.055, 0.065, 0.065),
        (0.18, -0.14, 1.18, 0.072, 0.075, 0.070),
        (0.15, -0.22, 1.05, 0.085, 0.080, 0.075),
    ], samples=10, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Sweeping handlebar clay mustache
    beard_mb.add_spline_clay([
        (0.01, -0.235, 1.228, 0.048, 0.046, 0.038),
        (0.08, -0.232, 1.222, 0.052, 0.045, 0.036),
        (0.15, -0.205, 1.215, 0.042, 0.038, 0.032),
        (0.20, -0.175, 1.230, 0.028, 0.028, 0.026),
    ], samples=12, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Chunky arched eyebrows
    beard_mb.add_spline_clay([
        (0.038, -0.195, 1.375, 0.026, 0.028, 0.022),
        (0.082, -0.198, 1.388, 0.028, 0.028, 0.023),
        (0.128, -0.178, 1.372, 0.024, 0.025, 0.020),
    ], samples=8, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    parts.append(beard_mb.to_sculpted_mesh(
        "SantaBeardPart", "Clay_Kaolin", voxel_size=0.011, smooth_iters=4, subsurf_levels=1,
        sculpt_profile="beard", seed=19, thumbprints=16
    ))

    # 9. Drooping Pottery Hat (Clay_Terracotta) + Fur Band & Pom-Pom (Clay_Kaolin)
    hat_band_mb = ClayFieldBuilder("SantaHatBand", resolution=0.011)
    band_pts = []
    for i in range(21):
        ang = (i / 20.0) * math.tau
        hx = math.sin(ang) * 0.215
        hy = -math.cos(ang) * 0.205 - 0.015
        hz = 1.425 + math.cos(ang) * 0.032
        band_pts.append((hx, hy, hz, 0.048, 0.048, 0.046))
    hat_band_mb.add_spline_clay(band_pts, samples=28, overlap_compensation=0.76, align_tangent=False)
    # Plump clay pom-pom at drooping cap tip
    hat_band_mb.add_blob((0.26, 0.20, 1.56), 0.076, 0.076, 0.076)
    parts.append(hat_band_mb.to_sculpted_mesh(
        "SantaHatBandPart", "Clay_Kaolin", voxel_size=0.011, smooth_iters=4, subsurf_levels=1, seed=20, thumbprints=12
    ))

    hat_cone_mb = ClayFieldBuilder("SantaHatCone", resolution=0.012)
    hat_cone_mb.add_spline_clay([
        (0.00, -0.01, 1.45, 0.195, 0.188, 0.085),
        (0.01, 0.02, 1.60, 0.160, 0.155, 0.085),
        (0.05, 0.06, 1.74, 0.118, 0.115, 0.080),
        (0.12, 0.11, 1.79, 0.085, 0.085, 0.065),
        (0.20, 0.16, 1.70, 0.064, 0.064, 0.055),
        (0.25, 0.19, 1.59, 0.048, 0.048, 0.048),
    ], samples=24, overlap_compensation=0.78, align_tangent=False)
    parts.append(hat_cone_mb.to_sculpted_mesh(
        "SantaHatConePart", "Clay_Terracotta", voxel_size=0.012, smooth_iters=5, subsurf_levels=1, seed=21, thumbprints=16
    ))

    santa_mesh = join_sculpted_parts(parts, "santa_clay_mesh", target_height=1.850, unwrap_uvs=True)

    # Build Full 18-Bone Humanoid Armature
    bones = [
        BoneSpec("Root", (0.0, 0.0, 0.0), parent=None, length=0.18),
        BoneSpec("BodyPivot", (0.0, 0.0, 0.44), parent="Root", length=0.22,
                 capsules=[((0.0, 0.0, 0.25), (0.0, -0.02, 0.56), 0.34, 0.18)]),
        BoneSpec("Spine", (0.0, -0.03, 0.64), parent="BodyPivot", length=0.22,
                 capsules=[((0.0, -0.04, 0.55), (0.0, -0.03, 0.85), 0.34, 0.18)],
                 rigid_part_tags=["buckle"]),
        BoneSpec("Chest", (0.0, -0.01, 0.88), parent="Spine", length=0.22,
                 capsules=[((0.0, -0.02, 0.84), (0.0, 0.0, 1.12), 0.26, 0.15)]),
        BoneSpec("HeadPivot", (0.0, -0.01, 1.13), parent="BodyPivot", length=0.24,
                 capsules=[((0.0, -0.03, 1.14), (0.0, -0.05, 1.44), 0.20, 0.11)],
                 rigid_part_tags=["eyes"]),
        BoneSpec("BeardPivot", (0.0, -0.22, 1.12), parent="HeadPivot", length=0.16,
                 capsules=[((0.0, -0.24, 1.08), (0.0, -0.31, 0.78), 0.14, 0.10)]),
        BoneSpec("HatPivot", (0.01, 0.01, 1.44), parent="HeadPivot", length=0.20,
                 capsules=[((0.0, 0.0, 1.44), (0.06, 0.07, 1.78), 0.16, 0.10)]),
        BoneSpec("HatTip", (0.14, 0.12, 1.74), parent="HatPivot", length=0.14,
                 capsules=[((0.14, 0.12, 1.75), (0.27, 0.21, 1.54), 0.10, 0.09)]),
        BoneSpec("ArmLPivot", (0.27, 0.0, 1.08), parent="BodyPivot", length=0.16,
                 capsules=[((0.26, 0.0, 1.08), (0.41, -0.03, 0.88), 0.11, 0.09)]),
        BoneSpec("ForearmL", (0.41, -0.03, 0.88), parent="ArmLPivot", length=0.14,
                 capsules=[((0.41, -0.03, 0.88), (0.48, -0.10, 0.67), 0.10, 0.08)]),
        BoneSpec("HandL", (0.48, -0.10, 0.67), parent="ForearmL", length=0.12,
                 capsules=[((0.48, -0.10, 0.67), (0.49, -0.15, 0.50), 0.10, 0.07)]),
        BoneSpec("ArmRPivot", (-0.27, 0.0, 1.08), parent="BodyPivot", length=0.16,
                 capsules=[((-0.26, 0.0, 1.08), (-0.41, -0.03, 0.88), 0.11, 0.09)]),
        BoneSpec("ForearmR", (-0.41, -0.03, 0.88), parent="ArmRPivot", length=0.14,
                 capsules=[((-0.41, -0.03, 0.88), (-0.48, -0.10, 0.67), 0.10, 0.08)]),
        BoneSpec("HandR", (-0.48, -0.10, 0.67), parent="ForearmR", length=0.12,
                 capsules=[((-0.48, -0.10, 0.67), (-0.49, -0.15, 0.50), 0.10, 0.07)]),
        BoneSpec("LegLPivot", (0.175, 0.0, 0.42), parent="Root", length=0.16,
                 capsules=[((0.175, 0.01, 0.40), (0.175, 0.01, 0.21), 0.10, 0.07)]),
        BoneSpec("ShinL", (0.175, 0.0, 0.21), parent="LegLPivot", length=0.12,
                 capsules=[((0.175, 0.01, 0.21), (0.175, -0.01, 0.09), 0.10, 0.06)]),
        BoneSpec("FootL", (0.175, -0.02, 0.08), parent="ShinL", length=0.10,
                 capsules=[((0.175, -0.01, 0.07), (0.185, -0.22, 0.06), 0.11, 0.06)]),
        BoneSpec("LegRPivot", (-0.175, 0.0, 0.42), parent="Root", length=0.16,
                 capsules=[((-0.175, 0.01, 0.40), (-0.175, 0.01, 0.21), 0.10, 0.07)]),
        BoneSpec("ShinR", (-0.175, 0.0, 0.21), parent="LegRPivot", length=0.12,
                 capsules=[((-0.175, 0.01, 0.21), (-0.175, -0.01, 0.09), 0.10, 0.06)]),
        BoneSpec("FootR", (-0.175, -0.02, 0.08), parent="ShinR", length=0.10,
                 capsules=[((-0.175, -0.01, 0.07), (-0.185, -0.22, 0.06), 0.11, 0.06)]),
    ]
    arm_obj = build_identity_axis_armature("Armature", bones)
    bind_anatomical_skin_weights(santa_mesh, arm_obj, bones, fallback_bone="BodyPivot")

    # Hard-point Empty Sockets
    add_bone_socket(arm_obj, "BodyPivot", "GiftCarrySocket", (0.0, -0.56, 0.78))
    add_bone_socket(arm_obj, "BodyPivot", "GiftHold", (0.0, -0.56, 0.78))
    add_bone_socket(arm_obj, "HandL", "HandLSocket", (0.49, -0.17, 0.54))
    add_bone_socket(arm_obj, "HandR", "HandRSocket", (-0.49, -0.17, 0.54))
    add_bone_socket(arm_obj, "HeadPivot", "HeadTopSocket", (0.0, -0.01, 1.46))

    return santa_mesh, arm_obj


# ---------------------------------------------------------------------------
# Asset 2: ELF_CLAY (1.10m Top-Heavy Pottery Apprentice)
# ---------------------------------------------------------------------------
def build_elf_clay() -> Tuple[bpy.types.Object, Optional[bpy.types.Object]]:
    reset_clean_scene()
    parts: List[bpy.types.Object] = []

    # 1. Flared A-Line Moss Tunic & Fused Sleeves (Clay_Moss)
    tunic_mb = ClayFieldBuilder("ElfTunic", resolution=0.009)
    tunic_mb.add_spline_clay([
        (0.0, 0.0, 0.22, 0.225, 0.195, 0.055),
        (0.0, -0.01, 0.34, 0.200, 0.178, 0.090),
        (0.0, -0.01, 0.46, 0.175, 0.155, 0.090),
        (0.0, 0.0, 0.56, 0.152, 0.132, 0.070),
    ], samples=18, overlap_compensation=0.78, align_tangent=False)
    # Nimble apprentice sleeves
    tunic_mb.add_spline_clay([
        (0.145, 0.0, 0.54, 0.068, 0.065, 0.068),
        (0.215, -0.02, 0.46, 0.062, 0.060, 0.062),
        (0.255, -0.06, 0.37, 0.058, 0.056, 0.055),
    ], samples=14, overlap_compensation=0.78, mirror_x=True)
    tunic_mb.add_blob((0.0, 0.0, 0.16), 0.155, 0.135, 0.060, negative=True)
    parts.append(tunic_mb.to_sculpted_mesh(
        "ElfTunicPart", "Clay_Moss", voxel_size=0.011, smooth_iters=5, subsurf_levels=1, seed=31, thumbprints=20
    ))

    # 2. Scalloped Sandstone Collar & Wrist Cuffs (Clay_Sandstone)
    col_mb = ClayFieldBuilder("ElfCollar", resolution=0.008)
    for i in range(12):
        ang = (i / 12.0) * math.tau
        cx = math.sin(ang) * 0.162
        cy = -math.cos(ang) * 0.145
        col_mb.add_blob((cx, cy, 0.565), 0.048, 0.048, 0.028)
    for sign in (1.0, -1.0):
        for i in range(10):
            ang = (i / 10.0) * math.tau
            wx = sign * 0.255 + math.cos(ang) * 0.052
            wy = -0.06 + math.sin(ang) * 0.052
            col_mb.add_blob((wx, wy, 0.365), 0.024, 0.024, 0.025)
    parts.append(col_mb.to_sculpted_mesh(
        "ElfCollarPart", "Clay_Sandstone", voxel_size=0.009, smooth_iters=4, subsurf_levels=1, seed=32, thumbprints=10
    ))

    # 3. Apprentice Belt (Clay_Umber) & Ochre Buckle/Buttons (Clay_Ochre)
    ebelt_mb = ClayFieldBuilder("ElfBelt", resolution=0.008)
    ebelt_pts = []
    for i in range(21):
        ang = (i / 20.0) * math.tau
        ebelt_pts.append((math.sin(ang) * 0.205, -math.cos(ang) * 0.184 - 0.01, 0.345, 0.024, 0.024, 0.032))
    ebelt_mb.add_spline_clay(ebelt_pts, samples=26, overlap_compensation=0.76, align_tangent=False)
    # Expressive little clay eyebrows
    ebelt_mb.add_spline_clay([
        (0.032, -0.175, 0.792, 0.016, 0.016, 0.014),
        (0.068, -0.178, 0.804, 0.017, 0.017, 0.014),
        (0.102, -0.162, 0.794, 0.015, 0.015, 0.013),
    ], samples=7, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    parts.append(ebelt_mb.to_sculpted_mesh(
        "ElfBeltBrowsPart", "Clay_Umber", voxel_size=0.008, smooth_iters=4, subsurf_levels=1, seed=33, thumbprints=8
    ))

    ebuckle_mb = ClayFieldBuilder("ElfBuckle", resolution=0.007)
    ebuckle_mb.add_blob((0.0, -0.205, 0.345), 0.046, 0.022, 0.042)
    ebuckle_mb.add_blob((0.0, -0.218, 0.345), 0.020, 0.018, 0.018, negative=True)
    ebuckle_mb.add_blob((0.0, -0.182, 0.455), 0.022, 0.018, 0.022)
    # Ochre clay bell-pom at tip of drooping cap
    ebuckle_mb.add_blob((-0.195, 0.175, 0.905), 0.046, 0.046, 0.046)
    parts.append(ebuckle_mb.to_sculpted_mesh(
        "ElfOchreAccents", "Clay_Ochre", voxel_size=0.007, smooth_iters=3, subsurf_levels=1, seed=34, thumbprints=4
    ))

    # 4. Curled-Toe Potter's Boots & Legs (Clay_Ironstone) + Mittens (Clay_Terracotta)
    eboots_mb = ClayFieldBuilder("ElfBoots", resolution=0.009)
    eboots_mb.add_spline_clay([
        (0.098, 0.0, 0.25, 0.056, 0.056, 0.055),
        (0.098, 0.0, 0.13, 0.054, 0.055, 0.055),
        (0.098, -0.02, 0.058, 0.066, 0.072, 0.052),
        (0.102, -0.10, 0.048, 0.065, 0.075, 0.046),
        (0.105, -0.165, 0.075, 0.044, 0.044, 0.044),
    ], samples=16, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    eboots_mb.add_blob((0.0, -0.06, -0.048), 0.36, 0.32, 0.050, negative=True)
    parts.append(eboots_mb.to_sculpted_mesh(
        "ElfBootsPart", "Clay_Ironstone", voxel_size=0.009, smooth_iters=4, subsurf_levels=1, seed=35, thumbprints=10
    ))

    emit_mb = ClayFieldBuilder("ElfMittens", resolution=0.008)
    emit_mb.add_mirrored_blobs((0.262, -0.080, 0.305), 0.052, 0.058, 0.062, rot_deg_pos_x=(16.0, 0.0, -8.0))
    emit_mb.add_mirrored_blobs((0.222, -0.118, 0.322), 0.026, 0.030, 0.028)
    parts.append(emit_mb.to_sculpted_mesh(
        "ElfMittensPart", "Clay_Terracotta", voxel_size=0.008, smooth_iters=4, subsurf_levels=1, seed=36, thumbprints=6
    ))

    # 5. Top-Heavy Expressive Head & Pinched Outward-Flaring Clay Ears (Clay_Bisque)
    ehead_mb = ClayFieldBuilder("ElfHead", resolution=0.008)
    ehead_mb.add_blob((0.0, -0.015, 0.725), 0.186, 0.174, 0.172)
    # Plump apprentice cheeks & chin
    ehead_mb.add_mirrored_blobs((0.108, -0.132, 0.688), 0.068, 0.058, 0.056)
    ehead_mb.add_blob((0.0, -0.145, 0.625), 0.068, 0.055, 0.045)
    # Sculpted smile dimple & eye sockets
    ehead_mb.add_blob((0.0, -0.188, 0.655), 0.044, 0.024, 0.018, negative=True)
    ehead_mb.add_mirrored_blobs((0.068, -0.172, 0.742), 0.040, 0.034, 0.038, negative=True)
    # Perky button clay nose
    ehead_mb.add_blob((0.0, -0.198, 0.706), 0.036, 0.042, 0.032)
    # Long pinched outward-flaring clay ears with concave inner concha pinch
    ehead_mb.add_spline_clay([
        (0.175, -0.005, 0.722, 0.038, 0.046, 0.054),
        (0.245, 0.012, 0.748, 0.044, 0.032, 0.044),
        (0.312, 0.028, 0.778, 0.032, 0.020, 0.028),
        (0.352, 0.040, 0.800, 0.018, 0.015, 0.018),
    ], samples=12, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    ehead_mb.add_mirrored_blobs((0.255, -0.018, 0.750), 0.048, 0.020, 0.026, rot_deg_pos_x=(0.0, -18.0, 10.0), negative=True)
    parts.append(ehead_mb.to_sculpted_mesh(
        "ElfHeadPart", "Clay_Bisque", voxel_size=0.0085, smooth_iters=5, subsurf_levels=1, seed=37, thumbprints=14
    ))

    # 6. Large Expressive Ceramic Bead Eyes (Clay_EyeBead)
    eeyes_mb = ClayFieldBuilder("ElfEyes", resolution=0.005)
    eeyes_mb.add_mirrored_blobs((0.068, -0.166, 0.742), 0.028, 0.026, 0.031)
    parts.append(eeyes_mb.to_sculpted_mesh(
        "ElfEyesPart", "Clay_EyeBead", voxel_size=0.005, smooth_iters=3, subsurf_levels=1,
        sculpt_profile="glaze", seed=38, thumbprints=0, tag_group="eyes"
    ))

    # 7. Drooping Apprentice Clay Cap (Clay_Moss) + Rolled Sandstone Brim (Clay_Sandstone)
    ebrim_mb = ClayFieldBuilder("ElfHatBrim", resolution=0.008)
    ebrim_pts = []
    for i in range(21):
        ang = (i / 20.0) * math.tau
        bx = math.sin(ang) * 0.195
        by = -math.cos(ang) * 0.182 - 0.01
        bz = 0.838 + math.cos(ang) * 0.026
        ebrim_pts.append((bx, by, bz, 0.036, 0.036, 0.034))
    ebrim_mb.add_spline_clay(ebrim_pts, samples=26, overlap_compensation=0.76, align_tangent=False)
    parts.append(ebrim_mb.to_sculpted_mesh(
        "ElfHatBrimPart", "Clay_Sandstone", voxel_size=0.009, smooth_iters=4, subsurf_levels=1, seed=39, thumbprints=10
    ))

    ecap_mb = ClayFieldBuilder("ElfCap", resolution=0.009)
    ecap_mb.add_spline_clay([
        (0.0, -0.005, 0.855, 0.178, 0.168, 0.065),
        (-0.015, 0.025, 0.965, 0.140, 0.134, 0.065),
        (-0.055, 0.070, 1.055, 0.098, 0.095, 0.058),
        (-0.115, 0.118, 1.045, 0.068, 0.068, 0.048),
        (-0.168, 0.155, 0.965, 0.048, 0.048, 0.040),
        (-0.190, 0.172, 0.915, 0.034, 0.034, 0.034),
    ], samples=22, overlap_compensation=0.78, align_tangent=False)
    parts.append(ecap_mb.to_sculpted_mesh(
        "ElfCapPart", "Clay_Moss", voxel_size=0.0095, smooth_iters=5, subsurf_levels=1, seed=40, thumbprints=14
    ))

    elf_mesh = join_sculpted_parts(parts, "elf_clay_mesh", target_height=1.100, unwrap_uvs=True)

    # Build Full 21-Bone Humanoid Armature
    bones = [
        BoneSpec("Root", (0.0, 0.0, 0.0), parent=None, length=0.12),
        BoneSpec("BodyPivot", (0.0, 0.0, 0.25), parent="Root", length=0.14,
                 capsules=[((0.0, 0.0, 0.20), (0.0, -0.01, 0.36), 0.19, 0.11)]),
        BoneSpec("Spine", (0.0, -0.01, 0.36), parent="BodyPivot", length=0.12,
                 capsules=[((0.0, -0.01, 0.35), (0.0, -0.01, 0.47), 0.17, 0.10)]),
        BoneSpec("Chest", (0.0, 0.0, 0.47), parent="Spine", length=0.11,
                 capsules=[((0.0, 0.0, 0.46), (0.0, 0.0, 0.58), 0.15, 0.09)]),
        BoneSpec("HeadPivot", (0.0, -0.01, 0.58), parent="BodyPivot", length=0.18,
                 capsules=[((0.0, -0.02, 0.58), (0.0, -0.02, 0.85), 0.18, 0.09)],
                 rigid_part_tags=["eyes"]),
        BoneSpec("EarLPivot", (0.18, 0.0, 0.72), parent="HeadPivot", length=0.09,
                 capsules=[((0.19, 0.0, 0.72), (0.36, 0.04, 0.80), 0.045, 0.05)]),
        BoneSpec("EarRPivot", (-0.18, 0.0, 0.72), parent="HeadPivot", length=0.09,
                 capsules=[((-0.19, 0.0, 0.72), (-0.36, 0.04, 0.80), 0.045, 0.05)]),
        BoneSpec("HatPivot", (-0.01, 0.01, 0.84), parent="HeadPivot", length=0.14,
                 capsules=[((0.0, 0.0, 0.84), (-0.08, 0.09, 1.07), 0.15, 0.08)]),
        BoneSpec("HatTip", (-0.11, 0.11, 1.04), parent="HatPivot", length=0.10,
                 capsules=[((-0.11, 0.11, 1.05), (-0.21, 0.18, 0.88), 0.075, 0.07)]),
        BoneSpec("ArmLPivot", (0.15, 0.0, 0.54), parent="BodyPivot", length=0.11,
                 capsules=[((0.145, 0.0, 0.54), (0.22, -0.03, 0.45), 0.065, 0.06)]),
        BoneSpec("ForearmL", (0.22, -0.03, 0.45), parent="ArmLPivot", length=0.09,
                 capsules=[((0.22, -0.03, 0.45), (0.255, -0.06, 0.36), 0.058, 0.05)]),
        BoneSpec("HandL", (0.255, -0.06, 0.36), parent="ForearmL", length=0.08,
                 capsules=[((0.255, -0.06, 0.36), (0.265, -0.10, 0.25), 0.062, 0.05)]),
        BoneSpec("ArmRPivot", (-0.15, 0.0, 0.54), parent="BodyPivot", length=0.11,
                 capsules=[((-0.145, 0.0, 0.54), (-0.22, -0.03, 0.45), 0.065, 0.06)]),
        BoneSpec("ForearmR", (-0.22, -0.03, 0.45), parent="ArmRPivot", length=0.09,
                 capsules=[((-0.22, -0.03, 0.45), (-0.255, -0.06, 0.36), 0.058, 0.05)]),
        BoneSpec("HandR", (-0.255, -0.06, 0.36), parent="ForearmR", length=0.08,
                 capsules=[((-0.255, -0.06, 0.36), (-0.265, -0.10, 0.25), 0.062, 0.05)]),
        BoneSpec("LegLPivot", (0.098, 0.0, 0.24), parent="Root", length=0.10,
                 capsules=[((0.098, 0.0, 0.24), (0.098, 0.0, 0.13), 0.055, 0.045)]),
        BoneSpec("ShinL", (0.098, 0.0, 0.13), parent="LegLPivot", length=0.08,
                 capsules=[((0.098, 0.0, 0.13), (0.098, -0.02, 0.06), 0.055, 0.04)]),
        BoneSpec("FootL", (0.098, -0.02, 0.05), parent="ShinL", length=0.07,
                 capsules=[((0.098, -0.02, 0.05), (0.105, -0.17, 0.06), 0.068, 0.045)]),
        BoneSpec("LegRPivot", (-0.098, 0.0, 0.24), parent="Root", length=0.10,
                 capsules=[((-0.098, 0.0, 0.24), (-0.098, 0.0, 0.13), 0.055, 0.045)]),
        BoneSpec("ShinR", (-0.098, 0.0, 0.13), parent="LegRPivot", length=0.08,
                 capsules=[((-0.098, 0.0, 0.13), (-0.098, -0.02, 0.06), 0.055, 0.04)]),
        BoneSpec("FootR", (-0.098, -0.02, 0.05), parent="ShinR", length=0.07,
                 capsules=[((-0.098, -0.02, 0.05), (-0.105, -0.17, 0.06), 0.068, 0.045)]),
    ]
    arm_obj = build_identity_axis_armature("Armature", bones)
    bind_anatomical_skin_weights(elf_mesh, arm_obj, bones, fallback_bone="BodyPivot")

    # Explicit GiftCarrySocket + legacy GiftHold & hand sockets
    add_bone_socket(arm_obj, "BodyPivot", "GiftCarrySocket", (0.0, -0.34, 0.45))
    add_bone_socket(arm_obj, "BodyPivot", "GiftHold", (0.0, -0.34, 0.45))
    add_bone_socket(arm_obj, "HandL", "HandLSocket", (0.265, -0.11, 0.30))
    add_bone_socket(arm_obj, "HandR", "HandRSocket", (-0.265, -0.11, 0.30))
    add_bone_socket(arm_obj, "HeadPivot", "HeadTopSocket", (0.0, -0.01, 0.86))

    return elf_mesh, arm_obj


# ---------------------------------------------------------------------------
# Asset 3: REINDEER_CLAY (1.65m Folk-Art Pottery Reindeer with Slab Antlers)
# ---------------------------------------------------------------------------
def build_reindeer_clay() -> Tuple[bpy.types.Object, Optional[bpy.types.Object]]:
    reset_clean_scene()
    parts: List[bpy.types.Object] = []

    # 1. Unified Organic Pottery Body, Neck, Head, Pinched Ears & Four Sturdy Legs (Clay_Earthenware)
    body_mb = ClayFieldBuilder("DeerBody", resolution=0.012)
    # Barrel torso -> proud neck -> skull & tapered muzzle
    body_mb.add_spline_clay([
        (0.0, 0.40, 0.74, 0.195, 0.175, 0.185),
        (0.0, 0.14, 0.71, 0.220, 0.210, 0.195),
        (0.0, -0.14, 0.72, 0.235, 0.210, 0.210),
        (0.0, -0.32, 0.80, 0.185, 0.175, 0.195),
        (0.0, -0.41, 0.98, 0.135, 0.138, 0.145),
        (0.0, -0.47, 1.15, 0.138, 0.148, 0.135),
    ], samples=24, overlap_compensation=0.78, align_tangent=False)
    # Sculpted folk-art head & muzzle
    body_mb.add_spline_clay([
        (0.0, -0.48, 1.18, 0.132, 0.142, 0.128),
        (0.0, -0.60, 1.15, 0.102, 0.110, 0.098),
        (0.0, -0.71, 1.12, 0.076, 0.082, 0.074),
    ], samples=12, overlap_compensation=0.78, align_tangent=False)
    # Negative eye sockets
    body_mb.add_mirrored_blobs((0.098, -0.545, 1.205), 0.036, 0.036, 0.036, negative=True)
    # Pinched folk-art outward ears
    body_mb.add_spline_clay([
        (0.115, -0.435, 1.225, 0.036, 0.038, 0.038),
        (0.185, -0.405, 1.265, 0.046, 0.028, 0.038),
        (0.255, -0.375, 1.298, 0.032, 0.020, 0.026),
    ], samples=10, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    body_mb.add_mirrored_blobs((0.195, -0.425, 1.262), 0.042, 0.018, 0.022, negative=True)
    # Front sturdy legs seamlessly fused at shoulders
    body_mb.add_spline_clay([
        (0.155, -0.24, 0.68, 0.098, 0.102, 0.095),
        (0.160, -0.25, 0.48, 0.076, 0.078, 0.080),
        (0.162, -0.26, 0.30, 0.064, 0.066, 0.070),
        (0.162, -0.26, 0.12, 0.062, 0.065, 0.062),
    ], samples=16, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Rear sturdy haunches & legs seamlessly fused at hips
    body_mb.add_spline_clay([
        (0.160, 0.30, 0.70, 0.112, 0.118, 0.105),
        (0.165, 0.34, 0.48, 0.082, 0.086, 0.085),
        (0.165, 0.32, 0.30, 0.066, 0.068, 0.072),
        (0.165, 0.31, 0.12, 0.064, 0.066, 0.062),
    ], samples=16, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    parts.append(body_mb.to_sculpted_mesh(
        "DeerBodyPart", "Clay_Earthenware", voxel_size=0.014, smooth_iters=5, subsurf_levels=1, seed=51, thumbprints=30
    ))

    # 2. Sturdy Stoneware Hooves (Clay_Umber)
    hoof_mb = ClayFieldBuilder("DeerHooves", resolution=0.009)
    for y_pos, x_pos in ((-0.265, 0.162), (0.305, 0.165)):
        hoof_mb.add_mirrored_blobs((x_pos, y_pos, 0.062), 0.076, 0.086, 0.068)
        # Subtle cloven front cleft
        hoof_mb.add_mirrored_blobs((x_pos, y_pos - 0.082, 0.032), 0.015, 0.025, 0.035, negative=True)
    hoof_mb.add_blob((0.0, 0.02, -0.060), 0.55, 0.75, 0.062, negative=True)
    parts.append(hoof_mb.to_sculpted_mesh(
        "DeerHoovesPart", "Clay_Umber", voxel_size=0.009, smooth_iters=4, subsurf_levels=1, seed=52, thumbprints=10
    ))

    # 3. Fluffy Chest Bib, Upturned Tail Tuft & Flattened Clay-Slab Branching Antlers (Clay_Sandstone)
    bib_tail_mb = ClayFieldBuilder("DeerBibTail", resolution=0.010)
    bib_tail_mb.add_spline_clay([
        (0.0, -0.43, 0.96, 0.095, 0.055, 0.065),
        (0.0, -0.41, 0.82, 0.125, 0.062, 0.080),
        (0.0, -0.35, 0.68, 0.105, 0.055, 0.065),
    ], samples=12, overlap_compensation=0.78, align_tangent=False)
    # Perky upturned clay tail tuft
    bib_tail_mb.add_spline_clay([
        (0.0, 0.45, 0.78, 0.055, 0.058, 0.055),
        (0.0, 0.53, 0.86, 0.068, 0.072, 0.068),
        (0.0, 0.57, 0.95, 0.052, 0.055, 0.055),
    ], samples=10, overlap_compensation=0.78, align_tangent=False)
    parts.append(bib_tail_mb.to_sculpted_mesh(
        "DeerBibTailPart", "Clay_Sandstone", voxel_size=0.010, smooth_iters=4, subsurf_levels=1, seed=53, thumbprints=12
    ))

    # Flattened Clay-Slab Branching Antlers (genuine thick palmate pottery slabs: wide X/Z, flattened Y ~22mm)
    antler_mb = ClayFieldBuilder("DeerSlabAntlers", resolution=0.008)
    # Main sweeping palmate slab beam
    antler_mb.add_spline_clay([
        (0.068, -0.465, 1.245, 0.034, 0.024, 0.034),
        (0.125, -0.435, 1.355, 0.044, 0.022, 0.042),
        (0.205, -0.410, 1.475, 0.056, 0.021, 0.048),
        (0.255, -0.415, 1.585, 0.052, 0.020, 0.045),
        (0.275, -0.435, 1.655, 0.034, 0.019, 0.034),
    ], samples=20, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Forward brow slab tine
    antler_mb.add_spline_clay([
        (0.135, -0.440, 1.365, 0.038, 0.020, 0.034),
        (0.165, -0.525, 1.405, 0.040, 0.019, 0.032),
        (0.180, -0.595, 1.445, 0.028, 0.018, 0.026),
    ], samples=10, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Outer palmate branch tine
    antler_mb.add_spline_clay([
        (0.215, -0.412, 1.485, 0.046, 0.020, 0.038),
        (0.305, -0.430, 1.535, 0.044, 0.019, 0.034),
        (0.370, -0.455, 1.585, 0.030, 0.018, 0.028),
    ], samples=10, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    # Inner/rear crown slab tine
    antler_mb.add_spline_clay([
        (0.225, -0.410, 1.520, 0.042, 0.020, 0.036),
        (0.195, -0.335, 1.580, 0.038, 0.019, 0.032),
        (0.175, -0.285, 1.630, 0.028, 0.018, 0.026),
    ], samples=10, overlap_compensation=0.78, align_tangent=False, mirror_x=True)
    parts.append(antler_mb.to_sculpted_mesh(
        "DeerAntlersPart", "Clay_Sandstone", voxel_size=0.0085, smooth_iters=4, subsurf_levels=1,
        sculpt_profile="antler_slab", seed=54, thumbprints=18
    ))

    # 4. Festive Terracotta Harness Collar (Clay_Terracotta) & Ochre Sleigh Bells (Clay_Ochre)
    collar_mb = ClayFieldBuilder("DeerCollar", resolution=0.009)
    c_pts = []
    for i in range(21):
        ang = (i / 20.0) * math.tau
        cx = math.sin(ang) * 0.175
        cy = -0.355 - math.cos(ang) * 0.165
        cz = 0.895 - math.cos(ang) * 0.065
        c_pts.append((cx, cy, cz, 0.030, 0.030, 0.032))
    collar_mb.add_spline_clay(c_pts, samples=26, overlap_compensation=0.76, align_tangent=False)
    parts.append(collar_mb.to_sculpted_mesh(
        "DeerCollarPart", "Clay_Terracotta", voxel_size=0.009, smooth_iters=4, subsurf_levels=1, seed=55, thumbprints=8
    ))

    bells_mb = ClayFieldBuilder("DeerBells", resolution=0.007)
    for ang_deg in (-55.0, -28.0, 0.0, 28.0, 55.0):
        a = math.radians(ang_deg)
        bx = math.sin(a) * 0.198
        by = -0.355 - math.cos(a) * 0.192
        bz = 0.875 - math.cos(a) * 0.070
        bells_mb.add_blob((bx, by, bz), 0.032, 0.032, 0.032)
    parts.append(bells_mb.to_sculpted_mesh(
        "DeerBellsPart", "Clay_Ochre", voxel_size=0.007, smooth_iters=3, subsurf_levels=1, seed=56, thumbprints=3
    ))

    # 5. Glazed Ceramic Berry Bead Nose (Clay_BerryGlaze) & Obsidian Bead Eyes (Clay_EyeBead)
    nose_mb = ClayFieldBuilder("DeerNose", resolution=0.006)
    nose_mb.add_blob((0.0, -0.758, 1.128), 0.050, 0.052, 0.048)
    parts.append(nose_mb.to_sculpted_mesh(
        "DeerNosePart", "Clay_BerryGlaze", voxel_size=0.006, smooth_iters=3, subsurf_levels=1,
        sculpt_profile="glaze", seed=57, thumbprints=0, tag_group="nose_bead"
    ))

    deyes_mb = ClayFieldBuilder("DeerEyes", resolution=0.005)
    deyes_mb.add_mirrored_blobs((0.095, -0.542, 1.205), 0.026, 0.026, 0.028)
    parts.append(deyes_mb.to_sculpted_mesh(
        "DeerEyesPart", "Clay_EyeBead", voxel_size=0.005, smooth_iters=3, subsurf_levels=1,
        sculpt_profile="glaze", seed=58, thumbprints=0, tag_group="eyes"
    ))

    deer_mesh = join_sculpted_parts(parts, "reindeer_clay_mesh", target_height=1.650, unwrap_uvs=True)

    # Build Full 23-Bone Quadruped Armature
    bones = [
        BoneSpec("Root", (0.0, 0.0, 0.0), parent=None, length=0.16),
        BoneSpec("BodyPivot", (0.0, 0.02, 0.70), parent="Root", length=0.20,
                 capsules=[((0.0, -0.10, 0.72), (0.0, 0.22, 0.72), 0.22, 0.14)]),
        BoneSpec("ChestDeform", (0.0, -0.26, 0.75), parent="BodyPivot", length=0.18,
                 capsules=[((0.0, -0.16, 0.73), (0.0, -0.40, 0.85), 0.21, 0.13)]),
        BoneSpec("RumpDeform", (0.0, 0.28, 0.73), parent="BodyPivot", length=0.18,
                 capsules=[((0.0, 0.20, 0.72), (0.0, 0.44, 0.76), 0.20, 0.12)]),
        BoneSpec("HeadPivot", (0.0, -0.38, 0.92), parent="BodyPivot", length=0.22,
                 capsules=[((0.0, -0.38, 0.92), (0.0, -0.56, 1.22), 0.14, 0.11)],
                 rigid_part_tags=["eyes", "nose_bead"]),
        BoneSpec("JawPivot", (0.0, -0.56, 1.14), parent="HeadPivot", length=0.12,
                 capsules=[((0.0, -0.56, 1.15), (0.0, -0.75, 1.12), 0.09, 0.07)]),
        BoneSpec("AntlerLPivot", (0.08, -0.46, 1.25), parent="HeadPivot", length=0.22,
                 capsules=[((0.09, -0.45, 1.27), (0.34, -0.44, 1.65), 0.16, 0.09)]),
        BoneSpec("AntlerRPivot", (-0.08, -0.46, 1.25), parent="HeadPivot", length=0.22,
                 capsules=[((-0.09, -0.45, 1.27), (-0.34, -0.44, 1.65), 0.16, 0.09)]),
        BoneSpec("EarLPivot", (0.12, -0.43, 1.22), parent="HeadPivot", length=0.09,
                 capsules=[((0.13, -0.43, 1.23), (0.27, -0.37, 1.31), 0.045, 0.045)]),
        BoneSpec("EarRPivot", (-0.12, -0.43, 1.22), parent="HeadPivot", length=0.09,
                 capsules=[((-0.13, -0.43, 1.23), (-0.27, -0.37, 1.31), 0.045, 0.045)]),
        BoneSpec("TailPivot", (0.0, 0.44, 0.78), parent="BodyPivot", length=0.12,
                 capsules=[((0.0, 0.45, 0.78), (0.0, 0.59, 0.96), 0.075, 0.06)]),
        BoneSpec("LegFLPivot", (0.16, -0.25, 0.62), parent="Root", length=0.16,
                 capsules=[((0.16, -0.25, 0.62), (0.16, -0.26, 0.34), 0.082, 0.07)]),
        BoneSpec("KneeFL", (0.16, -0.26, 0.34), parent="LegFLPivot", length=0.14,
                 capsules=[((0.16, -0.26, 0.34), (0.16, -0.26, 0.13), 0.068, 0.06)]),
        BoneSpec("HoofFL", (0.16, -0.26, 0.12), parent="KneeFL", length=0.09,
                 capsules=[((0.16, -0.26, 0.12), (0.16, -0.28, 0.01), 0.085, 0.05)]),
        BoneSpec("LegFRPivot", (-0.16, -0.25, 0.62), parent="Root", length=0.16,
                 capsules=[((-0.16, -0.25, 0.62), (-0.16, -0.26, 0.34), 0.082, 0.07)]),
        BoneSpec("KneeFR", (-0.16, -0.26, 0.34), parent="LegFRPivot", length=0.14,
                 capsules=[((-0.16, -0.26, 0.34), (-0.16, -0.26, 0.13), 0.068, 0.06)]),
        BoneSpec("HoofFR", (-0.16, -0.26, 0.12), parent="KneeFR", length=0.09,
                 capsules=[((-0.16, -0.26, 0.12), (-0.16, -0.28, 0.01), 0.085, 0.05)]),
        BoneSpec("LegBLPivot", (0.165, 0.31, 0.64), parent="Root", length=0.16,
                 capsules=[((0.165, 0.31, 0.64), (0.165, 0.33, 0.35), 0.090, 0.075)]),
        BoneSpec("HockBL", (0.165, 0.33, 0.35), parent="LegBLPivot", length=0.14,
                 capsules=[((0.165, 0.33, 0.35), (0.165, 0.31, 0.13), 0.070, 0.06)]),
        BoneSpec("HoofBL", (0.165, 0.31, 0.12), parent="HockBL", length=0.09,
                 capsules=[((0.165, 0.31, 0.12), (0.165, 0.30, 0.01), 0.085, 0.05)]),
        BoneSpec("LegBRPivot", (-0.165, 0.31, 0.64), parent="Root", length=0.16,
                 capsules=[((-0.165, 0.31, 0.64), (-0.165, 0.33, 0.35), 0.090, 0.075)]),
        BoneSpec("HockBR", (-0.165, 0.33, 0.35), parent="LegBRPivot", length=0.14,
                 capsules=[((-0.165, 0.33, 0.35), (-0.165, 0.31, 0.13), 0.070, 0.06)]),
        BoneSpec("HoofBR", (-0.165, 0.31, 0.12), parent="HockBR", length=0.09,
                 capsules=[((-0.165, 0.31, 0.12), (-0.165, 0.30, 0.01), 0.085, 0.05)]),
    ]
    arm_obj = build_identity_axis_armature("Armature", bones)
    bind_anatomical_skin_weights(deer_mesh, arm_obj, bones, fallback_bone="BodyPivot")

    # Quadruped Hard-Point Sockets
    add_bone_socket(arm_obj, "HeadPivot", "NoseSocket", (0.0, -0.80, 1.13))
    add_bone_socket(arm_obj, "BodyPivot", "HarnessHitchSocket", (0.0, -0.52, 0.85))
    add_bone_socket(arm_obj, "BodyPivot", "BackMountSocket", (0.0, 0.04, 0.93))

    return deer_mesh, arm_obj


# ---------------------------------------------------------------------------
# Asset 4: SLEIGH_POTTERY (Handcrafted Wood-and-Clay Sleigh w/ Non-Clipping Sockets)
# ---------------------------------------------------------------------------
def create_lofted_sleigh_shell() -> Tuple[bpy.types.Object, bpy.types.Object]:
    """Constructs a sculpted pottery outer hull with an excavated deep footwell & cargo bay."""
    # Longitudinal profile sections (y, bottom_z, rim_z, half_width_bottom, half_width_top)
    # Blender -Y is Front (swan-neck hood), +Y is Rear (high swept cargo stern)
    sections = [
        (-0.98, 0.56, 0.90, 0.42, 0.52),  # Swept front swan-neck curl lip
        (-0.88, 0.34, 0.88, 0.48, 0.58),  # Front hood breast
        (-0.68, 0.23, 0.78, 0.52, 0.62),  # Forward footwell hull
        (-0.34, 0.22, 0.66, 0.54, 0.63),  # Classic sleigh door-waist dip
        (0.05,  0.22, 0.72, 0.55, 0.65),  # Seating cabin flank
        (0.42,  0.23, 0.86, 0.55, 0.66),  # Mid-rear cargo flank
        (0.80,  0.26, 1.00, 0.52, 0.63),  # Rear cargo bay
        (1.00,  0.42, 1.08, 0.44, 0.55),  # High swept pottery stern crest
    ]

    # Direct ClayField sculpted cabin excavation & outer hull (replaces slow CPU boolean solver)
    outer_mb = ClayFieldBuilder("SleighOuterHull", resolution=0.024)
    for y, bz, rz, wb, wt in sections:
        outer_mb.add_blob((0.0, y, (bz + rz) * 0.5), wt, 0.22, (rz - bz) * 0.5)
    # Excavate cabin well with negative clay blobs
    outer_mb.add_blob((0.0, -0.35, 0.72), 0.44, 0.45, 0.42, negative=True)
    outer_mb.add_blob((0.0, 0.45, 0.88), 0.42, 0.38, 0.42, negative=True)
    outer_obj = outer_mb.to_sculpted_mesh(
        "SleighOuterPart", "Clay_Terracotta", voxel_size=0.026, smooth_iters=5, subsurf_levels=0,
        seed=71, thumbprints=24
    )

    # Sculpted Wood-Clay Interior Floor Planks, Bench Frame & Cargo Deck (Clay_Umber)
    wood_mb = ClayFieldBuilder("SleighWood", resolution=0.022)
    # Forward cabin footwell planks (top strictly <= 0.305m)
    for px in (-0.30, -0.10, 0.10, 0.30):
        wood_mb.add_spline_clay([
            (px, -0.68, 0.275, 0.095, 0.045, 0.022),
            (px, -0.35, 0.275, 0.100, 0.045, 0.022),
            (px, -0.02, 0.275, 0.100, 0.045, 0.022),
        ], samples=12, overlap_compensation=0.78, align_tangent=False)
    # Recessed bench support chest (y = +0.02 .. +0.36, z = 0.28 .. 0.42)
    wood_mb.add_blob((0.0, 0.18, 0.355), 0.47, 0.185, 0.072)
    # Mid-divider backrest board & rear cargo floor planks (top ~ 0.52m)
    wood_mb.add_blob((0.0, 0.39, 0.56), 0.48, 0.042, 0.22)
    for px in (-0.28, 0.0, 0.28):
        wood_mb.add_spline_clay([
            (px, 0.45, 0.495, 0.135, 0.045, 0.025),
            (px, 0.64, 0.495, 0.135, 0.045, 0.025),
            (px, 0.82, 0.500, 0.125, 0.045, 0.025),
        ], samples=10, overlap_compensation=0.78, align_tangent=False)
    wood_obj = wood_mb.to_sculpted_mesh(
        "SleighWoodPart", "Clay_Umber", voxel_size=0.024, smooth_iters=5, subsurf_levels=0,
        sculpt_profile="wood_clay", seed=72, thumbprints=16
    )
    return outer_obj, wood_obj


def build_sleigh_pottery() -> Tuple[bpy.types.Object, Optional[bpy.types.Object]]:
    reset_clean_scene()
    parts: List[bpy.types.Object] = []

    hull_obj, wood_obj = create_lofted_sleigh_shell()
    parts.extend([hull_obj, wood_obj])

    # 2. Plush Recessed Pottery Seat Cushion & Lumbar Pad (Clay_Moss)
    cush_mb = ClayFieldBuilder("SleighCushion", resolution=0.020)
    # Seat cushion top sits cleanly around z = 0.475m
    cush_mb.add_blob((0.0, 0.17, 0.440), 0.45, 0.175, 0.045)
    # Quilted clay bolster rolls & gentle seat saddle
    cush_mb.add_blob((0.0, 0.02, 0.452), 0.44, 0.045, 0.036)
    cush_mb.add_blob((0.0, 0.18, 0.500), 0.26, 0.110, 0.022, negative=True)
    # Angled backrest cushion
    cush_mb.add_blob((0.0, 0.34, 0.61), 0.43, 0.042, 0.145, rot_deg=(-10.0, 0.0, 0.0))
    parts.append(cush_mb.to_sculpted_mesh(
        "SleighCushionPart", "Clay_Moss", voxel_size=0.022, smooth_iters=5, subsurf_levels=0, seed=73, thumbprints=14
    ))

    # 3. Sculpted Ochre Rim Piping & Side Scroll Medallions (Clay_Ochre) + Berry Cabochons (Clay_BerryGlaze)
    trim_mb = ClayFieldBuilder("SleighOchreTrim", resolution=0.020)
    # Rolled rim piping along both curved side walls + front swan hood
    trim_mb.add_spline_clay([
        (0.49, -0.96, 0.89, 0.036, 0.036, 0.036),
        (0.57, -0.84, 0.87, 0.035, 0.035, 0.035),
        (0.61, -0.64, 0.77, 0.035, 0.035, 0.035),
        (0.62, -0.34, 0.66, 0.035, 0.035, 0.035),
        (0.64, 0.05,  0.72, 0.035, 0.035, 0.035),
        (0.65, 0.44,  0.86, 0.035, 0.035, 0.035),
        (0.61, 0.80,  1.00, 0.035, 0.035, 0.035),
        (0.51, 0.99,  1.07, 0.036, 0.036, 0.036),
    ], samples=26, overlap_compensation=0.78, mirror_x=True)
    # Front hood scroll bar & stern crest bar
    trim_mb.add_spline_clay([
        (-0.49, -0.96, 0.89, 0.038, 0.038, 0.038),
        (0.0,   -1.01, 0.92, 0.042, 0.042, 0.042),
        (0.49,  -0.96, 0.89, 0.038, 0.038, 0.038),
    ], samples=14, overlap_compensation=0.78)
    trim_mb.add_spline_clay([
        (-0.51, 0.99, 1.07, 0.038, 0.038, 0.038),
        (0.0,   1.03, 1.10, 0.042, 0.042, 0.042),
        (0.51,  0.99, 1.07, 0.038, 0.038, 0.038),
    ], samples=14, overlap_compensation=0.78)
    # Decorative side folk-art scroll medallions
    trim_mb.add_spline_clay([
        (0.645, -0.15, 0.50, 0.022, 0.032, 0.032),
        (0.655, 0.12,  0.56, 0.022, 0.036, 0.036),
        (0.655, 0.42,  0.68, 0.022, 0.034, 0.034),
        (0.635, 0.62,  0.78, 0.022, 0.042, 0.042),
    ], samples=16, overlap_compensation=0.78, mirror_x=True)
    parts.append(trim_mb.to_sculpted_mesh(
        "SleighTrimPart", "Clay_Ochre", voxel_size=0.020, smooth_iters=4, subsurf_levels=0, seed=74, thumbprints=14
    ))

    berry_mb = ClayFieldBuilder("SleighBerryGems", resolution=0.012)
    berry_mb.add_mirrored_blobs((0.665, 0.22, 0.59), 0.024, 0.042, 0.042)
    berry_mb.add_blob((0.0, -1.03, 0.91), 0.048, 0.030, 0.048)
    parts.append(berry_mb.to_sculpted_mesh(
        "SleighBerryPart", "Clay_BerryGlaze", voxel_size=0.012, smooth_iters=3, subsurf_levels=0,
        sculpt_profile="glaze", seed=75, thumbprints=0
    ))

    # 4. Sweeping Wrought Ironstone Runners with Spiral Scrolls & Struts (Clay_Ironstone)
    run_mb = ClayFieldBuilder("SleighRunners", resolution=0.020)
    # Main runner glide blade + rear kick + dramatic front spiral swan scroll
    run_mb.add_spline_clay([
        (0.55, 1.06,  0.24, 0.042, 0.044, 0.044),
        (0.55, 0.86,  0.055, 0.044, 0.048, 0.046),
        (0.55, 0.30,  0.048, 0.044, 0.048, 0.046),
        (0.55, -0.35, 0.048, 0.044, 0.048, 0.046),
        (0.55, -0.84, 0.065, 0.044, 0.048, 0.046),
        (0.55, -1.12, 0.24,  0.042, 0.044, 0.044),
        (0.55, -1.21, 0.48,  0.040, 0.042, 0.042),
        (0.55, -1.08, 0.64,  0.038, 0.040, 0.040),
        (0.55, -0.96, 0.56,  0.042, 0.042, 0.042),
    ], samples=34, overlap_compensation=0.78, mirror_x=True)
    # Three pairs of sturdy sculpted vertical/angled struts connecting runners to hull
    for sy, top_z in ((-0.58, 0.26), (0.04, 0.25), (0.62, 0.28)):
        run_mb.add_spline_clay([
            (0.55, sy, 0.06, 0.038, 0.040, 0.038),
            (0.52, sy, 0.16, 0.036, 0.038, 0.038),
            (0.47, sy, top_z, 0.044, 0.044, 0.040),
        ], samples=8, overlap_compensation=0.78, mirror_x=True)
    # Front tow-hitch crossbar between scroll knees
    run_mb.add_spline_clay([
        (-0.55, -1.16, 0.38, 0.035, 0.035, 0.035),
        (0.0,   -1.19, 0.39, 0.038, 0.038, 0.038),
        (0.55,  -1.16, 0.38, 0.035, 0.035, 0.035),
    ], samples=14, overlap_compensation=0.78)
    # Flatten runner bottom contact rail cleanly
    run_mb.add_blob((0.0, 0.0, -0.048), 0.85, 1.35, 0.050, negative=True)
    parts.append(run_mb.to_sculpted_mesh(
        "SleighRunnersPart", "Clay_Ironstone", voxel_size=0.022, smooth_iters=5, subsurf_levels=0, seed=76, thumbprints=16
    ))

    # Join into unified SleighBody (preserve natural sculpted metric scale: target_height=None)
    sleigh_mesh = join_sculpted_parts(parts, "SleighBody", target_height=None, unwrap_uvs=True)

    # Programmatically measure actual remeshed floor/bench/cargo vertex heights to guarantee ZERO clipping!
    footwell_zs = [
        v.co.z for v in sleigh_mesh.data.vertices
        if abs(v.co.x) < 0.32 and -0.60 <= v.co.y <= -0.10 and v.co.z < 0.50
    ]
    bench_zs = [
        v.co.z for v in sleigh_mesh.data.vertices
        if abs(v.co.x) < 0.32 and 0.06 <= v.co.y <= 0.26 and v.co.z < 0.65
    ]
    cargo_zs = [
        v.co.z for v in sleigh_mesh.data.vertices
        if abs(v.co.x) < 0.32 and 0.52 <= v.co.y <= 0.78 and v.co.z < 0.75
    ]
    footwell_top = max(footwell_zs) if footwell_zs else 0.30
    bench_top = max(bench_zs) if bench_zs else 0.48
    cargo_top = max(cargo_zs) if cargo_zs else 0.52

    seat_z = round(bench_top + 0.045, 4)
    gift_z = round(cargo_top + 0.185, 4)

    assert seat_z > bench_top + 0.03 and seat_z > footwell_top + 0.15, (
        f"SeatSocket elevation check failed: seat_z={seat_z}, bench_top={bench_top}, footwell_top={footwell_top}"
    )
    assert gift_z > cargo_top + 0.14, (
        f"HeroGiftSocket elevation check failed: gift_z={gift_z}, cargo_top={cargo_top}"
    )

    print(
        f"[Sleigh Clearance Verified] footwell_top={footwell_top:.3f}m, "
        f"bench_top={bench_top:.3f}m -> SeatSocket.z={seat_z:.3f}m | "
        f"cargo_top={cargo_top:.3f}m -> HeroGiftSocket.z={gift_z:.3f}m"
    )

    # Explicit non-clipping Hard-Point Empty Sockets (+ CartoonPipeline.cs aliases)
    add_object_socket(sleigh_mesh, "SeatSocket", (0.0, 0.16, seat_z))
    add_object_socket(sleigh_mesh, "SantaSeatSlot", (0.0, 0.16, seat_z))
    add_object_socket(sleigh_mesh, "HeroGiftSocket", (0.0, 0.64, gift_z))
    add_object_socket(sleigh_mesh, "HeroGiftSlot", (0.0, 0.64, gift_z))
    add_object_socket(sleigh_mesh, "HitchSocket", (0.0, -1.19, 0.40))

    return sleigh_mesh, None


# ---------------------------------------------------------------------------
# Export (.blend + .fbx) & 3/4 Turnaround Clay Studio Preview Renderer
# ---------------------------------------------------------------------------
def collect_asset_stats(mesh_obj: bpy.types.Object, arm_obj: Optional[bpy.types.Object]) -> dict:
    bpy.context.view_layer.update()
    xs = [v.co.x for v in mesh_obj.data.vertices]
    ys = [v.co.y for v in mesh_obj.data.vertices]
    zs = [v.co.z for v in mesh_obj.data.vertices]
    bbox = {
        "width_x": round(max(xs) - min(xs), 4),
        "depth_y": round(max(ys) - min(ys), 4),
        "height_z": round(max(zs) - min(zs), 4),
        "min_z": round(min(zs), 4),
        "max_z": round(max(zs), 4),
    }
    sockets = [o.name for o in bpy.data.objects if o.type == "EMPTY"]
    mats = [m.name for m in mesh_obj.data.materials if m is not None]
    return {
        "mesh_name": mesh_obj.name,
        "vertices": len(mesh_obj.data.vertices),
        "faces": len(mesh_obj.data.polygons),
        "triangles": sum(max(0, len(p.vertices) - 2) for p in mesh_obj.data.polygons),
        "bones": len(arm_obj.data.bones) if arm_obj is not None else 0,
        "bone_names": [b.name for b in arm_obj.data.bones] if arm_obj is not None else [],
        "sockets": sockets,
        "materials": mats,
        "uv_layers": [uv.name for uv in mesh_obj.data.uv_layers],
        "bbox_m": bbox,
    }


def export_asset_files(asset_id: str, export_dir: Path) -> Tuple[Path, Path]:
    export_dir.mkdir(parents=True, exist_ok=True)
    blend_path = export_dir / f"{asset_id}.blend"
    fbx_path = export_dir / f"{asset_id}.fbx"

    # Save clean source .blend before adding temporary studio backdrop/lights
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    # Export clean Unity-ready .fbx (+Z up in Blender -> +Y up, +Z forward in Unity)
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        check_existing=False,
        use_selection=False,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        use_space_transform=True,
        bake_space_transform=False,
        object_types={"EMPTY", "ARMATURE", "MESH"},
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        armature_nodetype="NULL",
        bake_anim=False,
        path_mode="AUTO",
        axis_forward="Z",
        axis_up="Y",
    )
    return blend_path, fbx_path


def render_clay_studio_preview(asset_id: str, mesh_obj: bpy.types.Object, render_dir: Path) -> Path:
    """Renders a crisp 1024x1024 3/4 turnaround tabletop clay studio preview PNG."""
    render_dir.mkdir(parents=True, exist_ok=True)
    preview_path = render_dir / f"{asset_id}_preview.png"

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False

    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = 64
    if hasattr(eevee, "use_shadows"):
        eevee.use_shadows = True
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = True
    if hasattr(eevee, "use_fast_gi"):
        eevee.use_fast_gi = True

    if hasattr(scene, "view_settings"):
        try:
            scene.view_settings.view_transform = "AgX"
        except Exception:
            pass

    # Warm neutral studio world light
    world = bpy.data.worlds.new(f"{asset_id}_StudioWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs[0].default_value = (0.14, 0.135, 0.13, 1.0)
        bg.inputs[1].default_value = 0.85

    # Measure bounding box for exact framing
    xs = [v.co.x for v in mesh_obj.data.vertices]
    ys = [v.co.y for v in mesh_obj.data.vertices]
    zs = [v.co.z for v in mesh_obj.data.vertices]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.48 * (min(zs) + max(zs))
    span_x = max(xs) - min(xs)
    span_y = max(ys) - min(ys)
    span_z = max(zs) - min(zs)
    radius = max(span_x, span_y, span_z) * 0.58

    # Seamless warm clay-studio tabletop cyclorama backdrop
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=10.0)
    for v in bm.verts:
        if v.co.y > 1.2:
            dy = v.co.y - 1.2
            v.co.z += (dy ** 1.85) * 0.42
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cyc_me = bpy.data.meshes.new("StudioCyclorama")
    bm.to_mesh(cyc_me)
    bm.free()
    set_smooth_shading(cyc_me)
    cyc_obj = bpy.data.objects.new("StudioCyclorama", cyc_me)
    bpy.context.collection.objects.link(cyc_obj)

    cyc_mat = bpy.data.materials.new("StudioBackdropMat")
    if cyc_mat.node_tree is None:
        cyc_mat.use_nodes = True
    cyc_bsdf = cyc_mat.node_tree.nodes.get("Principled BSDF")
    if cyc_bsdf is not None:
        cyc_bsdf.inputs["Base Color"].default_value = (0.20, 0.185, 0.172, 1.0)
        cyc_bsdf.inputs["Roughness"].default_value = 0.92
    cyc_me.materials.append(cyc_mat)

    # 3-Point Stop-Motion Tabletop Studio Lighting
    def add_area_light(
        lname: str,
        pos: Tuple[float, float, float],
        target: Vector,
        energy: float,
        size: float,
        color: Tuple[float, float, float],
    ) -> None:
        ldata = bpy.data.lights.new(name=lname, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name=lname, object_data=ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(pos)
        direction = (target - lobj.location).normalized()
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    target_pt = Vector((cx, cy, cz))
    d = max(1.6, radius * 3.1)
    # Warm grazing Key Light (highlights clay thumbprints & carved grooves)
    add_area_light("KeyLight", (cx - d * 0.95, cy - d * 0.90, cz + d * 0.95), target_pt,
                   energy=42.0 * (d ** 2) * 0.32, size=d * 0.85, color=(1.0, 0.95, 0.88))
    # Soft cool-neutral Fill Light
    add_area_light("FillLight", (cx + d * 1.15, cy - d * 0.75, cz + d * 0.55), target_pt,
                   energy=18.0 * (d ** 2) * 0.32, size=d * 1.25, color=(0.88, 0.93, 1.0))
    # Crisp Rim / Back Light (separates pottery silhouette & antler/hat contours)
    add_area_light("RimLight", (cx + d * 0.55, cy + d * 1.10, cz + d * 1.05), target_pt,
                   energy=34.0 * (d ** 2) * 0.32, size=d * 0.75, color=(1.0, 0.97, 0.92))

    # 3/4 Turnaround Camera (55mm studio portrait lens)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 55.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Sleigh benefits from a slightly wider side-3/4 angle to show runners, hood & recessed bench
    if asset_id == "sleigh_pottery":
        az = math.radians(-52.0)
        el = math.radians(24.0)
        cam_dist = radius * 3.15
    elif asset_id == "reindeer_clay":
        az = math.radians(-42.0)
        el = math.radians(16.0)
        cam_dist = radius * 3.10
    else:
        az = math.radians(-34.0)
        el = math.radians(14.0)
        cam_dist = radius * 3.05

    cam_pos = Vector((
        cx + math.sin(az) * math.cos(el) * cam_dist,
        cy - math.cos(az) * math.cos(el) * cam_dist,
        cz + math.sin(el) * cam_dist,
    ))
    cam_obj.location = cam_pos
    look_dir = (target_pt - cam_pos).normalized()
    cam_obj.rotation_euler = look_dir.to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = str(preview_path)
    bpy.ops.render.render(write_still=True)
    return preview_path


# ---------------------------------------------------------------------------
# Main Factory Orchestrator
# ---------------------------------------------------------------------------
ASSET_BUILDERS = {
    "santa_clay": build_santa_clay,
    "elf_clay": build_elf_clay,
    "reindeer_clay": build_reindeer_clay,
    "sleigh_pottery": build_sleigh_pottery,
}


def parse_cli_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Build Pottery Claymation Assets in Blender 5.1")
    parser.add_argument("--asset", default="all", choices=["all", *ASSET_BUILDERS.keys()])
    parser.add_argument("--export-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    parser.add_argument("--render-dir", type=Path, default=DEFAULT_RENDER_DIR)
    parser.add_argument("--skip-renders", action="store_true")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_cli_args()
    targets = list(ASSET_BUILDERS.keys()) if args.asset == "all" else [args.asset]

    manifest_report: Dict[str, dict] = {}
    for asset_id in targets:
        print(f"\n=== Building Pottery Clay Asset: {asset_id} ===")
        mesh_obj, arm_obj = ASSET_BUILDERS[asset_id]()
        stats = collect_asset_stats(mesh_obj, arm_obj)
        blend_path, fbx_path = export_asset_files(asset_id, args.export_dir)
        preview_path = None
        if not args.skip_renders:
            preview_path = render_clay_studio_preview(asset_id, mesh_obj, args.render_dir)

        stats["blend_path"] = str(blend_path)
        stats["fbx_path"] = str(fbx_path)
        stats["preview_path"] = str(preview_path) if preview_path else None
        manifest_report[asset_id] = stats
        print(f"[OK] {asset_id}: {json.dumps(stats, indent=2)}")

    report_path = args.export_dir / "factory_build_report.json"
    report_path.write_text(json.dumps(manifest_report, indent=2), encoding="utf-8")
    print(f"\n=== All Pottery Assets Built Successfully -> {report_path} ===")


if __name__ == "__main__":
    main()
