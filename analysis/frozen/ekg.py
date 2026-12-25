"""Model usia EKG Lima 2021 dan praproses. Satuan masukan mV (sama dengan CODE hdf5)."""
import os, sys, json, glob, numpy as np, torch
from scipy.signal import resample_poly
AK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AK + '/ekst/repo')
from resnet import ResNet1d
SAD = ['I', 'II', 'III', 'AVR', 'AVL', 'AVF', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6']
torch.set_num_threads(4)
def model():
    d = os.path.dirname(glob.glob(AK + '/ekst/model/**/config.json', recursive=True)[0]); k = json.load(open(d + '/config.json'))
    m = ResNet1d((12, k['seq_length']), list(zip(k['net_filter_size'], k['net_seq_lengh'])), 1, k['kernel_size'], k['dropout_rate'])
    from numpy.core import multiarray as _ma
    torch.serialization.add_safe_globals([(_ma.scalar, 'numpy.core.multiarray.scalar'), np.dtype, type(np.dtype('f8')), type(np.dtype('f4')), type(np.dtype('i8'))])
    m.load_state_dict(torch.load(d + '/model.pth', map_location='cpu', weights_only=True)['model']); return m.eval()
_OV = {}
def usia(m, x, bs=32):
    """x: (N,4096,12). OpenVINO GPU bila tersedia (f32), kalau tidak torch CPU."""
    n = len(x); k = -n % bs
    if os.environ.get('EKG_TORCH') != '1':
        import openvino as ov
        if 'c' not in _OV:
            g = ov.convert_model(m, example_input=torch.zeros(bs, 12, 4096), input=[bs, 12, 4096]); c = ov.Core(); _OV['c'] = c.compile_model(g, 'GPU' if 'GPU' in c.available_devices else 'CPU', {'INFERENCE_PRECISION_HINT': 'f32'})
        z = np.concatenate([x, np.zeros((k, 4096, 12), np.float32)]).astype(np.float32)
        return np.concatenate([_OV['c'](np.ascontiguousarray(z[i:i + bs].transpose(0, 2, 1)))[0][:, 0] for i in range(0, len(z), bs)])[:n]
    with torch.no_grad(): return np.concatenate([m(torch.from_numpy(np.ascontiguousarray(x[i:i + bs], dtype=np.float32)).transpose(1, 2)).numpy()[:, 0] for i in range(0, n, bs)])
def siap(sig, fs=500):
    """(5000,12) mV 500 Hz urutan SAD -> (4096,12) atau None bila tidak layak"""
    n = np.isnan(sig)
    if sig.shape != (5000, 12) or n.any(1).mean() > .01: return None
    s = np.where(n, 0, sig)
    if (s.std(0) < 1e-6).any(): return None
    y = resample_poly(s, 4, 5, axis=0); o = np.zeros((4096, 12), np.float32); o[48:4048] = y; return o
def jendela(x):
    """(4096,12) berisi 4000 sampel di 48:4048 -> 7 detik pertama dan terakhir, masing-masing di 648:3448"""
    a = np.zeros_like(x); b = np.zeros_like(x); a[648:3448] = x[48:2848]; b[648:3448] = x[1248:4048]; return a, b
