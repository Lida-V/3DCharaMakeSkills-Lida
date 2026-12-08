"""Portable regression checks for lida_facial_builder.py; runs in plain Python with numpy only."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_facial_builder.py'
TEST_TEMP = Path(os.environ.get('LIDA_DISTRIBUTION_TEST_TEMP', str(Path(tempfile.gettempdir()) / 'lida-distribution-tests')))
spec = importlib.util.spec_from_file_location('portable_facial_builder', SCRIPT)
BUILDER = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BUILDER)


class FacialBuilderChecks(unittest.TestCase):
    def setUp(self):
        TEST_TEMP.mkdir(parents=True, exist_ok=True)

    def test_eyelash_ribbon_is_exact_x_symmetric_outward_and_non_degenerate(self):
        # Curved left upper eyelid opening rim (inner corner x=0.015 to outer corner x=0.045).
        xs = np.linspace(0.015, 0.045, 7)
        u = np.linspace(0.0, 1.0, 7)
        ys = -0.068 + 0.008 * (u ** 2)
        zs = 1.505 + 0.004 * np.sin(np.pi * u)
        rim_pts = np.column_stack([xs, ys, zs])

        built = BUILDER.build_eyelash_ribbon_mesh(rim_pts, samples=16, mirror_x=True)
        self.assertEqual(built['symmetry_max_error_m'], 0.0)
        self.assertIsNotNone(built['mirrored'])
        for part in (built['primary'], built['mirrored']):
            self.assertEqual(part['degenerate_faces'], 0)
            self.assertEqual(part['inward_faces'], 0)
            self.assertGreater(len(part['faces']), 20)
            v_coords = {round(uv[1], 3) for uv in part['uvs']}
            self.assertEqual(v_coords, {0.0, 0.5, 1.0})
            u_coords = [uv[0] for uv in part['uvs']]
            self.assertGreaterEqual(min(u_coords), 0.0)
            self.assertLessEqual(max(u_coords), 1.0)

    def test_eyelash_ribbon_passes_eye_audit_with_zero_inverted_and_zero_flip_on_curved_lid(self):
        tools_path = ROOT / 'skills/lida-avatar-workflow/scripts/lida_model_tools.py'
        tools_spec = importlib.util.spec_from_file_location('portable_model_tools_for_facial', tools_path)
        tools = importlib.util.module_from_spec(tools_spec)
        tools_spec.loader.exec_module(tools)

        # Realistic strongly curved upper eyelid rim wrapping around the outer corner (+Y wrap).
        u = np.linspace(0.0, 1.0, 11)
        xs = 0.016 + 0.032 * u
        ys = -0.068 + 0.016 * (u ** 2.2)
        zs = 1.503 + 0.008 * np.sin(np.pi * u) - 0.002 * u
        rim_pts = np.column_stack([xs, ys, zs])
        # Simulate slightly noisy face normals around the curved lid rim.
        face_normals = np.column_stack([0.15 + 0.35 * u, -0.90 + 0.25 * u, 0.05 - 0.15 * u])

        built = BUILDER.build_eyelash_ribbon_mesh(rim_pts, face_normals=face_normals, samples=24, mirror_x=True)

        # Build spherical eyeballs matching left and right eye centers.
        def uv_sphere(center, radius=0.012, lat=8, lon=12):
            cx, cy, cz = center
            verts = [(cx, cy, cz + radius)]
            faces = []
            for i in range(1, lat):
                th = np.pi * i / lat
                for j in range(lon):
                    ph = 2.0 * np.pi * j / lon
                    verts.append((cx + radius * np.sin(th) * np.cos(ph),
                                  cy + radius * np.sin(th) * np.sin(ph),
                                  cz + radius * np.cos(th)))
            verts.append((cx, cy, cz - radius))
            south = len(verts) - 1
            for j in range(lon):
                jn = (j + 1) % lon
                faces.append((0, 1 + j, 1 + jn))
            for i in range(lat - 2):
                r0, r1 = 1 + i * lon, 1 + (i + 1) * lon
                for j in range(lon):
                    jn = (j + 1) % lon
                    faces.append((r0 + j, r1 + j, r1 + jn, r0 + jn))
            last = 1 + (lat - 2) * lon
            for j in range(lon):
                jn = (j + 1) % lon
                faces.append((last + j, south, last + jn))
            return verts, faces

        eye_l_v, eye_l_f = uv_sphere((0.031, -0.052, 1.501))
        eye_r_v, eye_r_f = uv_sphere((-0.031, -0.052, 1.501))
        # Face rim vertices on both sides so lid_gap_root_p40_mm is also audited.
        rim_r = rim_pts.copy()
        rim_r[:, 0] = -rim_r[:, 0]
        face_v = [tuple(float(c) for c in pt) for pt in np.vstack([rim_pts, rim_r])]

        rep = tools.audit_eye_meshes_data(
            {
                'Eye_L': {'vertices': eye_l_v, 'faces': eye_l_f},
                'Eye_R': {'vertices': eye_r_v, 'faces': eye_r_f},
            },
            eyelash_meshes={
                'Eyelash_L': {'vertices': built['primary']['vertices'], 'faces': built['primary']['faces']},
                'Eyelash_R': {'vertices': built['mirrored']['vertices'], 'faces': built['mirrored']['faces']},
            },
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': []},
        )
        self.assertEqual(rep['eyelash_issues'], [], rep['eyelash_issues'])
        for name in ('Eyelash_L', 'Eyelash_R'):
            summary = rep['eyelashes'][name]
            self.assertEqual(summary['inverted_normal_ratio'], 0.0, f'{name} had inverted normals: {summary}')
            self.assertEqual(summary['normal_flip_ratio'], 0.0, f'{name} had normal flips: {summary}')
            self.assertEqual(summary['degenerate_faces'], 0)
            self.assertLessEqual(summary['lid_gap_root_p40_mm'], 3.0)

    def test_blink_key_zero_outside_mask_exact_lr_sum_and_eye_clearance(self):
        # Build synthetic face lid grid (left + right) plus unmasked bangs vertices directly in front.
        pts = []
        upper_idx = []
        lower_idx = []
        mask_idx = []
        for sign in (1.0, -1.0):
            for x_abs in np.linspace(0.015, 0.045, 5):
                x = sign * float(x_abs)
                # Upper rim vertex (z=1.512)
                upper_idx.append(len(pts))
                mask_idx.append(len(pts))
                pts.append((x, -0.062, 1.512))
                # Mid upper lid vertex (z=1.516)
                mask_idx.append(len(pts))
                pts.append((x, -0.063, 1.516))
                # Lower rim vertex (z=1.496)
                lower_idx.append(len(pts))
                mask_idx.append(len(pts))
                pts.append((x, -0.062, 1.496))
        # Unmasked bangs vertices sitting right over the upper eyelids.
        bangs_start = len(pts)
        for x in np.linspace(-0.04, 0.04, 6):
            pts.append((float(x), -0.072, 1.514))
        verts = np.asarray(pts, dtype=np.float64)

        eye_center = {'left': (0.030, -0.052, 1.504), 'right': (-0.030, -0.052, 1.504)}
        eye_radius = 0.012
        clearance = 0.0015
        res = BUILDER.compute_blink_displacements(
            verts, upper_idx, lower_idx, mask_idx,
            eye_center=eye_center, eye_radius=eye_radius, clearance_m=clearance,
        )
        m = res['metrics']
        self.assertEqual(m['outside_mask_max_disp_m'], 0.0)
        self.assertEqual(m['lr_sum_max_error_m'], 0.0)
        self.assertGreater(m['moved_vertices'], 0)
        self.assertIsNotNone(m['min_eye_clearance_m'])
        self.assertGreaterEqual(m['min_eye_clearance_m'], clearance - 1e-5)

        # Verify bangs vertices strictly untouched across all 3 keys.
        for key_name in ('blink', 'blinkLeft', 'blinkRight'):
            self.assertTrue(np.all(res[key_name][bangs_start:] == 0.0))
        # Verify exact WL + WR = 1.
        self.assertTrue(np.allclose(res['blinkLeft'] + res['blinkRight'], res['blink'], atol=1e-12))

    def test_mouth_vowels_move_both_upper_and_lower_lips_and_freeze_jaw(self):
        center = np.array([0.0, -0.070, 1.430], dtype=np.float64)
        hw = 0.022
        jaw_fixed_z = 1.400
        pts = []
        up_mask = []
        lo_mask = []
        for x in np.linspace(-0.020, 0.020, 7):
            # Upper lip vertices
            up_mask.append(len(pts))
            pts.append((float(x), -0.070, 1.433))
            # Lower lip vertices
            lo_mask.append(len(pts))
            pts.append((float(x), -0.070, 1.427))
        # Jaw-fixed vertices below jaw_fixed_z (also placed in lo_mask to test strict clamping).
        jaw_start = len(pts)
        for x in np.linspace(-0.015, 0.015, 4):
            lo_mask.append(len(pts))
            pts.append((float(x), -0.068, 1.395))
        verts = np.asarray(pts, dtype=np.float64)

        res = BUILDER.compute_vowel_displacements(
            verts, center, hw, up_mask, lo_mask, jaw_fixed_z=jaw_fixed_z,
        )
        self.assertEqual(tuple(res['vowels'].keys()), BUILDER.VOWEL_NAMES)
        for vname in BUILDER.VOWEL_NAMES:
            met = res['metrics'][vname]
            self.assertGreater(met['upper_lip_max_mm'], 0.5, f'{vname} upper lip did not move')
            self.assertGreater(met['lower_lip_max_mm'], 0.5, f'{vname} lower lip did not move')
            self.assertEqual(met['jaw_fixed_max_mm'], 0.0, f'{vname} leaked into jaw-fixed region')
            self.assertTrue(np.all(res['vowels'][vname][jaw_start:] == 0.0))

    def test_refuses_existing_outputs_and_cli_help_needs_no_blender(self):
        env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'}
        proc = subprocess.run([sys.executable, '-B', str(SCRIPT), '--help'],
                              capture_output=True, text=True, encoding='utf-8', env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for sub in ('eyelash-ribbon', 'blink-key', 'mouth-vowels', 'inpaint-skin', 'bleed-alpha', 'smooth-eyelid-depth'):
            self.assertIn(sub, proc.stdout)

        with tempfile.TemporaryDirectory(prefix='lida-facial-', dir=TEST_TEMP) as work:
            work = Path(work)
            existing = work / 'exists.json'
            existing.write_text('{}', encoding='utf-8')
            with self.assertRaises(ValueError):
                BUILDER._new_output(existing)
            dummy_in = work / 'in.blend'
            dummy_in.write_bytes(b'BLENDER-v300')
            out_blend = work / 'out.blend'
            out_blend.write_bytes(b'already')
            rep = work / 'rep.json'
            run = subprocess.run(
                [sys.executable, '-B', str(SCRIPT), 'eyelash-ribbon',
                 '--input', str(dummy_in), '--face-object', 'Face',
                 '--output-blend', str(out_blend), '--report', str(rep)],
                capture_output=True, text=True, encoding='utf-8', env=env,
            )
            self.assertEqual(run.returncode, 1)
            self.assertEqual(out_blend.read_bytes(), b'already')

    def test_inpaint_skin_multiscale_preserves_gradient_and_excludes_dark_lines(self):
        h, w = 40, 48
        xs = np.linspace(0.0, 1.0, w)[None, :]
        grad_r = np.broadcast_to(0.84 + 0.14 * xs, (h, w))
        grad_g = np.broadcast_to(0.74 + 0.08 * xs, (h, w))
        grad_b = np.broadcast_to(0.70 + 0.08 * xs, (h, w))
        clean = np.stack([grad_r, grad_g, grad_b, np.ones((h, w))], axis=-1).astype(np.float32)

        rgba = clean.copy()
        # Place a dark stroke right next to the mask (must be excluded from skin sampling).
        rgba[12:14, 14:34, :3] = (0.08, 0.04, 0.04)
        # Mask over a baked lash/mouth stain in the middle.
        mask = np.zeros((h, w), dtype=bool)
        mask[15:23, 16:32] = True
        rgba[mask, :3] = (0.15, 0.08, 0.08)

        res = BUILDER.inpaint_skin_multiscale(rgba, mask, dark_luma_threshold=0.72, sigmas=(3.0, 8.0, 16.0))
        out = res['rgba']
        self.assertGreater(res['metrics']['excluded_dark_pixels'], 0)
        self.assertEqual(res['metrics']['masked_pixels'], int(mask.sum()))
        # Outside mask and alpha must remain strictly identical.
        self.assertTrue(np.allclose(out[~mask], rgba[~mask], atol=1e-6))
        self.assertTrue(np.allclose(out[..., 3], rgba[..., 3], atol=1e-6))
        # Filled region must stay close to clean skin gradient (no dark-line bleed) and preserve left->right trend.
        max_err = float(np.max(np.abs(out[mask, :3] - clean[mask, :3])))
        self.assertLess(max_err, 0.06)
        self.assertGreater(float(out[19, 30, 0]), float(out[19, 17, 0]) + 0.02)

    def test_bleed_transparent_edges_removes_white_fringe_and_keeps_alpha_exact(self):
        h, w = 24, 24
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[..., 3] = 0.0                              # white transparent background (typical fringe source)
        rgba[8:16, 8:16, :3] = (0.12, 0.07, 0.05)       # opaque dark-brown eyelash core
        rgba[8:16, 8:16, 3] = 1.0

        res = BUILDER.bleed_transparent_edges(rgba, alpha_threshold=0.05, iterations=4)
        out = res['rgba']
        self.assertEqual(res['metrics']['alpha_max_diff'], 0.0)
        self.assertGreater(res['metrics']['bled_pixels'], 0)
        self.assertTrue(np.allclose(out[..., 3], rgba[..., 3], atol=1e-7))
        # Transparent pixel immediately adjacent to opaque core now carries lash RGB instead of white.
        self.assertTrue(np.allclose(out[7, 12, :3], (0.12, 0.07, 0.05), atol=1e-4))
        self.assertEqual(float(out[7, 12, 3]), 0.0)

    def test_smooth_eyelid_depth_outward_keeps_xz_exact_and_never_sinks_inward(self):
        # 5-vertex grid: center vertex (index 0) dented inward (+Y = -0.055), neighbors at front (-0.062),
        # plus a protruding bump vertex (index 5 at -0.066) that must NOT be pulled inward (+Y).
        verts = np.array([
            [0.030, -0.055, 1.515],  # 0: dented center
            [0.025, -0.062, 1.515],  # 1: left neighbor
            [0.035, -0.062, 1.515],  # 2: right neighbor
            [0.030, -0.062, 1.518],  # 3: top neighbor
            [0.030, -0.062, 1.512],  # 4: bottom neighbor
            [0.040, -0.066, 1.515],  # 5: protruding bump (must not sink inward)
        ], dtype=np.float64)
        adj = {
            0: [1, 2, 3, 4],
            1: [0],
            2: [0, 5],
            3: [0],
            4: [0],
            5: [2],
        }
        res = BUILDER.smooth_eyelid_depth_outward(verts, adj, [0, 5], iterations=20, damping=0.5, forward_sign=-1.0)
        out = res['verts']
        m = res['metrics']
        self.assertEqual(m['xz_max_diff_m'], 0.0)
        self.assertEqual(m['max_inward_move_mm'], 0.0)
        self.assertGreater(m['max_outward_move_mm'], 5.0)
        # Dented vertex moved forward (-Y) close to neighbors (-0.062).
        self.assertAlmostEqual(float(out[0, 1]), -0.062, places=4)
        # Protruding vertex never sank inward toward +Y.
        self.assertEqual(float(out[5, 1]), -0.066)
        self.assertTrue(np.allclose(out[:, [0, 2]], verts[:, [0, 2]], atol=1e-12))

    def test_evaluate_blink_field_syncs_separate_eyelash_without_thickness_collapse(self):
        upper_rim = np.array([
            [0.020, -0.062, 1.512],
            [0.030, -0.063, 1.514],
            [0.040, -0.061, 1.511],
        ], dtype=np.float64)
        lower_rim = np.array([
            [0.020, -0.062, 1.496],
            [0.030, -0.063, 1.496],
            [0.040, -0.061, 1.496],
        ], dtype=np.float64)
        # Face vertices include upper rim and lower rim.
        face_verts = np.vstack([upper_rim, lower_rim])
        face_res = BUILDER.compute_blink_displacements(
            face_verts, [0, 1, 2], [3, 4, 5], [0, 1, 2, 3, 4, 5],
            eye_center={'left': (0.030, -0.052, 1.504)}, eye_radius=0.012, clearance_m=0.0012,
        )
        # Separate eyelash object: root row coincides with upper_rim, tip row sits 2mm forward (-Y) and 1mm up (+Z).
        lash_root = upper_rim.copy()
        lash_tip = upper_rim + np.array([0.0, -0.002, 0.001], dtype=np.float64)
        lash_verts = np.vstack([lash_root, lash_tip])
        lash_res = BUILDER.evaluate_blink_field_on_points(
            lash_verts, upper_rim, lower_rim,
            eye_center={'left': (0.030, -0.052, 1.504)}, eye_radius=0.012, clearance_m=0.0012,
        )
        # Root points at identical coordinates receive identical displacements to face upper rim.
        for key in ('blink', 'blinkLeft', 'blinkRight'):
            self.assertTrue(np.allclose(lash_res[key][:3], face_res[key][:3], atol=1e-12))
        # Eyelash thickness (root-to-tip distance) is preserved without collapsing to 0.
        rest_thick = np.linalg.norm(lash_tip - lash_root, axis=1)
        posed_root = lash_root + lash_res['blink'][:3]
        posed_tip = lash_tip + lash_res['blink'][3:]
        posed_thick = np.linalg.norm(posed_tip - posed_root, axis=1)
        self.assertTrue(np.all(posed_thick >= rest_thick * 0.7))

    def test_script_declares_gpl_is_ascii_and_has_no_destructive_calls(self):
        text = SCRIPT.read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# SPDX-License-Identifier: GPL-3.0-or-later\n'))
        self.assertIn('Copyright (C) 2026 Lida', text)
        text.encode('ascii')
        for forbidden in ('save_mainfile', 'unlink(', 'register_class', 'bpy.app.handlers', 'rmtree'):
            self.assertNotIn(forbidden, text)


if __name__ == '__main__':
    unittest.main()
