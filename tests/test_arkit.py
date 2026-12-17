# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/lida-avatar-workflow/scripts"))
from lida_arkit import CHANNELS, audit_channels, gaze_delta, gaze_sweep


class TestArkit(unittest.TestCase):
    def test_split_meshes(self):
        self.assertEqual(len(set(CHANNELS)), 52)
        keys = dict.fromkeys(CHANNELS, np.eye(3))
        keys["jawOpen"] = np.zeros((3, 3))
        keys["helper"] = keys.pop("tongueOut")
        self.assertEqual(audit_channels({"a": keys, "b": {"eyeBlinkLeft": np.eye(3)}}),
                         dict(count=50, static=["jawOpen"], missing=["tongueOut"]))
        self.assertEqual(audit_channels({"a": keys, "b": {"jawOpen": np.eye(3),
                                                         "tongueOut": np.eye(3)}})["count"], 52)

    def test_chord_midpoint(self):
        p = np.array([2., 3., 4.])
        iris = np.eye(3) * 1.01
        sclera = np.eye(3)
        angle = np.radians(24)
        c, s = np.cos(angle), np.sin(angle)
        d = iris @ ([[c, s, 0], [-s, c, 0], [0, 0, 1]]) - iris
        follow = gaze_delta(iris + p, d, sclera + p, p)
        self.assertLess(np.linalg.norm((iris + d / 2)[0]), 1.)
        for t in (0, .25, .5, .75, 1):
            self.assertGreater(np.linalg.norm((iris + t * d)[0]),
                               np.linalg.norm((sclera + t * follow)[0]))

    def test_reject_invalid(self):
        a = np.eye(3)
        for x, d in [(a, -2*a), (a, a), (a, a*0), (a, a*np.nan), (a[:2], a[:2])]:
            with self.assertRaises(ValueError):
                gaze_delta(x, d, a, np.zeros(3))

    def test_sweep(self):
        poses = list(gaze_sweep())
        self.assertEqual(len(poses), 20)
        self.assertEqual(poses[2][2], {"eyeLookOutLeft": .5, "eyeLookInRight": .5})
        self.assertTrue(all(set(weights) <= set(CHANNELS) for _, _, weights in poses))
