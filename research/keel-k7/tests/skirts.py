"""How far any part of a leg stands outside the skirt over it: the guests' own packs, bent as the card bends them."""
import numpy as np
def read(path):
    d = open(path, "rb").read(); h = np.frombuffer(d, "<u4", 16); nm, nv = int(h[3]), int(h[4]); q = 64 + nv * 96; P, U, M = [], [], []
    for i in range(nm):
        a = np.frombuffer(d, "<u4", 4, q + i * 48); v = np.frombuffer(d, "<i4", int(a[0]) * 6, int(a[2])).reshape(-1, 6); P.append(v[:, :3] / 40.); u = v[:, 4].astype(np.uint32); U.append(np.stack([u & 65535, u >> 16], 1)); M.append(v[:, 5].astype(np.uint32) >> 24)
    return np.concatenate(P), np.concatenate(U).astype(int), np.concatenate(M).astype(int)
def bend(p, u, pose):
    B = np.array(pose[:156], float).reshape(13, 3, 4); B[:, :, :3] /= 16384; w = (u[:, 1] / 65535.)[:, None, None]
    T = B[np.minimum(u[:, 0] & 15, 12)] * (1 - w) + B[np.minimum((u[:, 0] >> 8) & 15, 12)] * w
    return np.einsum("nij,nj->ni", T[:, :, :3], p) + T[:, :, 3]
def hips(pose):
    B = np.array(pose[:12], float).reshape(3, 4); R = B[:, :3] / 16384; return np.linalg.inv(R), B[:, 3]
def worst(body, skirt, pose, pose2, hem):
    """Largest distance, mm, by which bare skin or lining shows outside the cloth between the waist and the hem."""
    p, u, m = body; a = u[:, 0] & 15; b = (u[:, 0] >> 8) & 15; leg = np.isin(a, (7, 8, 10, 11)) & np.isin(b, (7, 8, 10, 11)); L = bend(p[leg], u[leg], pose); S = bend(skirt[0], skirt[1], pose2); R, t = hips(pose); L = (L - t) @ R.T; S = (S - t) @ R.T
    c = np.array([4., 0, 0]); az = lambda q: np.arctan2(q[:, 2], q[:, 0] - 4); rad = lambda q: np.hypot(q[:, 0] - 4, q[:, 2]); n = 52; k = lambda q: (np.floor((az(q) + np.pi) / (2 * np.pi) * n).astype(int)) % n; bad = 0.
    ks, kl, rs, rl = k(S), k(L), rad(S), rad(L)
    for i in range(n):
        s = ks == i; l = (kl == i) & (L[:, 1] < 930); ys = S[s, 1]
        if not s.any() or not l.any(): continue
        order = np.argsort(ys); yy = ys[order]; rr = rs[s][order]; bins = np.arange(yy[0], yy[-1] + 25, 25); top = np.array([rr[(yy >= y - 14) & (yy <= y + 26)].max(initial=0) for y in bins]); y = L[l, 1]; use = y > yy[0] + 18
        if use.any(): lim = np.interp(y[use], bins[top > 0], top[top > 0]); bad = max(bad, float((rl[l][use] - lim).max()))
    return bad
