"""Analisis internal CODE-15% sesuai PROTOKOL.md. Keluaran: hasil/internal.json, beku_internal.json"""
import os
os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
import pandas as pd, numpy as np, json, sys, time
from concurrent.futures import ProcessPoolExecutor
AK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DX = ['1dAVb', 'RBBB', 'LBBB', 'SB', 'ST', 'AF']
def cox(t, e, X, it=25):
    """Cox Breslow, Newton. Kembalikan beta, kovarians, loglik."""
    o = np.argsort(-t, kind='stable'); t, e, X = t[o], e[o].astype(bool), np.asarray(X, float)[o]
    mu = X.mean(0); X = X - mu; p = X.shape[1]; b = np.zeros(p)
    akhir = np.searchsorted(-t, -t[e], side='right') - 1; Xe = X[e].sum(0)
    XX = (X[:, :, None] * X[:, None, :]).reshape(len(X), -1)
    for _ in range(it):
        w = np.exp(X @ b); s0 = np.cumsum(w)[akhir]; s1 = np.cumsum(w[:, None] * X, 0)[akhir] / s0[:, None]
        s2 = (np.cumsum(w[:, None] * XX, 0)[akhir] / s0[:, None]).sum(0).reshape(p, p)
        g = Xe - s1.sum(0); H = s2 - s1.T @ s1; d = np.linalg.solve(H, g); b = b + d
        if np.abs(d).max() < 1e-8: break
    return b, np.linalg.inv(H), float((X[e] @ b).sum() - np.log(s0).sum())
def cindex(t, e, r):
    k = n = 0.
    for i in np.where(e)[0]:
        a = r[t > t[i]]; k += (a < r[i]).sum() + .5 * (a == r[i]).sum(); n += len(a)
    return k / n
def hr(b, V, L):
    L = np.asarray(L, float); m = L @ b; s = np.sqrt(L @ V @ L); from scipy.stats import norm
    return dict(hr=float(np.exp(m)), lo=float(np.exp(m - 1.96 * s)), hi=float(np.exp(m + 1.96 * s)), p=float(2 * norm.sf(abs(m / s))))
def rel(a, b):
    """statistik keterulangan satu arah dari dua vektor"""
    d = a - b; m = (a + b) / 2; msw = (d ** 2).sum() / 2 / len(d); msb = 2 * m.var(ddof=1)
    return dict(n=len(d), icc=(msb - msw) / (msb + msw), sem=msw ** .5, rc=1.96 * 2 ** .5 * msw ** .5, medabs=float(np.median(np.abs(d))), lebih8=float((np.abs(d) > 8).mean()), bias=float(d.mean()))
def boot(f, *v, B=2000, seed=0):
    rng = np.random.default_rng(seed); n = len(v[0]); o = [f(*[x[i] for x in v]) for i in (rng.integers(0, n, n) for _ in range(B))]
    return {k: [float(q) for q in np.nanquantile([x[k] for x in o], [.025, .975])] for k in o[0]}
def relci(a, b, B=2000):
    a, b = np.asarray(a, float), np.asarray(b, float); r = rel(a, b); c = boot(rel, a, b, B=B); return {k: (r[k] if k == 'n' else [float(r[k])] + c[k]) for k in r}
def lab(a, b, T=8):
    x, y = a > T, b > T; k = x.sum() + y.sum()  # simetris: urutan rekaman tidak bermakna
    return dict(prev=float(k / 2 / len(a)), tetap=float(2 * (x & y).sum() / k), beda=float((x != y).mean()), kappa=float((lambda po, p: (po - (p*p+(1-p)**2)) / (1 - (p*p+(1-p)**2)))((x == y).mean(), k/2/len(a))))
def labci(a, b, T=8, B=2000):
    a, b = np.asarray(a, float), np.asarray(b, float); r = lab(a, b, T); c = boot(lambda u, v: lab(u, v, T), a, b, B=B); return {k: [r[k]] + c[k] for k in r}
def muat(dup=False):
    c = pd.read_csv(f'{AK}/../data/code15_exams.csv'); n0 = len(c); c = c[c.age >= 18]
    c['fu'] = c.death.notna(); c = c.sort_values('fu', ascending=False, kind='stable')
    if not dup: c = c.drop_duplicates(['patient_id', 'nn_predicted_age'])
    c['gap'] = c.nn_predicted_age - c.age; s = c.sample(frac=1, random_state=0).drop_duplicates('patient_id')
    k = np.polyfit(s.age, s.nn_predicted_age, 1); c['adj'] = c.nn_predicted_age - np.polyval(k, c.age); return c, k
def pasang(c, seed=0):
    s = c.sample(frac=1, random_state=seed); g = s.groupby(['patient_id', 'age']); s['k'] = g.cumcount(); s = s[g.exam_id.transform('size') > 1]
    p = s[s.k == 0].merge(s[s.k == 1], on=['patient_id', 'age'], suffixes=('1', '2')); return p.sample(frac=1, random_state=seed).drop_duplicates('patient_id')
def kohort(c, D=0, L=1, seed=0):
    f = c[c.fu & (c.timey > 0)]; o = c[~c.fu].merge(f[['patient_id', 'age']], on='patient_id', suffixes=('', '0')); o = o[(o.age - o.age0).between(0, D)].sample(frac=1, random_state=seed).drop_duplicates('patient_id')
    s = f.merge(o[['patient_id', 'gap', 'adj', 'normal_ecg'] + DX], on='patient_id', suffixes=('', '_2')); s = s[s.timey > L].copy()
    s['t'] = s.timey - L; s['e'] = (s.death.astype(str) == 'True').astype(int); s['m'] = s.is_male.astype(int); return s
def dasar(s): a = (s.age - 50) / 10; return [a, a ** 2] + ([s.m] if s.m.nunique() > 1 else [])
def label_hr(s, T=8, v='gap', extra=()):
    a, b = s[v] > T, s[v + '_2'] > T; X = np.column_stack([a ^ b, a & b] + dasar(s) + list(extra)).astype(float); b_, V, _ = cox(s.t.values, s.e.values, X); z = np.zeros(len(b_)); u = np.eye(len(b_))
    return dict(n=len(s), mati=int(s.e.sum()), n_satu=int((a ^ b).sum()), n_dua=int((a & b).sum()), mati_satu=int(s.e[a ^ b].sum()), mati_dua=int(s.e[a & b].sum()), satu=hr(b_, V, u[0]), dua=hr(b_, V, u[1]), dua_vs_satu=hr(b_, V, u[1] - u[0]))
def lam(s):
    Z = np.column_stack([np.ones(len(s))] + dasar(s)); r = [s[v].values - Z @ np.linalg.lstsq(Z, s[v].values, rcond=None)[0] for v in ('gap', 'gap_2')]; return rel(*r)['icc']
def dilusi(s):
    D = np.column_stack(dasar(s)).astype(float); t, e = s.t.values, s.e.values; g1, g2 = s.gap.values / 10, s.gap_2.values / 10; r = {}; l = lam(s)
    b1 = cox(t, e, np.column_stack([g1, D]))[0]; bm = cox(t, e, np.column_stack([(g1 + g2) / 2, D]))[0]; b0 = cox(t, e, D)[0]
    c0, c1, cm = cindex(t, e, D @ b0), cindex(t, e, np.column_stack([g1, D]) @ b1), cindex(t, e, np.column_stack([(g1 + g2) / 2, D]) @ bm)
    return dict(lam=l, hr1=np.exp(b1[0]), hrm=np.exp(bm[0]), hr_kor=np.exp(b1[0] / l), hrm_ramal=np.exp(b1[0] / l * 2 * l / (1 + l)), c0=c0, c1=c1, cm=cm, d1=c1 - c0, dm=cm - c1)
def _rl(x): a, b, B = x; return dict(rel=relci(a, b, B), label=labci(a, b, 8, B))
_S = None
def _init(s): global _S; _S = s
def _b(seed): return dilusi(_S.iloc[np.random.default_rng(seed).integers(0, len(_S), len(_S))])
def main():
    R = {}; c, k = muat(); cd, _ = muat(True); p = pasang(c); s = kohort(c); G = {x: p[x].values for x in ('gap1', 'gap2', 'adj1', 'adj2')}
    R['alur'] = dict(ekg=345779, ekg18=len(cd), duplikat=len(cd) - len(c), ekg_final=len(c), pasien=int(c.patient_id.nunique()), pasien_multi=int((c.groupby('patient_id').size() > 1).sum()), pasangan=len(p), koef=list(map(float, k)), sd_adj=float(c.adj.std()), r_gap_usia=float(np.corrcoef(c.gap, c.age)[0, 1]), mae=float(c.gap.abs().mean()))
    N = lambda q: ~q[[d + x for d in ['1dAVb', 'RBBB', 'LBBB', 'AF'] for x in '12']].any(axis=1)
    sub = {'duplikat dimasukkan': pasang(cd), 'dua-duanya normal': p[p.normal_ecg1 & p.normal_ecg2], 'tanpa AF/BBB/AVB1': p[N(p)], '18-39': p[p.age < 40], '40-59': p[p.age.between(40, 59)], '60-79': p[p.age.between(60, 79)], '80+': p[p.age >= 80], 'laki': p[p.is_male1], 'perempuan': p[~p.is_male1], 'seed 1': pasang(c, 1)}
    kj = [(p.gap1.values, p.gap2.values, 2000), (p.adj1.values, p.adj2.values, 2000)] + [(q.gap1.values, q.gap2.values, 500) for q in sub.values()]
    with ProcessPoolExecutor(3) as ex: h = list(ex.map(_rl, kj))
    R['rel'], R['label'], R['rel_adj'] = h[0]['rel'], h[0]['label'], h[1]['rel']; R['sub_rel'] = dict(zip(sub, h[2:]))
    sd = R['alur']['sd_adj']; R['ambang'] = {'5': labci(p.gap1, p.gap2, 5, 500), '10': labci(p.gap1, p.gap2, 10, 500), 'adj>8': labci(p.adj1, p.adj2, 8, 500), 'adj>1SD': labci(p.adj1, p.adj2, sd, 500)}
    print('rel selesai', time.process_time(), flush=True); R['utama'] = label_hr(s); w = ~(s[[d for d in ['1dAVb','RBBB','LBBB','AF']] + [d + '_2' for d in ['1dAVb','RBBB','LBBB','AF']]].any(axis=1))
    s2 = kohort(c, 1, 2); sp = kohort(c, 1, 1)
    R['sens_hr'] = {'landmark 2 th (selisih 0-1)': label_hr(s2), 'landmark 2 th (usia sama)': label_hr(kohort(c, 0, 2)), 'definisi pilot (berisiko bias)': label_hr(sp), 'ambang 5': label_hr(s, 5), 'ambang 10': label_hr(s, 10), 'adj>8': label_hr(s, 8, 'adj'), 'adj>1SD': label_hr(s, sd, 'adj'), 'penyesuaian diagnosis EKG': label_hr(s, extra=[s[d] | s[d + '_2'] for d in DX]), 'tanpa AF/BBB/AVB1': label_hr(s[w]), 'dua-duanya normal': label_hr(s[s.normal_ecg & s.normal_ecg_2]), '<60 th': label_hr(s[s.age < 60]), '>=60 th': label_hr(s[s.age >= 60]), 'laki': label_hr(s[s.m == 1]), 'perempuan': label_hr(s[s.m == 0]), 'pasangan seed 1': label_hr(kohort(c, 0, 1, 1)), 'pasangan seed 2': label_hr(kohort(c, 0, 1, 2)), 'duplikat dimasukkan': label_hr(kohort(cd))}
    q = s[s.gap > 8]; X = np.column_stack([q.gap_2 > 8, q.gap / 10] + dasar(q)).astype(float); b, V, _ = cox(q.t.values, q.e.values, X); u = np.eye(5); R['S2'] = dict(n=len(q), mati=int(q.e.sum()), n_tetap=int((q.gap_2 > 8).sum()), label2=hr(b, V, u[0]), gap1_per10=hr(b, V, u[1]))
    X = np.column_stack([s.gap / 10, s.gap_2 / 10] + dasar(s)).astype(float); b, V, l2 = cox(s.t.values, s.e.values, X); l1 = cox(s.t.values, s.e.values, X[:, [0, 2, 3, 4]])[2]; from scipy.stats import chi2
    R['S2_kontinu'] = dict(gap1=hr(b, V, u[0]), gap2=hr(b, V, u[1]), lr=2 * (l2 - l1), p=float(chi2.sf(2 * (l2 - l1), 1)))
    print('hr selesai', time.process_time(), flush=True); R['S45'] = {a: [float(v)] for a, v in dilusi(s).items()}
    with ProcessPoolExecutor(3, initializer=_init, initargs=(s,)) as ex: B = pd.DataFrame(list(ex.map(_b, range(500), chunksize=10)))
    for a in B: R['S45'][a] += [float(x) for x in B[a].quantile([.025, .975])]
    print('bootstrap selesai', flush=True)
    # S3 zona abu-abu: kedua arah pasangan dipakai agar tidak bergantung urutan
    import statsmodels.api as sm; from scipy.optimize import brentq
    g = np.r_[p.gap1, p.gap2]; y = np.r_[p.gap2, p.gap1] > 8; m = sm.Logit(y.astype(float), sm.add_constant(g)).fit(disp=0); a_, b_ = map(float, m.params); z = [(np.log(q / (1 - q)) - a_) / b_ for q in (.2, .5, .8)]
    bins = [-99, -8, 0, 4, 8, 12, 16, 20, 25, 199]; bi = pd.cut(g, bins); R['S3'] = dict(a=a_, b=b_, z20=z[0], z50=z[1], z80=z[2], tabel=[dict(bin=str(i), n=int(len(v)), obs=float(v.mean())) for i, v in pd.Series(y).groupby(bi, observed=True)], zona_n=float(((g > z[0]) & (g < z[2])).mean()), zona_pos=float(((g > 8) & (g < z[2])).sum() / (g > 8).sum()))
    # S6
    r = R['rel_adj']['icc'][0]; r0 = R['rel']['icc'][0]; sb = lambda r, k: k * r / (1 + (k - 1) * r); R['S6'] = dict(gap={k: sb(r0, k) for k in range(1, 11)}, adj={k: sb(r, k) for k in range(1, 11)}, n80=int(np.ceil(.8 * (1 - r0) / r0 / .2)), n90=int(np.ceil(.9 * (1 - r0) / r0 / .1)), n80_adj=int(np.ceil(.8 * (1 - r) / r / .2)), n90_adj=int(np.ceil(.9 * (1 - r) / r / .1)))
    x = c.sample(frac=1, random_state=0); x['k'] = x.groupby(['patient_id', 'age']).cumcount(); x = x[x.k < 4].pivot_table(index=['patient_id', 'age'], columns='k', values='gap').dropna(); x = x[~x.index.get_level_values(0).duplicated()].values; R['S6']['cek4'] = dict(satu=relci(x[:, 0], x[:, 1]), rerata2=relci(x[:, :2].mean(1), x[:, 2:].mean(1)), label1=labci(x[:, 0], x[:, 1]), label2=labci(x[:, :2].mean(1), x[:, 2:].mean(1))); R['S6']['cek4']['ramal2'] = sb(R['S6']['cek4']['satu']['icc'][0], 2)
    # S9 seleksi
    n = c.groupby('patient_id').size(); f = c[c.fu & (c.timey > 0)].copy(); f['n'] = f.patient_id.map(n); f['e'] = f.death.astype(str) == 'True'; R['S9'] = {a: dict(n=len(v), usia=float(v.age.mean()), usia_sd=float(v.age.std()), laki=float(v.is_male.mean()), gap=float(v.gap.mean()), gap_sd=float(v.gap.std()), adj=float(v.adj.mean()), tua=float((v.gap > 8).mean()), normal=float(v.normal_ecg.mean()), AF=float(v.AF.mean()), mati=int(v.e.sum()), laju=float(v.e.sum() / v.timey.sum() * 1000), fu=float(v.timey.median())) for a, v in (('satu', f[f.n == 1]), ('multi', f[f.n > 1]), ('kohort', f[f.patient_id.isin(s.patient_id)]))}
    a, b2 = s.gap > 8, s.gap_2 > 8; R['tab1'] = {nm: dict(n=int(w.sum()), usia=float(s.age[w].mean()), usia_sd=float(s.age[w].std()), laki=float(s.m[w].mean()), gap1=float(s.gap[w].mean()), gap2=float(s.gap_2[w].mean()), AF=float(s.AF[w].mean()), BBB=float((s.RBBB | s.LBBB)[w].mean()), normal=float(s.normal_ecg[w].mean()), mati=int(s.e[w].sum()), laju=float(s.e[w].sum() / s.t[w].sum() * 1000), fu=float(s.t[w].median())) for nm, w in (('tidak', ~a & ~b2), ('satu', a ^ b2), ('dua', a & b2), ('semua', a | ~a))}
    # S10 aturan
    zn = (s.gap > 8) & (s.gap < z[2]); A = {'satu EKG': (a, 0 * a), 'ulangi semua positif': (a & b2, a), 'ulangi zona abu-abu': ((a & ~zn) | (zn & b2), zn), 'ulangi zona abu-abu dua sisi': (np.where((s.gap > z[0]) & (s.gap < z[2]), b2, a).astype(bool), (s.gap > z[0]) & (s.gap < z[2])), 'rerata dua EKG': ((s.gap + s.gap_2) / 2 > 8, a | True)}; R['S10'] = {}
    for nm, (l, ul) in A.items():
        l = np.asarray(l); b, V, ll = cox(s.t.values, s.e.values, np.column_stack([l] + dasar(s)).astype(float)); R['S10'][nm] = dict(positif=float(l.mean()), ulang=float(np.mean(ul)), hr=hr(b, V, np.eye(4)[0]), ll=ll, mati_pos=int(s.e[l].sum()))
    json.dump(R, open(f'{AK}/hasil/internal.json', 'w'), indent=1, default=float); json.dump(dict(koef=R['alur']['koef'], a=a_, b=b_, z20=z[0], z50=z[1], z80=z[2], sd_adj=sd), open(f'{AK}/hasil/beku_internal.json', 'w'), indent=1)
    p[['gap1', 'gap2', 'age']].to_csv(f'{AK}/hasil/pasangan_code.csv', index=False); s[['t', 'e', 'age', 'm', 'gap', 'gap_2']].to_csv(f'{AK}/hasil/kohort_code.csv', index=False)
if __name__ == '__main__': main()
