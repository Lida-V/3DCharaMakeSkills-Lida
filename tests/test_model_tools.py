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
            'Shoulder.R': {'matrix_local': self._mat_from_xz((math.cos(ang), 0.0, math.sin(ang)), (0.0, 0.18, -0.98))},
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


if __name__ == '__main__':
    unittest.main()
