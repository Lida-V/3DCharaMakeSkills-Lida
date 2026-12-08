"""Portable regression checks; Blender integration fixtures remain outside this package."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lida-avatar-workflow/scripts/lida_model_tools.py'
spec = importlib.util.spec_from_file_location('portable_model_tools', SCRIPT)
TOOLS = importlib.util.module_from_spec(spec)
spec.loader.exec_module(TOOLS)
TEST_TEMP = Path(os.environ.get('LIDA_DISTRIBUTION_TEST_TEMP', str(Path(tempfile.gettempdir()) / 'lida-distribution-tests')))


def snapshot():
    component = {'count': 4, 'sha256': 'a' * 64}
    return {'schema': TOOLS.SNAPSHOT_SCHEMA,
            'source': {'name': 'fixture.blend', 'sha256': 'b' * 64}, 'rig': 'Rig',
            'meshes': {'Body': {'coordinates': deepcopy(component), 'topology': deepcopy(component),
                                'uv': {'Main': deepcopy(component)},
                                'weights': {'status': 'captured', 'deform_bones': ['Bone'], **deepcopy(component)},
                                'shape_keys': {'Basis': {'relative_key': 'Basis', 'is_basis': True, **deepcopy(component)}},
                                'material_slots': deepcopy(component)}}}


class ModelToolChecks(unittest.TestCase):
    def setUp(self):
        TEST_TEMP.mkdir(parents=True, exist_ok=True)

    def test_import_and_help_need_no_blender_or_file_writes(self):
        with tempfile.TemporaryDirectory(prefix='lida-model-import-', dir=TEST_TEMP) as work:
            code = ('import importlib.util,sys,pathlib; '
                    'p=pathlib.Path(sys.argv[1]); '
                    's=importlib.util.spec_from_file_location("model_helpers",p); '
                    'm=importlib.util.module_from_spec(s); s.loader.exec_module(m); '
                    'assert "bpy" not in sys.modules; assert not list(pathlib.Path.cwd().iterdir())')
            env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'}
            proc = subprocess.run([sys.executable, '-B', '-c', code, str(SCRIPT)], cwd=work,
                                  capture_output=True, text=True, encoding='utf-8', env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            proc = subprocess.run([sys.executable, '-B', str(SCRIPT), '--help'], cwd=work,
                                  capture_output=True, text=True, encoding='utf-8', env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(list(Path(work).iterdir()), [])

    def test_file_sha_is_provenance_not_mesh_change(self):
        left = snapshot()
        right = deepcopy(left)
        right['source'] = {'name': 'saved-again.blend', 'sha256': 'c' * 64}
        report = TOOLS.compare_snapshots(left, right)
        self.assertTrue(report['equal'])
        self.assertEqual(report['status'], 'equal_captured_fields')
        self.assertTrue(any('drivers' in value for value in report['unverified']))

    def test_equal_counts_do_not_hide_connectivity_change(self):
        left = snapshot()
        right = deepcopy(left)
        right['meshes']['Body']['topology']['sha256'] = 'd' * 64
        report = TOOLS.compare_snapshots(left, right)
        self.assertFalse(report['equal'])
        self.assertEqual([(r['mesh'], r['field']) for r in report['differences']], [('Body', 'topology')])

    def test_missing_and_added_meshes_are_reported(self):
        left = snapshot()
        right = deepcopy(left)
        right['meshes']['Cloth'] = right['meshes'].pop('Body')
        report = TOOLS.compare_snapshots(left, right)
        self.assertEqual({(r['mesh'], r['change']) for r in report['differences']},
                         {('Body', 'removed'), ('Cloth', 'added')})

    def test_unverified_weights_remain_unverified_when_equal(self):
        item = snapshot()
        item['rig'] = None
        item['meshes']['Body']['weights'] = {'status': 'not_verified', 'reason': 'No explicit rig'}
        report = TOOLS.compare_snapshots(item, deepcopy(item))
        self.assertTrue(report['equal'])
        self.assertTrue(any('without an explicit rig' in value for value in report['unverified']))

    def test_corrupt_snapshot_is_rejected_before_comparison(self):
        malformed = []
        item = snapshot(); del item['meshes']['Body']['uv']; malformed.append(item)
        item = snapshot(); item['meshes']['Body']['coordinates']['count'] = True; malformed.append(item)
        item = snapshot(); item['meshes']['Body']['topology']['sha256'] = 'z' * 64; malformed.append(item)
        item = snapshot(); item['meshes']['Body']['shape_keys']['Basis']['count'] = 3; malformed.append(item)
        item = snapshot(); item['meshes']['Body']['weights']['count'] = 3; malformed.append(item)
        for index, item in enumerate(malformed):
            with self.subTest(case=index), self.assertRaises(ValueError):
                TOOLS.compare_snapshots(snapshot(), item)

    def test_humanoid_mapping_is_explicit_versioned_and_not_inferred(self):
        mapping = {'schema': TOOLS.HUMANOID_MAP_SCHEMA, 'spec_version': '1.0',
                   'human_bones': {'hips': 'Custom pelvis', 'leftThumbMetacarpal': 'Thumb root.L'}}
        original = deepcopy(mapping)
        self.assertEqual(TOOLS._validate_humanoid_map(mapping), mapping['human_bones'])
        self.assertEqual(mapping, original)
        invalid = [None, {'hips': 'Hips'}]
        item = deepcopy(mapping); item['spec_version'] = '0.0'; invalid.append(item)
        item = deepcopy(mapping); item['human_bones'] = {'leftThumbIntermediate': 'Thumb.L'}; invalid.append(item)
        item = deepcopy(mapping); item['human_bones'] = {'hips': {'node': 1}}; invalid.append(item)
        item = deepcopy(mapping); item['human_bones'] = {'hips': '   '}; invalid.append(item)
        for index, item in enumerate(invalid):
            with self.subTest(case=index), self.assertRaises(ValueError):
                TOOLS._validate_humanoid_map(item)

    def test_duplicate_mapping_keys_cannot_silently_replace_an_assignment(self):
        raw = '{"human_bones":{"hips":"First","hips":"Second"}}'
        with self.assertRaises(ValueError):
            json.loads(raw, object_pairs_hook=TOOLS._unique_json_pairs)
        raw = '{"human_bones":{"hips":"First","spine":"Second"}}'
        self.assertEqual(json.loads(raw, object_pairs_hook=TOOLS._unique_json_pairs),
                         {'human_bones': {'hips': 'First', 'spine': 'Second'}})

    def test_compare_cli_can_run_without_blender(self):
        with tempfile.TemporaryDirectory(prefix='lida-model-compare-', dir=TEST_TEMP) as work:
            directory = Path(work)
            left = directory / 'left.json'
            right = directory / 'right.json'
            report = directory / 'difference.json'
            left.write_text(json.dumps(snapshot()), encoding='utf-8')
            changed = snapshot()
            changed['meshes']['Body']['coordinates']['sha256'] = 'e' * 64
            right.write_text(json.dumps(changed), encoding='utf-8')
            proc = subprocess.run([sys.executable, '-B', str(SCRIPT), 'compare', '--left', str(left),
                                  '--right', str(right), '--report', str(report)],
                                  capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertEqual(json.loads(report.read_text(encoding='utf-8'))['status'], 'different')
            original = report.read_bytes()
            proc = subprocess.run([sys.executable, '-B', str(SCRIPT), 'compare', '--left', str(left),
                                  '--right', str(right), '--report', str(report)],
                                  capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(report.read_bytes(), original)

    def _mat_from_xz(self, x_vec, z_vec):
        return [
            [x_vec[0], 0.0, z_vec[0], 0.0],
            [x_vec[1], 1.0, z_vec[1], 0.0],
            [x_vec[2], 0.0, z_vec[2], 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]

    def test_bone_axes_audit_passes_clean_symmetric_rig(self):
        import math
        rest_bones = {
            'Hips': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))},
            'Spine': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))},
            'Head': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))},
            'Arm.L': {'matrix_local': self._mat_from_xz((0.0, 0.2, 0.98), (0.0, -0.98, 0.2))},
            'Arm.R': {'matrix_local': self._mat_from_xz((0.0, 0.2, 0.98), (0.0, -0.98, 0.2))},
        }
        hmap = {'hips': 'Hips', 'spine': 'Spine', 'head': 'Head', 'leftUpperArm': 'Arm.L', 'rightUpperArm': 'Arm.R'}
        rep_x = TOOLS.audit_bone_axes(rest_bones, hmap, symmetry_axis='X')
        self.assertEqual(rep_x['findings'], [])

        ang = math.radians(5.0)
        rest_y = {
            'Hips': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, -1.0, 0.0))},
            'Head': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, -1.0, 0.0))},
            'Shoulder.L': {'matrix_local': self._mat_from_xz((math.cos(ang), 0.0, math.sin(ang)), (0.0, 0.2, 0.98))},
            'Shoulder.R': {'matrix_local': self._mat_from_xz((math.cos(ang), 0.0, math.sin(ang)), (0.0, -0.18, 0.98))},
        }
        hmap_y = {'hips': 'Hips', 'head': 'Head', 'leftShoulder': 'Shoulder.L', 'rightShoulder': 'Shoulder.R'}
        rep_y = TOOLS.audit_bone_axes(rest_y, hmap_y, symmetry_axis='Y')
        self.assertEqual(rep_y['findings'], [])

    def test_bone_axes_audit_flags_center_skew_and_lr_asymmetry(self):
        rest_bones = {
            'UpperChest': {'matrix_local': self._mat_from_xz((0.93, 0.26, 0.25), (0.25, -0.97, 0.07))},
            'Head': {'matrix_local': self._mat_from_xz((0.82, -0.45, -0.36), (-0.36, -0.89, 0.27))},
            'LowerArm.L': {'matrix_local': self._mat_from_xz((1.0, -0.02, 0.0), (0.0, 0.06, 1.0))},
            'LowerArm.R': {'matrix_local': self._mat_from_xz((0.79, -0.02, 0.61), (0.61, 0.06, -0.79))},
        }
        hmap = {
            'upperChest': 'UpperChest',
            'head': 'Head',
            'leftLowerArm': 'LowerArm.L',
            'rightLowerArm': 'LowerArm.R',
        }
        rep = TOOLS.audit_bone_axes(rest_bones, hmap, symmetry_axis='Y')
        codes = {f['code'] for f in rep['findings']}
        self.assertEqual(codes, {'center_bone_roll_skew', 'lr_bone_roll_asymmetry'})
        self.assertGreater(rep['center_bones']['head']['skew_deg'], 25.0)
        self.assertGreater(rep['lr_pairs']['leftLowerArm/rightLowerArm']['asymmetry_deg'], 35.0)

    def test_bone_axes_audit_rejects_invalid_symmetry_axis(self):
        with self.assertRaises(ValueError):
            TOOLS.audit_bone_axes({}, {}, symmetry_axis='Z')

    def test_infer_standard_human_bones_jbip_mixamo_and_generic(self):
        jbip, conv = TOOLS.infer_standard_human_bones({
            'J_Bip_C_Hips': {}, 'J_Bip_L_LowerLeg': {}, 'J_Bip_R_LowerLeg': {}, 'J_Bip_L_ToeBase': {},
        })
        self.assertEqual(conv, 'vrm_j_bip')
        self.assertEqual(jbip['leftLowerLeg'], 'J_Bip_L_LowerLeg')
        self.assertEqual(jbip['leftToes'], 'J_Bip_L_ToeBase')

        mix, conv_m = TOOLS.infer_standard_human_bones({
            'mixamorig:Hips': {}, 'mixamorig:LeftLeg': {}, 'mixamorig:RightToeBase': {},
        })
        self.assertEqual(conv_m, 'mixamo')
        self.assertEqual(mix['leftLowerLeg'], 'mixamorig:LeftLeg')
        self.assertEqual(mix['rightToes'], 'mixamorig:RightToeBase')

        none_map, none_conv = TOOLS.infer_standard_human_bones({'CustomBoneA': {}, 'CustomBoneB': {}})
        self.assertIsNone(none_map)
        self.assertIsNone(none_conv)

    def test_bone_axes_audit_catches_one_sided_180_degree_roll_flip(self):
        rest_bones = {
            'LowerLeg.L': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))},
            # Right lower leg rolled 180 deg so local +Z points forward (-Y) instead of backward (+Y).
            'LowerLeg.R': {'matrix_local': self._mat_from_xz((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0))},
        }
        hmap = {'leftLowerLeg': 'LowerLeg.L', 'rightLowerLeg': 'LowerLeg.R'}
        rep = TOOLS.audit_bone_axes(rest_bones, hmap, symmetry_axis='X')
        codes = {f['code'] for f in rep['findings']}
        self.assertIn('lr_bone_roll_asymmetry', codes)
        self.assertGreater(rep['lr_pairs']['leftLowerLeg/rightLowerLeg']['asymmetry_deg'], 170.0)
        self.assertIn('knee_hinge_inverted', codes)

    def test_bone_axes_audit_flags_knee_hinge_inverted_and_toe_roll_sideways(self):
        rest_bones = {
            # Both shins have local +Z pointing forward (-Y) -> bird-leg knee inversion.
            'J_Bip_L_LowerLeg': {'matrix_local': self._mat_from_xz((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0))},
            'J_Bip_R_LowerLeg': {'matrix_local': self._mat_from_xz((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0))},
            # Both toes rolled sideways (local +Z pointing along X, |z_axis[2]| < 0.5).
            'J_Bip_L_ToeBase': {'matrix_local': self._mat_from_xz((0.0, 0.0, 1.0), (1.0, 0.0, 0.0))},
            'J_Bip_R_ToeBase': {'matrix_local': self._mat_from_xz((0.0, 0.0, 1.0), (-1.0, 0.0, 0.0))},
        }
        hmap, _ = TOOLS.infer_standard_human_bones(rest_bones)
        rep = TOOLS.audit_bone_axes(rest_bones, hmap, symmetry_axis='X')
        codes = {f['code'] for f in rep['findings']}
        self.assertIn('knee_hinge_inverted', codes)
        self.assertIn('toe_roll_sideways', codes)
        self.assertTrue(rep['knee_hinges']['leftLowerLeg']['inverted'])
        self.assertTrue(rep['toe_rolls']['leftToes']['sideways'])

    def test_bone_axes_audit_passes_normal_knee_hinge_and_upright_toe_roll(self):
        rest_bones = {
            'J_Bip_L_LowerLeg': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))},
            'J_Bip_R_LowerLeg': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))},
            'J_Bip_L_ToeBase': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))},
            'J_Bip_R_ToeBase': {'matrix_local': self._mat_from_xz((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))},
        }
        hmap, _ = TOOLS.infer_standard_human_bones(rest_bones)
        rep = TOOLS.audit_bone_axes(rest_bones, hmap, symmetry_axis='X')
        self.assertEqual(rep['findings'], [])
        self.assertFalse(rep['knee_hinges']['leftLowerLeg']['inverted'])
        self.assertFalse(rep['toe_rolls']['leftToes']['sideways'])

    def test_grounding_audit_passes_level_toes_and_grounded_soles(self):
        rest_bones = {
            'Toe.L': {'head_local': [0.16, -0.114, 0.028], 'tail_local': [0.16, -0.178, 0.028]},
            'Toe.R': {'head_local': [-0.13, -0.114, 0.028], 'tail_local': [-0.13, -0.178, 0.028]},
        }
        hmap = {'leftToes': 'Toe.L', 'rightToes': 'Toe.R'}
        rep = TOOLS.audit_grounding(rest_bones, hmap, mesh_sole_z={'left_min_z': 0.0, 'right_min_z': 0.0})
        self.assertEqual(rep['status'], 'inspected')
        self.assertEqual(rep['findings'], [])

    def test_grounding_audit_flags_underground_steep_toes_and_floating_sole(self):
        rest_bones = {
            'Toe.L': {'head_local': [0.1746, -0.114, 0.0582], 'tail_local': [0.1869, -0.2059, -0.0092]},
            'Toe.R': {'head_local': [-0.1379, -0.114, 0.0582], 'tail_local': [-0.1440, -0.2059, -0.0092]},
        }
        hmap = {'leftToes': 'Toe.L', 'rightToes': 'Toe.R'}
        rep = TOOLS.audit_grounding(rest_bones, hmap, mesh_sole_z={'left_min_z': 0.0, 'right_min_z': 0.00232})
        codes = {f['code'] for f in rep['findings']}
        self.assertEqual(
            codes,
            {'toe_bone_below_floor', 'toe_bone_steep_pitch', 'sole_grounding_offset', 'sole_lr_height_mismatch'},
        )

    @staticmethod
    def _tube_mesh(z0, z1, radius=0.05, segments=12, cap_bottom=True, cap_top=True, top_z_offsets=None):
        import math
        verts = []
        faces = []
        for k in range(segments):
            ang = 2.0 * math.pi * k / segments
            verts.append((radius * math.cos(ang), radius * math.sin(ang), z0))
        for k in range(segments):
            ang = 2.0 * math.pi * k / segments
            dz = top_z_offsets[k] if top_z_offsets else 0.0
            verts.append((radius * math.cos(ang), radius * math.sin(ang), z1 + dz))
        for k in range(segments):
            nxt = (k + 1) % segments
            faces.append((k, nxt, segments + nxt, segments + k))
        if cap_bottom:
            c_idx = len(verts)
            verts.append((0.0, 0.0, z0))
            for k in range(segments):
                nxt = (k + 1) % segments
                faces.append((c_idx, nxt, k))
        if cap_top:
            c_idx = len(verts)
            verts.append((0.0, 0.0, z1))
            for k in range(segments):
                nxt = (k + 1) % segments
                faces.append((c_idx, segments + k, segments + nxt))
        return verts, faces

    def test_neck_audit_passes_closed_neck_mesh(self):
        verts, faces = self._tube_mesh(1.10, 1.45, radius=0.055, segments=12, cap_bottom=True, cap_top=True)
        rep = TOOLS.audit_neck_meshes_data({'Body': {'vertices': verts, 'faces': faces}}, z_min=1.20, z_max=1.40)
        self.assertEqual(rep['status'], 'ok')
        self.assertEqual(rep['mechanical']['finding_count'], 0)
        self.assertEqual(rep['floating_islands'], [])
        self.assertEqual(rep['neck_open_loops'], [])
        self.assertEqual(rep['jagged_rims'], [])
        self.assertTrue(rep['unverified'])

    def test_neck_audit_flags_floating_throat_scrap(self):
        verts, faces = self._tube_mesh(1.10, 1.45, radius=0.055, segments=12, cap_bottom=True, cap_top=True)
        base = len(verts)
        verts.extend([
            (0.0, -0.065, 1.29),
            (0.008, -0.065, 1.29),
            (0.004, -0.065, 1.30),
        ])
        faces.append((base, base + 1, base + 2))
        rep = TOOLS.audit_neck_meshes_data({'Body': {'vertices': verts, 'faces': faces}}, z_min=1.20, z_max=1.40)
        self.assertEqual(rep['status'], 'findings')
        self.assertEqual(rep['mechanical']['floating_island_count'], 1)
        island = rep['floating_islands'][0]
        self.assertEqual(island['object'], 'Body')
        self.assertEqual(island['face_count'], 1)
        self.assertTrue(island['in_neck_band'])

    def test_neck_audit_flags_exposed_open_neck_cut_loop(self):
        verts, faces = self._tube_mesh(1.10, 1.30, radius=0.055, segments=12, cap_bottom=True, cap_top=False)
        rep = TOOLS.audit_neck_meshes_data({'Body': {'vertices': verts, 'faces': faces}}, z_min=1.20, z_max=1.40)
        self.assertEqual(rep['status'], 'findings')
        self.assertEqual(rep['mechanical']['neck_open_loop_count'], 1)
        self.assertEqual(rep['neck_open_loops'][0]['object'], 'Body')
        self.assertEqual(rep['neck_open_loops'][0]['vertex_count'], 12)
        self.assertEqual(rep['jagged_rims'], [])

        # When a partner head mesh shares the exact seam ring, it is no longer flagged as exposed.
        h_verts, h_faces = self._tube_mesh(1.30, 1.55, radius=0.055, segments=12, cap_bottom=False, cap_top=True)
        rep_joined = TOOLS.audit_neck_meshes_data(
            {'Body': {'vertices': verts, 'faces': faces}, 'Head': {'vertices': h_verts, 'faces': h_faces}},
            z_min=1.20, z_max=1.40,
        )
        self.assertEqual(rep_joined['mechanical']['neck_open_loop_count'], 0)

    def test_neck_audit_flags_jagged_collar_rim(self):
        zig = [0.008 if k % 2 == 0 else -0.008 for k in range(12)]
        verts, faces = self._tube_mesh(
            1.10, 1.30, radius=0.06, segments=12, cap_bottom=True, cap_top=False, top_z_offsets=zig
        )
        rep = TOOLS.audit_neck_meshes_data({'Collar': {'vertices': verts, 'faces': faces}}, z_min=1.20, z_max=1.40)
        self.assertEqual(rep['status'], 'findings')
        self.assertEqual(rep['mechanical']['jagged_rim_count'], 1)
        rim = rep['jagged_rims'][0]
        self.assertEqual(rim['object'], 'Collar')
        self.assertGreaterEqual(rim['z_reversals'], 6)
        self.assertGreaterEqual(rim['max_step_dz'], 0.015)

    @staticmethod
    def _uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012, lat_steps=8, lon_steps=12, flip_normals=False, front_indent=0.0):
        import math
        cx, cy, cz = center
        verts = []
        faces = []
        verts.append((cx, cy, cz + radius))
        for i in range(1, lat_steps):
            theta = math.pi * i / lat_steps
            st = math.sin(theta)
            ct = math.cos(theta)
            for j in range(lon_steps):
                phi = 2.0 * math.pi * j / lon_steps
                x = cx + radius * st * math.cos(phi)
                y = cy + radius * st * math.sin(phi)
                z = cz + radius * ct
                if front_indent > 0.0 and (y - cy) < -0.5 * radius:
                    r_xz = math.hypot(x - cx, z - cz)
                    if r_xz < 0.45 * radius:
                        y += front_indent
                verts.append((x, y, z))
        verts.append((cx, cy, cz - radius))
        south = len(verts) - 1

        def add_face(poly):
            faces.append(tuple(reversed(poly)) if flip_normals else tuple(poly))

        for j in range(lon_steps):
            jn = (j + 1) % lon_steps
            add_face((0, 1 + j, 1 + jn))
        for i in range(lat_steps - 2):
            row0 = 1 + i * lon_steps
            row1 = 1 + (i + 1) * lon_steps
            for j in range(lon_steps):
                jn = (j + 1) % lon_steps
                add_face((row0 + j, row1 + j, row1 + jn, row0 + jn))
        last_row = 1 + (lat_steps - 2) * lon_steps
        for j in range(lon_steps):
            jn = (j + 1) % lon_steps
            add_face((last_row + j, south, last_row + jn))
        return verts, faces

    def test_eye_audit_passes_clean_four_layer_setup(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        # Open eye-socket frame (no face covering the central opening).
        face_v = [
            (0.016, -0.063, 1.486), (0.044, -0.063, 1.486),
            (0.044, -0.063, 1.514), (0.016, -0.063, 1.514),
            (0.020, -0.063, 1.490), (0.040, -0.063, 1.490),
            (0.040, -0.063, 1.510), (0.020, -0.063, 1.510),
        ]
        face_f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        # Outward (-Y) facing eyelash quad close to the upper eyelid rim (gap <= 3mm).
        lash_v = [
            (0.020, -0.064, 1.5095), (0.040, -0.064, 1.5095),
            (0.040, -0.0645, 1.511), (0.020, -0.0645, 1.511),
        ]
        lash_f = [(0, 1, 2, 3)]
        shadow_v = [(0.025, -0.0635, 1.505), (0.035, -0.0635, 1.505), (0.030, -0.0635, 1.508)]
        hl_v = [(0.028, -0.0645, 1.502), (0.032, -0.0645, 1.502), (0.030, -0.0645, 1.505)]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={'Eyelash': {'vertices': lash_v, 'faces': lash_f}},
            highlight_meshes={'Highlight': {'vertices': hl_v, 'faces': [(0, 1, 2)]}},
            shadow_meshes={'LidShadow': {'vertices': shadow_v, 'faces': [(0, 1, 2)]}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': face_f},
            highlight_materials=[{
                'object': 'Highlight', 'material': 'Mat_HL',
                'alpha_linked': True, 'blend_method': 'BLENDED', 'has_emission_or_unlit': True,
                'output_shader_type': 'BSDF_PRINCIPLED', 'uses_principled_bsdf': True,
            }],
            cornea_materials=[{
                'object': 'Cornea', 'material': 'Mat_Cornea', 'metallic': 0.0,
                'output_shader_type': 'BSDF_PRINCIPLED', 'uses_principled_bsdf': True,
            }],
        )
        self.assertEqual(rep['status'], 'ok')
        self.assertEqual(rep['mechanical']['finding_count'], 0)
        self.assertTrue(rep['unverified'])

    def test_eye_audit_flags_inverted_normals_and_excessive_recess_or_concavity(self):
        eye_v, eye_f = self._uv_sphere_mesh(
            center=(0.03, -0.04, 1.50), radius=0.012, flip_normals=True, front_indent=0.006
        )
        face_v = [
            (0.018, -0.063, 1.488), (0.042, -0.063, 1.488),
            (0.042, -0.063, 1.512), (0.018, -0.063, 1.512),
        ]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': [(0, 1, 2, 3)]},
        )
        codes = {f['code'] for f in rep['eye_issues']}
        self.assertIn('eye_inverted_normals', codes)
        self.assertIn('eye_excessive_recess', codes)
        self.assertIn('eye_excessive_concavity', codes)

    def test_eye_audit_flags_missing_or_degenerate_eyelashes(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        rep_missing = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={},
        )
        self.assertEqual({f['code'] for f in rep_missing['eyelash_issues']}, {'missing_eyelash_object'})

        degen_v = [(0.02, -0.065, 1.50), (0.02, -0.065, 1.50), (0.02, -0.065, 1.50)]
        rep_degen = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={'Face': {'vertices': degen_v, 'faces': [(0, 1, 2)]}},
            face_mesh={'name': 'Face', 'vertices': eye_v, 'faces': eye_f},
        )
        codes = {f['code'] for f in rep_degen['eyelash_issues']}
        self.assertIn('eyelash_not_independent', codes)
        self.assertIn('eyelash_degenerate_faces', codes)

    def test_eye_audit_flags_opaque_unlinked_buried_highlight_and_metallic_cornea(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        shadow_v = [(0.025, -0.065, 1.505), (0.035, -0.065, 1.505), (0.030, -0.065, 1.508)]
        hl_v = [(0.028, -0.062, 1.502), (0.032, -0.062, 1.502), (0.030, -0.062, 1.505)]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            highlight_meshes={'Highlight': {'vertices': hl_v, 'faces': [(0, 1, 2)]}},
            shadow_meshes={'LidShadow': {'vertices': shadow_v, 'faces': [(0, 1, 2)]}},
            highlight_materials=[{
                'object': 'Highlight', 'material': 'Mat_HL',
                'alpha_linked': False, 'blend_method': 'OPAQUE', 'has_emission_or_unlit': False,
            }],
            cornea_materials=[{'object': 'Cornea', 'material': 'Mat_Cornea', 'metallic': 0.5}],
        )
        codes = {f['code'] for f in rep['material_and_layer_issues']}
        self.assertEqual(
            codes,
            {
                'highlight_alpha_unlinked',
                'highlight_not_blended',
                'highlight_missing_emission_or_unlit',
                'highlight_behind_shadow',
                'cornea_high_metallic',
            },
        )

    def test_eye_audit_flags_mix_shader_gltf_incompatible(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            highlight_materials=[{
                'object': 'Highlight', 'material': 'Mat_HL_Mix',
                'alpha_linked': True, 'blend_method': 'BLENDED', 'has_emission_or_unlit': True,
                'output_shader_type': 'MIX_SHADER', 'uses_principled_bsdf': False,
            }],
            shadow_materials=[{
                'object': 'LidShadow', 'material': 'Mat_Shadow_Mix',
                'output_shader_type': 'MIX_SHADER', 'uses_principled_bsdf': False,
            }],
        )
        incompat = [f for f in rep['material_and_layer_issues'] if f['code'] == 'gltf_incompatible_shader']
        self.assertEqual(len(incompat), 2)
        self.assertEqual({f['layer'] for f in incompat}, {'highlight', 'shadow'})

    def test_eye_audit_flags_inverted_eyelash_normals(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        # Reversed winding so normals point inward (+Y).
        lash_v = [
            (0.020, -0.065, 1.508), (0.040, -0.065, 1.508),
            (0.040, -0.066, 1.511), (0.020, -0.066, 1.511),
        ]
        lash_f = [(0, 3, 2, 1)]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={'Eyelash': {'vertices': lash_v, 'faces': lash_f}},
        )
        codes = {f['code'] for f in rep['eyelash_issues']}
        self.assertIn('eyelash_inverted_normals', codes)
        self.assertGreater(rep['eyelashes']['Eyelash']['inverted_normal_ratio'], 0.2)

        # Also catch an upper eyelash ribbon whose normals face forward-downward (ny < 0, nz < -0.25).
        down_lash_v = [
            (0.020, -0.066, 1.508), (0.040, -0.066, 1.508),
            (0.040, -0.064, 1.5095), (0.020, -0.064, 1.5095),
        ]
        down_lash_f = [(0, 3, 2, 1)]
        rep_down = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={'UpperLash': {'vertices': down_lash_v, 'faces': down_lash_f}},
        )
        self.assertIn('eyelash_inverted_normals', {f['code'] for f in rep_down['eyelash_issues']})

    def test_eye_audit_flags_face_front_occlusion_leftover_eye_floor(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        # Leftover uncut eye-floor quad directly in front of the eyeball (-Y).
        face_v = [
            (0.016, -0.063, 1.486), (0.044, -0.063, 1.486),
            (0.044, -0.063, 1.514), (0.016, -0.063, 1.514),
        ]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': [(0, 1, 2, 3)]},
        )
        codes = {f['code'] for f in rep['eye_issues']}
        self.assertIn('eye_front_occluded_by_face', codes)
        self.assertGreater(rep['eyes']['Eye.L']['front_occlusion_ratio'], 0.5)

    def test_poly_optimize_already_within_budget(self):
        infos = {
            'Face': {'triangles': 15000, 'has_shape_keys': True},
            'Dress': {'triangles': 30000, 'has_shape_keys': False},
        }
        rep = TOOLS.plan_polygon_optimization(infos, target_tris=70000)
        self.assertEqual(rep['status'], 'already_within_budget')
        self.assertTrue(rep['achievable'])
        self.assertEqual(rep['meshes']['Face']['ratio'], 1.0)
        self.assertEqual(rep['meshes']['Dress']['ratio'], 1.0)
        self.assertTrue(rep['unverified'])

    def test_poly_optimize_protects_face_hands_shape_keys_for_vrchat_pc(self):
        infos = {
            'Face_Mesh': {'triangles': 22000, 'has_shape_keys': True},
            'Hand_L': {'triangles': 6000, 'has_shape_keys': False},
            'Skirt_Morph': {'triangles': 10000, 'has_shape_keys': True},
            'Body_Torso': {'triangles': 20000, 'has_shape_keys': False},
            'Coat': {'triangles': 40000, 'has_shape_keys': False},
        }
        rep = TOOLS.plan_polygon_optimization(infos, target_tris=70000, min_ratio=0.35)
        self.assertEqual(rep['status'], 'plan_ready')
        self.assertTrue(rep['achievable'])
        for pname in ('Face_Mesh', 'Hand_L', 'Skirt_Morph'):
            self.assertTrue(rep['meshes'][pname]['protected'])
            self.assertEqual(rep['meshes'][pname]['ratio'], 1.0)
        for rname in ('Body_Torso', 'Coat'):
            self.assertFalse(rep['meshes'][rname]['protected'])
            self.assertGreaterEqual(rep['meshes'][rname]['ratio'], 0.35)
            self.assertLess(rep['meshes'][rname]['ratio'], 1.0)
        self.assertLessEqual(rep['budget']['estimated_after_total_tris'], 70000)

    def test_poly_optimize_refuses_to_break_protection_when_unachievable(self):
        infos = {
            'Face': {'triangles': 18000, 'has_shape_keys': True},
            'Hands': {'triangles': 8000, 'has_shape_keys': False},
            'Dress': {'triangles': 20000, 'has_shape_keys': False},
        }
        rep = TOOLS.plan_polygon_optimization(infos, target_tris=20000, min_ratio=0.35)
        self.assertEqual(rep['status'], 'budget_unachievable_with_protection')
        self.assertFalse(rep['achievable'])
        self.assertGreater(rep['budget']['shortfall_tris'], 0)
        self.assertEqual(rep['meshes']['Face']['ratio'], 1.0)
        self.assertEqual(rep['meshes']['Hands']['ratio'], 1.0)

    def test_poly_optimize_protects_kanzashi_strand_uv_and_explicit_objects(self):
        infos = {
            'Hair_Main': {'triangles': 25000, 'has_shape_keys': False, 'uv_layers': ['UVMap', 'LW_StrandUV']},
            'Ribbon_Key': {'triangles': 10000, 'has_shape_keys': False},
            'Boots': {'triangles': 60000, 'has_shape_keys': False},
        }
        rep = TOOLS.plan_polygon_optimization(
            infos, target_tris=70000, min_ratio=0.35, protect_objects=['Ribbon_Key']
        )
        self.assertTrue(rep['meshes']['Hair_Main']['protected'])
        self.assertIn('kanzashi_strand_uv', rep['meshes']['Hair_Main']['protection_reasons'])
        self.assertTrue(rep['meshes']['Ribbon_Key']['protected'])
        self.assertIn('explicit_protect', rep['meshes']['Ribbon_Key']['protection_reasons'])
        self.assertFalse(rep['meshes']['Boots']['protected'])
        self.assertLess(rep['meshes']['Boots']['ratio'], 1.0)

    def test_poly_optimize_reports_unused_material_slots_and_budget(self):
        infos = {
            'Face': {
                'triangles': 10000, 'has_shape_keys': True,
                'material_slots': ['Mat_Face', 'Mat_Unused_Face'],
                'unused_material_slots': ['Mat_Unused_Face'],
            },
            'Dress': {
                'triangles': 20000, 'has_shape_keys': False,
                'material_slots': ['Mat_Dress', 'Mat_Trim', 'Mat_Unused_Dress'],
                'unused_material_slots': ['Mat_Unused_Dress'],
            },
        }
        rep = TOOLS.plan_polygon_optimization(infos, target_tris=70000, max_materials=2)
        self.assertEqual(rep['material_budget']['unique_used_materials'], 3)
        self.assertFalse(rep['material_budget']['within_material_budget'])
        cleanup = {item['object']: item for item in rep['material_budget']['unused_slot_objects']}
        self.assertFalse(cleanup['Face']['will_remove'])
        self.assertTrue(cleanup['Dress']['will_remove'])

    def test_poly_optimize_platform_mismatch_warnings(self):
        infos = {
            'Face': {
                'triangles': 16000, 'has_shape_keys': True,
                'material_slots': ['Mat_Face', 'Mat_Eye', 'Mat_Lash'],
            },
            'Hands': {
                'triangles': 6000, 'has_shape_keys': False,
                'material_slots': ['Mat_Skin'],
            },
            'Dress': {
                'triangles': 20000, 'has_shape_keys': False,
                'material_slots': ['Mat_Dress', 'Mat_Trim'],
            },
        }
        rep = TOOLS.plan_polygon_optimization(infos, platform='vrchat-quest')
        self.assertEqual(rep['platform']['id'], 'vrchat-quest')
        self.assertEqual(rep['budget']['target_tris'], 20000)
        self.assertEqual(rep['material_budget']['max_materials'], 4)
        self.assertFalse(rep['achievable'])
        codes = {w['code'] for w in rep['platform_warnings']}
        self.assertEqual(codes, {'platform_triangle_budget_unachievable', 'platform_material_budget_exceeded'})
        for w in rep['platform_warnings']:
            self.assertIn('VRChat Quest', w['message'])

    @staticmethod
    def _spherical_cap_mesh(center=(0.03, -0.05, 1.50), radius=0.012, half_angle_deg=90.0, rings=5, segs=12):
        import math
        cx, cy, cz = center
        max_rad = math.radians(half_angle_deg)
        verts = [(cx, cy - radius, cz)]
        faces = []
        for r_i in range(1, rings + 1):
            alpha = max_rad * r_i / rings
            sa = math.sin(alpha)
            ca = math.cos(alpha)
            for j in range(segs):
                phi = 2.0 * math.pi * j / segs
                x = cx + radius * sa * math.cos(phi)
                y = cy - radius * ca
                z = cz + radius * sa * math.sin(phi)
                verts.append((x, y, z))
        for j in range(segs):
            jn = (j + 1) % segs
            faces.append((0, 1 + j, 1 + jn))
        for r_i in range(rings - 1):
            row0 = 1 + r_i * segs
            row1 = 1 + (r_i + 1) * segs
            for j in range(segs):
                jn = (j + 1) % segs
                faces.append((row0 + j, row1 + j, row1 + jn, row0 + jn))
        return verts, faces

    def test_eye_audit_wide_sclera_shell_with_nose_tip_no_false_recess(self):
        eye_v, eye_f = self._spherical_cap_mesh(center=(0.03, -0.05, 1.50), radius=0.012, half_angle_deg=90.0)
        # Eyelid rim at y=-0.063 plus a far-protruding nose tip at x=0.0, y=-0.095.
        face_v = [
            (0.016, -0.063, 1.486), (0.044, -0.063, 1.486),
            (0.044, -0.063, 1.514), (0.016, -0.063, 1.514),
            (0.020, -0.063, 1.490), (0.040, -0.063, 1.490),
            (0.040, -0.063, 1.510), (0.020, -0.063, 1.510),
            (0.000, -0.095, 1.490),
        ]
        face_f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': face_f},
            eye_materials=[{'object': 'Eye.L', 'material': 'Mat_Eye', 'has_image_texture': True}],
        )
        codes = {f['code'] for f in rep['findings']}
        self.assertNotIn('eye_excessive_recess', codes)
        self.assertNotIn('eye_narrow_sclera_coverage', codes)
        self.assertGreaterEqual(rep['eyes']['Eye.L']['sclera_span_deg'], 170.0)

    def test_eye_audit_flags_narrow_sclera_cap(self):
        # 46-degree horizontal span (+/- 23 deg) should be flagged as too narrow for +/-20 deg gaze.
        eye_v, eye_f = self._spherical_cap_mesh(center=(0.03, -0.05, 1.50), radius=0.012, half_angle_deg=23.0)
        rep = TOOLS.audit_eye_meshes_data({'Eye.L': {'vertices': eye_v, 'faces': eye_f}})
        codes = {f['code'] for f in rep['eye_issues']}
        self.assertIn('eye_narrow_sclera_coverage', codes)
        self.assertLess(rep['eyes']['Eye.L']['sclera_span_deg'], 70.0)

    def test_eye_audit_flags_floating_eyelash_lid_gap_and_missing_eye_texture(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        face_v = [
            (0.016, -0.063, 1.486), (0.044, -0.063, 1.486),
            (0.044, -0.063, 1.514), (0.016, -0.063, 1.514),
            (0.020, -0.063, 1.490), (0.040, -0.063, 1.490),
            (0.040, -0.063, 1.510), (0.020, -0.063, 1.510),
        ]
        face_f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        # Eyelash floating 5mm in front of the eyelid rim (-0.068 vs -0.063).
        lash_v = [
            (0.022, -0.068, 1.508), (0.038, -0.068, 1.508),
            (0.038, -0.0685, 1.510), (0.022, -0.0685, 1.510),
        ]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={'Eyelash': {'vertices': lash_v, 'faces': [(0, 1, 2, 3)]}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': face_f},
            eye_materials=[{'object': 'Eye.L', 'material': 'Mat_ProceduralEye', 'has_image_texture': False}],
        )
        self.assertIn('eyelash_lid_gap', {f['code'] for f in rep['eyelash_issues']})
        self.assertGreater(rep['eyelashes']['Eyelash']['lid_gap_root_p40_mm'], 3.0)
        self.assertGreater(rep['eyelashes']['Eyelash']['lid_gap_p90_mm'], 3.0)
        self.assertIn('eye_missing_image_texture', {f['code'] for f in rep['material_and_layer_issues']})

    def test_eye_audit_root_p40_allows_curled_lash_tips_without_false_positive(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        face_v = [
            (0.016, -0.063, 1.486), (0.044, -0.063, 1.486),
            (0.044, -0.063, 1.514), (0.016, -0.063, 1.514),
            (0.020, -0.063, 1.490), (0.040, -0.063, 1.490),
            (0.040, -0.063, 1.510), (0.030, -0.063, 1.510), (0.020, -0.063, 1.510),
        ]
        face_f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 8, 6), (3, 0, 4, 8)]
        # Root row sits within ~0.5mm of lid rim (-0.0635); long curled wing tips extend 6mm forward (-0.069).
        lash_v = [
            (0.020, -0.0635, 1.510), (0.030, -0.0635, 1.510), (0.040, -0.0635, 1.510),
            (0.020, -0.0690, 1.512), (0.030, -0.0690, 1.512), (0.040, -0.0690, 1.512),
        ]
        lash_f = [(0, 1, 4, 3), (1, 2, 5, 4)]
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eyelash_meshes={'Eyelash': {'vertices': lash_v, 'faces': lash_f}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': face_f},
        )
        self.assertNotIn('eyelash_lid_gap', {f['code'] for f in rep['eyelash_issues']})
        self.assertLessEqual(rep['eyelashes']['Eyelash']['lid_gap_root_p40_mm'], 3.0)
        self.assertGreater(rep['eyelashes']['Eyelash']['lid_gap_p90_mm'], 3.0)

    def test_eye_audit_front_p20_recess_catches_recess_despite_inner_socket_wall(self):
        # Eyeball frontmost at y=-0.058, lid rim at y=-0.063 (5mm recess), plus many deep inner socket vertices at y=-0.052.
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.046, 1.50), radius=0.012)
        rim_v = [
            (0.020, -0.063, 1.490), (0.030, -0.063, 1.490), (0.040, -0.063, 1.490),
            (0.040, -0.063, 1.510), (0.030, -0.063, 1.510), (0.020, -0.063, 1.510),
        ]
        inner_wall_v = [
            (0.020 + 0.002 * i, -0.052, 1.492 + 0.002 * j)
            for i in range(4) for j in range(4)
        ]
        face_v = rim_v + inner_wall_v
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            face_mesh={'name': 'Face', 'vertices': face_v, 'faces': []},
        )
        self.assertIn('eye_excessive_recess', {f['code'] for f in rep['eye_issues']})
        self.assertGreater(rep['eyes']['Eye.L']['recess_mm'], 3.5)

    def test_eye_audit_flags_tiny_dummy_eye_image_texture(self):
        eye_v, eye_f = self._uv_sphere_mesh(center=(0.03, -0.05, 1.50), radius=0.012)
        rep = TOOLS.audit_eye_meshes_data(
            {'Eye.L': {'vertices': eye_v, 'faces': eye_f}},
            eye_materials=[{
                'object': 'Eye.L', 'material': 'Mat_TinyEye',
                'has_image_texture': True, 'image_size': [16, 16],
            }],
        )
        issues = [f for f in rep['material_and_layer_issues'] if f['code'] == 'eye_missing_image_texture']
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].get('reason'), 'tiny_image_texture')

    def test_neck_audit_separates_non_neck_islands_from_findings(self):
        # Main torso quad from z=0.0..1.4, plus a small button island at z=0.60 (outside neck band 1.25..1.45).
        verts = [
            (-0.2, 0.0, 0.0), (0.2, 0.0, 0.0), (0.2, 0.0, 1.4), (-0.2, 0.0, 1.4),
            (-0.1, 0.0, 0.0), (0.1, 0.0, 0.0), (0.1, 0.0, 1.4), (-0.1, 0.0, 1.4),
            # Small non-neck button island at z=0.60
            (0.0, -0.05, 0.60), (0.005, -0.05, 0.60), (0.005, -0.05, 0.605), (0.0, -0.05, 0.605),
        ]
        faces = [(0, 4, 7, 3), (4, 5, 6, 7), (5, 1, 2, 6), (8, 9, 10, 11)]
        rep = TOOLS.audit_neck_meshes_data(
            {'Body': {'vertices': verts, 'faces': faces}},
            z_min=1.25, z_max=1.45,
        )
        self.assertEqual(rep['mechanical']['floating_island_count'], 0)
        self.assertEqual(rep['mechanical']['non_neck_island_count'], 1)
        self.assertEqual(len(rep['non_neck_islands']), 1)
        self.assertFalse(rep['non_neck_islands'][0]['in_neck_band'])

    def test_poly_optimize_protects_japanese_part_names(self):
        infos = {
            '\u9854\u30e1\u30c3\u30b7\u30e5': {'triangles': 15000, 'has_shape_keys': False},
            '\u53f3\u624b': {'triangles': 5000, 'has_shape_keys': False},
            '\u4e0a\u307e\u3064\u6bdb': {'triangles': 2000, 'has_shape_keys': False},
            'Dress': {'triangles': 60000, 'has_shape_keys': False},
        }
        rep = TOOLS.plan_polygon_optimization(infos, target_tris=50000, min_ratio=0.35)
        self.assertEqual(rep['status'], 'plan_ready')
        for jp_name in ('\u9854\u30e1\u30c3\u30b7\u30e5', '\u53f3\u624b', '\u4e0a\u307e\u3064\u6bdb'):
            self.assertTrue(rep['meshes'][jp_name]['protected'])
            self.assertEqual(rep['meshes'][jp_name]['ratio'], 1.0)
        self.assertFalse(rep['meshes']['Dress']['protected'])
        self.assertLess(rep['meshes']['Dress']['ratio'], 1.0)


if __name__ == '__main__':
    unittest.main()
