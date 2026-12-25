"""Reproduksi nn_predicted_age di CODE part11 + galat dalam-rekaman (S7) + satuan sinyal."""
import json, h5py, numpy as np, pandas as pd
from ekg import *
f = h5py.File(AK + '/ekst/code15/part11.h5', 'r'); N = 5800; T = f['tracings']; ids = f['exam_id'][:N]
c = pd.read_csv(AK + '/../data/code15_exams.csv').set_index('exam_id'); m = model(); rng = np.random.default_rng(0); P = []; W = []; amp = []
idx = np.sort(rng.choice(N, 2400, replace=False)); d = c.loc[ids[idx]]
for i in range(0, len(idx), 64):
    j = idx[i:i + 64]; x = np.stack([T[k] for k in j]); P.append(usia(m, x))
    z = (np.abs(x[:, 100:560]).sum((1, 2)) > 0) & (np.abs(x[:, 48:52]).sum((1, 2)) > 0)  # 10 detik penuh
    if z.any():
        a, b = zip(*[jendela(q) for q in x[z]]); W.append(np.c_[j[z], usia(m, np.stack(a)), usia(m, np.stack(b)), P[-1][z]])
    s = x[:, :, 1]; amp.append(np.quantile(np.abs(s - np.median(s, 1, keepdims=True)), .995, axis=1))
P = np.concatenate(P); e = np.abs(P - d.nn_predicted_age.values); W = np.concatenate(W); u = c.loc[ids[W[:, 0].astype(int)]].age.values; ok = u >= 18; W = W[ok]
dl = W[:, 1] - W[:, 2]; g = [W[:, 1] - u[ok], W[:, 2] - u[ok]]; bs = [np.sqrt((dl[rng.integers(0, len(dl), len(dl))] ** 2).mean() / 2) for _ in range(2000)]
R = dict(n=len(P), selisih_maks=float(e.max()), selisih_median=float(np.median(e)), n_jauh=int((e > .01).sum()), jendela=dict(n=len(dl), sem=float(np.sqrt((dl ** 2).mean() / 2)), ci=[float(q) for q in np.quantile(bs, [.025, .975])], tetap=float(2 * ((g[0] > 8) & (g[1] > 8)).sum() / ((g[0] > 8).sum() + (g[1] > 8).sum())), bias_vs_10d=float((W[:, 1] - W[:, 3]).mean())), amplitudo_II_q995_median=float(np.median(np.concatenate(amp))))
json.dump(R, open(AK + '/hasil/verifikasi_model.json', 'w'), indent=1); print(R)
