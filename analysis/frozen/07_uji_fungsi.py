"""Uji silang: Cox & C-index sendiri vs lifelines; ICC vs ANOVA; persistensi vs hitung langsung."""
import importlib.util,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
sp=importlib.util.spec_from_file_location('m','skrip/01_internal.py');I=importlib.util.module_from_spec(sp);sp.loader.exec_module(I)
from lifelines import CoxPHFitter; from lifelines.utils import concordance_index
s=pd.read_csv('hasil/kohort_code.csv');a,b=s.gap>8,s.gap_2>8;D=pd.DataFrame(dict(satu=a^b,dua=a&b,u=(s.age-50)/10,u2=((s.age-50)/10)**2,m=s.m,t=s.t,e=s.e)).astype(float)
X=D[['satu','dua','u','u2','m']].values;be,V,ll=I.cox(s.t.values,s.e.values,X);f=CoxPHFitter().fit(D,'t','e')
print('beta selisih maks',abs(be-f.params_.values).max(),'SE selisih',abs(np.sqrt(np.diag(V))-f.standard_errors_.values).max(),'HR',np.exp(be[:2]))
print('C',I.cindex(s.t.values,s.e.values,X@be),concordance_index(s.t,-(X@be),s.e))
p=pd.read_csv('hasil/pasangan_code.csv');x=p[['gap1','gap2']].values;n=len(x);msb=2*((x.mean(1)-x.mean())**2).sum()/(n-1);msw=((x-x.mean(1,keepdims=True))**2).sum()/n;print('ICC',(msb-msw)/(msb+msw),I.rel(x[:,0],x[:,1])['icc'])
t=(x>8);print('tetap',(t[t[:,0],1].sum()+t[t[:,1],0].sum())/t.sum(),I.lab(x[:,0],x[:,1])['tetap'])
f2=f.check_assumptions if False else None
from lifelines.statistics import proportional_hazard_test as ph;print(ph(f,D,time_transform='rank').summary[['test_statistic','p']].round(3).to_string())
