"""Eksternal, sesuai protokol. 03_eksternal.py pilih|unduh|prediksi  (bisa dilanjutkan). Hanya jalan bila BEKU.txt memuat hash internal."""
import sys, os, io, time, urllib.request as U, numpy as np, pandas as pd, wfdb
from concurrent.futures import ThreadPoolExecutor
AK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); assert 'beku_internal.json' in open(AK + '/BEKU.txt').read()
E = AK + '/ekst'; SP = 'https://physionet-open.s3.amazonaws.com/ptb-xl/1.0.3/'; SM = 'https://physionet.org/files/mimic-iv-ecg/1.0/'
def get(u):
    for k in range(6):
        try: return U.urlopen(U.Request(u, headers={'User-Agent': 'Mozilla/5.0 (research download)'}), timeout=60).read()
        except Exception as e: err = e; time.sleep(1 + 3 * k)
    raise err
def alir(u, o, k=1 << 19, n=10):
    """unduh potongan 512 KB, streaming, bisa dilanjutkan"""
    if os.path.exists(o): return
    d = o + '.b'; os.makedirs(d, exist_ok=True); r = U.urlopen(U.Request(u, headers={'User-Agent': 'Mozilla/5.0', 'Range': 'bytes=0-0'}), timeout=60); z = int(r.headers['Content-Range'].split('/')[1]); N = -(-z // k)
    def f(i):
        p = f'{d}/{i}'; L = min(k, z - i * k); t = 0
        while (a := os.path.getsize(p) if os.path.exists(p) else 0) < L:
            try:
                r = U.urlopen(U.Request(u, headers={'User-Agent': 'Mozilla/5.0', 'Range': f'bytes={i * k + a}-{i * k + L - 1}'}), timeout=45); assert r.status == 206
                with open(p, 'ab') as w:
                    while x := r.read(8192): w.write(x)
            except Exception as e: t += 1; time.sleep(min(60, 5 * t))
    with ThreadPoolExecutor(n) as x: list(x.map(f, range(N)))
    open(o + '.t', 'wb').write(b''.join(open(f'{d}/{i}', 'rb').read() for i in range(N))); assert os.path.getsize(o + '.t') == z; os.replace(o + '.t', o)
def pilih_ptbxl():
    alir(SP + 'ptbxl_database.csv', E + '/ptbxl/db.csv')
    d = pd.read_csv(E + '/ptbxl/db.csv', parse_dates=['recording_date']).sort_values(['patient_id', 'recording_date', 'ecg_id']); n = [len(d), d.patient_id.nunique()]
    d = d[(d.age >= 18) & (d.age <= 89)]; n += [len(d), d.patient_id.nunique()]; g = d.groupby('patient_id'); d['b'] = g.ecg_id.shift(-1); d['jeda'] = (g.recording_date.shift(-1) - d.recording_date).dt.total_seconds() / 86400
    k = d.dropna(subset=['b']); print('PTB-XL', n, 'pasien >=2', k.patient_id.nunique())
    k = k.sample(frac=1, random_state=0).sort_values('jeda', kind='stable').drop_duplicates('patient_id'); a = d.set_index('ecg_id'); b = a.loc[k.b.astype(int)]
    o = pd.DataFrame(dict(pid=k.patient_id.values, jeda=k.jeda.values, r1=k.filename_hr.values, r2=b.filename_hr.values, age1=k.age.values, age2=b.age.values, sex=k.sex.values, scp1=k.scp_codes.values, scp2=b.scp_codes.values, alat1=k.device.values, alat2=b.device.values, bising=(k[['static_noise', 'burst_noise', 'baseline_drift', 'electrodes_problems']].notna().any(axis=1).values | b[['static_noise', 'burst_noise', 'baseline_drift', 'electrodes_problems']].notna().any(axis=1).values)))
    o.to_csv(E + '/ptbxl/pasangan.csv', index=False); print('pasangan', len(o), '<=30 hari', (o.jeda <= 30).sum(), '<=90', (o.jeda <= 90).sum())
def pilih_mimic():
    os.makedirs(E + '/mimic', exist_ok=True); alir(SM + 'record_list.csv', E + '/mimic/rl.csv')
    m = pd.read_csv(E + '/mimic/rl.csv', parse_dates=['ecg_time']).sort_values(['subject_id', 'ecg_time', 'study_id']); g = m.groupby('subject_id'); m['r2'] = g.path.shift(-1); m['jeda'] = (g.ecg_time.shift(-1) - m.ecg_time).dt.total_seconds() / 86400
    print('MIMIC', len(m), m.subject_id.nunique()); m = m.dropna(subset=['r2']).sample(frac=1, random_state=0); pakai = set(); out = []
    for nm, lo, hi in (('<=1 jam', -1, 1 / 24), ('1-24 jam', 1 / 24, 1), ('1-7 hari', 1, 7), ('8-30 hari', 7, 30), ('31-365 hari', 30, 365)):
        q = m[(m.jeda > lo) & (m.jeda <= hi) & ~m.subject_id.isin(pakai)].drop_duplicates('subject_id'); print(nm, 'tersedia', len(q)); q = q.head(300); pakai |= set(q.subject_id); out.append(q.assign(strata=nm))
    o = pd.concat(out).rename(columns={'path': 'r1', 'subject_id': 'pid'})[['pid', 'strata', 'jeda', 'r1', 'r2']]; o.to_csv(E + '/mimic/pasangan.csv', index=False)
def unduh(s):
    J = []
    for s, b in ((s, dict(ptbxl=SP, mimic=SM)[s]),):
        p = pd.read_csv(f'{E}/{s}/pasangan.csv'); J += [(b + r + x, f'{E}/{s}/raw/' + r.replace('/', '_') + x) for r in set(p.r1) | set(p.r2) for x in ('.hea', '.dat')]
    os.makedirs(f'{E}/{s}/raw', exist_ok=True); J = [j for j in J if not os.path.exists(j[1])]; print('sisa', len(J), flush=True); t = time.time()
    def f(j):
        x = get(j[0]); open(j[1] + '.tmp', 'wb').write(x); os.replace(j[1] + '.tmp', j[1])
    A = [j for j in J if 's3.' in j[0]]; B = [j for j in J if 's3.' not in j[0]]
    with ThreadPoolExecutor(16) as a, ThreadPoolExecutor(12) as b:
        F = [a.submit(f, j) for j in A] + [b.submit(f, j) for j in B]
        for i, x in enumerate(F):
            x.result()
            if i % 1000 == 0: print(i, round(time.time() - t), flush=True)
    print('selesai', round(time.time() - t))
def prediksi(s):
    from ekg import SAD, model, usia, siap, jendela
    import hashlib; M = model()
    for s in (s,):
        p = pd.read_csv(f'{E}/{s}/pasangan.csv'); L = sorted(set(p.r1) | set(p.r2)); f = f'{AK}/hasil/prediksi_{s}.csv'; H = pd.read_csv(f).values.tolist() if os.path.exists(f) else []; ada = {h[0] for h in H}; L = [r for r in L if r not in ada]
        def baca(r):
            b = r.split('/')[-1]; os.makedirs(f'{E}/{s}/nama', exist_ok=True)
            for q in ('.hea', '.dat'):
                if not os.path.exists(f'{E}/{s}/nama/{b}{q}'): os.link(f'{E}/{s}/raw/' + r.replace('/', '_') + q, f'{E}/{s}/nama/{b}{q}')
            x, h = wfdb.rdsamp(f'{E}/{s}/nama/{b}'); nm = [q.upper() for q in h['sig_name']]; assert h['fs'] == 500 and set(h['units']) == {'mV'}, h
            x = x[:, [nm.index(q) for q in SAD]]; return r, siap(x), hashlib.md5(np.nan_to_num(x).astype('f4').tobytes()).hexdigest()
        for i in range(0, len(L), 64):
            z = [baca(r) for r in L[i:i + 64]]; H += [[r, np.nan, np.nan, np.nan, np.nan, h] for r, x, h in z if x is None]; z = [q for q in z if q[1] is not None]
            X = np.stack([q[1] for q in z]); a, b = zip(*[jendela(q) for q in X]); v = [usia(M, X), usia(M, 2 * X), usia(M, np.stack(a)), usia(M, np.stack(b))]
            H += [[z[k][0]] + [float(q[k]) for q in v] + [z[k][2]] for k in range(len(z))]
            if i % 640 == 0: pd.DataFrame(H, columns=['r', 'u', 'u2x', 'ua', 'ub', 'md5']).to_csv(f, index=False); print(s, i, len(L), flush=True)
        pd.DataFrame(H, columns=['r', 'u', 'u2x', 'ua', 'ub', 'md5']).to_csv(f, index=False)
{'pilih': {'ptbxl': pilih_ptbxl, 'mimic': pilih_mimic}.get, 'unduh': lambda s: lambda: unduh(s), 'prediksi': lambda s: lambda: prediksi(s)}[sys.argv[1]](sys.argv[2])()
