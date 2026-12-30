"""Pose authoring: two-bone IK in model space, so clips are written as hand/foot/blade targets."""
import math
import numpy as np
from lib import v3, unit
from mathutils import Quaternion, Vector, Matrix


def rot(ax, deg):
    return Quaternion({'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[ax], math.radians(deg))


def euler(pitch=0, yaw=0, roll=0):
    """pitch + leans forward, yaw + turns left, roll + tips to the right."""
    return rot('z', yaw) @ rot('y', pitch) @ rot('x', roll)


def step(a, reach, duty):
    """One foot of a gait at angle a: (how far ahead, how high 0..1, sole pitch). While it is down the foot moves back at
    exactly the ground's speed, so a cycle covers 2 * reach / duty and nothing skates."""
    u = (a / (2 * math.pi)) % 1
    if u < duty:
        t = u / duty
        return reach * (1 - 2 * t), 0.0, 26 * max(0, t - .62) / .38 - 12 * max(0, .14 - t) / .14
    t = (u - duty) / (1 - duty)
    e = t * t * (3 - 2 * t)
    return reach * (2 * e - 1), math.sin(math.pi * t) ** 1.15, 26 + 26 * math.sin(math.pi * min(1, t * 1.5)) - 38 * e


def strides(reach, duty):
    """Marks a loop with the ground its cycle covers; the game turns the legs by distance walked."""
    def tag(f):
        f.stride = round(2 * reach / duty, 4)
        return f
    return tag


def frame_quat(a0, b0, a1, b1):
    """Rotation taking direction a0 to a1, with b0 kept as close as possible to b1."""
    def basis(a, b):
        a = unit(a)
        b = unit(np.asarray(b) - a * np.dot(b, a))
        return Matrix(np.column_stack([a, b, np.cross(a, b)]).tolist())
    return (basis(a1, b1) @ basis(a0, b0).transposed()).to_quaternion()


class Solver:
    def __init__(self, bones):
        self.par = {k: v[0] for k, v in bones.items()}
        self.head = {k: Vector(v[1]) for k, v in bones.items()}
        self.order = list(bones)

    def solve(self, local, offset=(0, 0, 0), arms={}, legs={}, feet_yaw={}):
        """local: bone -> quaternion relative to its parent's motion.
        arms: side -> dict(hand=pos, pole=dir, q=world hand rotation). legs: side -> dict(foot=pos, pole=dir, q=...)"""
        out = {b: local.get(b, Quaternion()) for b in self.order}
        D, X = {}, {}
        def fk(b):
            p = self.par[b]
            if p is None:
                D[b] = out[b].copy()
                X[b] = self.head[b] + Vector(offset)
            else:
                D[b] = D[p] @ out[b]
                X[b] = X[p] + D[p] @ (self.head[b] - self.head[p])
        def two_bone(a, b, c, target, pole, q):
            p = self.par[a]
            A = X[p] + D[p] @ (self.head[a] - self.head[p])
            u0, l0 = self.head[b] - self.head[a], self.head[c] - self.head[b]
            la, lb = u0.length, l0.length
            t = Vector(target) - A
            d = max(abs(la - lb) + .01, min(la + lb - .002, t.length))
            td = t.normalized()
            cosA = (la * la + d * d - lb * lb) / (2 * la * d)
            ang = math.acos(max(-1, min(1, cosA)))
            pole = Vector(pole)
            n = (pole - td * pole.dot(td)).normalized()
            knee = A + td * (la * math.cos(ang)) + n * (la * math.sin(ang))
            end = A + td * d
            # rest pole = the direction this joint naturally bends toward
            rp = self.restpole[a[:5]]
            Da = frame_quat(u0, rp, knee - A, n)
            Db = frame_quat(l0, rp, end - knee, n)
            D[a], X[a] = Da, A
            D[b], X[b] = Db, knee
            out[a] = D[p].inverted() @ Da
            out[b] = Da.inverted() @ Db
            if q is not None:
                D[c] = q
                out[c] = Db.inverted() @ q
            else:
                D[c] = Db @ out[c]
            X[c] = end
        done = set()
        ik = {}
        for s, d in arms.items():
            ik['uparm.' + s] = ('forearm.' + s, 'hand.' + s, d['hand'], d.get('pole', (-1, .5 if s == 'L' else -.5, -.6)), d.get('q'))
        for s, d in legs.items():
            ik['thigh.' + s] = ('shin.' + s, 'foot.' + s, d['foot'], d.get('pole', (1, .12 if s == 'L' else -.12, 0)), d.get('q'))
        for b in self.order:
            if b in done:
                continue
            if b in ik:
                j, e, tgt, pole, q = ik[b]
                two_bone(b, j, e, tgt, pole, q)
                done |= {b, j, e}
            else:
                fk(b)
        self.X, self.D = X, D
        return out

    restpole = {'uparm': np.array([-1., 0, 0]), 'thigh': np.array([1., 0, 0])}
