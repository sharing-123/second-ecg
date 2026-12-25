"""Post hoc (AMANDEMEN A4): HR menurut periode karena uji PH dua-EKG p=0,018."""
import importlib.util,numpy as np,pandas as pd,json
sp=importlib.util.spec_from_file_location('m','skrip/01_internal.py');I=importlib.util.module_from_spec(sp);sp.loader.exec_module(I)
s=pd.read_csv('hasil/kohort_code.csv');R={'ph_p_dua':0.018}
for nm,lo,hi in(('0-1',0,1),('1-3',1,3),('>3',3,99)):
    q=s[s.t>lo].copy();q['e']=q.e*(q.t<=hi);q['t']=q.t.clip(upper=hi)-lo;R[nm]=I.label_hr(q)
    print(nm,{k:R[nm][k] for k in('n','mati','mati_satu','mati_dua')},*[k+' %.2f (%.2f-%.2f)'%(R[nm][k]['hr'],R[nm][k]['lo'],R[nm][k]['hi']) for k in('satu','dua','dua_vs_satu')])
json.dump(R,open('hasil/posthoc.json','w'),indent=1)
