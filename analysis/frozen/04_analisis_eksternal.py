"""Analisis eksternal satu kali sesuai PROTOKOL.md -> hasil/eksternal.json"""
import importlib.util, json, os, numpy as np, pandas as pd, statsmodels.api as sm
from sklearn.metrics import roc_auc_score
AK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sp = importlib.util.spec_from_file_location('m', AK + '/skrip/01_internal.py'); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
Z = json.load(open(AK + '/hasil/beku_internal.json')); R = {}
def ambil(s):
    p = pd.read_csv(f'{AK}/ekst/{s}/pasangan.csv'); u = pd.read_csv(f'{AK}/hasil/prediksi_{s}.csv').drop_duplicates('r').set_index('r'); n = len(p)
    for i in '12':
        for v in ('u', 'u2x', 'ua', 'ub', 'md5'): p[v + i] = u[v].reindex(p['r' + i]).values
    sama = p.md51 == p.md52; rusak = p.u1.isna() | p.u2.isna(); q = p[~sama & ~rusak].copy(); return q, dict(awal=n, identik=int(sama.sum()), rusak=int((rusak & ~sama).sum()), akhir=len(q))
def dalam(q):
    d = (q.ua1 - q.ub1).values; rng = np.random.default_rng(0); return [float(np.sqrt((d ** 2).mean() / 2))] + [float(x) for x in np.quantile([np.sqrt((d[rng.integers(0, len(d), len(d))] ** 2).mean() / 2) for _ in range(2000)], [.025, .975])]
p, R['alur_ptbxl'] = ambil('ptbxl'); m, R['alur_mimic'] = ambil('mimic')
for i in '12': p['gap' + i] = p['u' + i] - p['age' + i]; p['adj' + i] = p['u' + i] - np.polyval(Z['koef'], p['age' + i]); p['gx' + i] = p['u2x' + i] - p['age' + i]
q = p[p.jeda <= 30]; batas = 30
if len(q) < 100: q = p[p.jeda <= 90]; batas = 90
g = np.r_[q.gap1, q.gap2]; y = np.r_[q.gap2, q.gap1] > 8; L = lambda k: np.quantile(k, [.025, .975]).tolist()
R['ptbxl'] = dict(batas=batas, usia=float(q.age1.mean()), usia_sd=float(q.age1.std()), laki=float((q.sex == 0).mean()), jeda_median=float(q.jeda.median()), jeda_iqr=q.jeda.quantile([.25, .75]).tolist(), mae=float(np.abs(g).mean()), bias=float(g.mean()), r=float(np.corrcoef(np.r_[q.u1, q.u2], np.r_[q.age1, q.age2])[0, 1]), rel=I.relci(q.gap1, q.gap2), rel_adj=I.relci(q.adj1, q.adj2), label=I.labci(q.gap1, q.gap2), dalam=dalam(p))
def kal(g, y):
    lp = Z['a'] + Z['b'] * g; P = 1 / (1 + np.exp(-lp)); f = lambda X, o=None: sm.GLM(y.astype(float), X, family=sm.families.Binomial(), offset=o).fit().params
    return dict(slope=float(f(sm.add_constant(lp))[1]), citl=float(f(np.ones((len(y), 1)), lp)[0]), auc=roc_auc_score(y, P), brier=float(((P - y) ** 2).mean()), ramal=float(P.mean()), amati=float(y.mean()))
k = kal(g, y); rng = np.random.default_rng(0); n = len(q); B = pd.DataFrame([kal(np.r_[q.gap1.values[i], q.gap2.values[i]], np.r_[q.gap2.values[i], q.gap1.values[i]] > 8) for i in (rng.integers(0, n, n) for _ in range(500))]); R['S3_ptbxl'] = {a: [float(k[a])] + L(B[a]) for a in k}
bins = [-99, 0, 8, 16, Z['z80'], 199]; ph = 1 / (1 + np.exp(-Z['a'] - Z['b'] * g)); bi = pd.cut(g, bins); R['S3_ptbxl']['tabel'] = [dict(bin=str(b), n=int((bi == b).sum()), amati=float(y[bi == b].mean()), ramal=float(ph[bi == b].mean())) for b in bi.categories if (bi == b).sum()]
R['ptbxl_jeda'] = {nm: I.relci(x.gap1, x.gap2, 1000) for nm, lo, hi in (('<=1 hari', -1, 1), ('1-7 hari', 1, 7), ('8-30 hari', 7, 30), ('31-365 hari', 30, 365), ('>365 hari', 365, 1e9)) if len(x := p[(p.jeda > lo) & (p.jeda <= hi)]) >= 20}
norm = q.scp1.str.contains('NORM') & q.scp2.str.contains('NORM')
R['ptbxl_sens'] = {a: dict(rel=I.relci(x.iloc[:, 0], x.iloc[:, 1], 1000), label=I.labci(x.iloc[:, 0], x.iloc[:, 1], 8, 1000)) for a, x in {'amplitudo x2': q[['gx1', 'gx2']], 'tanpa catatan derau': q[~q.bising][['gap1', 'gap2']], 'dua-duanya NORM': q[norm][['gap1', 'gap2']], 'alat sama': q[q.alat1 == q.alat2][['gap1', 'gap2']]}.items() if len(x) >= 20}
S = ['<=1 jam', '1-24 jam', '1-7 hari', '8-30 hari', '31-365 hari']; h = m[m.strata.isin(S[:2])]
F = lambda x, a='u1', b='u2', B=1000: {k: v for k, v in I.relci(x[a], x[b], B).items() if k != 'icc'}  # ICC usia prediksi menyertakan ragam usia, tidak setara ICC gap
R['mimic'] = dict(utama=F(h, B=2000), utama_x2=F(h, 'u2x1', 'u2x2'), strata={s: dict(F(m[m.strata == s]), jeda_median=float(m.jeda[m.strata == s].median())) for s in S}, dalam=dalam(m), sd_prediksi=float(np.r_[m.u1, m.u2].std()))
R['U1'] = dict(ptbxl_bawah=R['ptbxl']['rel']['rc'][1], mimic_bawah=R['mimic']['utama']['rc'][1]); R['U1']['berhasil'] = bool(min(R['U1'].values()) > 8)
json.dump(R, open(AK + '/hasil/eksternal.json', 'w'), indent=1, default=float); p.drop(columns=['scp1', 'scp2']).to_csv(AK + '/hasil/pasangan_ptbxl.csv', index=False); m.to_csv(AK + '/hasil/pasangan_mimic.csv', index=False)
