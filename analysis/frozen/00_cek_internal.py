import pandas as pd,numpy as np
c=pd.read_csv('../data/code15_exams.csv');print(len(c),c.patient_id.nunique(),'dup exam',c.exam_id.duplicated().sum(),'<18',(c.age<18).sum())
c['gap']=c.nn_predicted_age-c.age
f=c[c.death.notna()];print('fu/pasien',f.groupby('patient_id').size().value_counts().to_dict(),'pasien tanpa fu',c.patient_id.nunique()-f.patient_id.nunique(),'timey0',(f.timey<=0).sum())
print('jumlah EKG',c.groupby('patient_id').size().value_counts().sort_index().head(12).to_dict())
print('usia/sex tak konsisten',(c.groupby('patient_id').is_male.nunique()>1).sum())
# duplikat prediksi identik pada pasien sama
print('pred identik dlm pasien',c.duplicated(['patient_id','nn_predicted_age']).sum(),'pred identik + usia sama',c.duplicated(['patient_id','nn_predicted_age','age']).sum(),'pred identik antar pasien',c.drop_duplicates(['patient_id','nn_predicted_age']).duplicated('nn_predicted_age').sum())
# urutan exam_id vs usia
m=c.merge(f[['patient_id','exam_id','age','timey','death']],on='patient_id',suffixes=('','0'));o=m[m.exam_id!=m.exam_id0];o=o.assign(d=o.age-o.age0)
print('selisih usia thd EKG pertama',o.d.describe().round(2).to_dict(),(o.d<0).sum(),'exam_id urut utk d>=1',(o[o.d>=2].exam_id>o[o.d>=2].exam_id0).mean())
for D,L in((0,1),(1,2),(1,1)):
    q=o[(o.d>=0)&(o.d<=D)&(o.age0>=18)&(o.timey0>L)].drop_duplicates('patient_id');print('selisih<=',D,'landmark',L,'n',len(q),'mati',(q.death0.astype(str)=='True').sum())
    # tanda bias: kematian sebelum landmark
q=o[(o.d==1)&(o.age0>=18)].drop_duplicates('patient_id');print('timey<1 pada d=1:',(q.timey0<1).mean(),' d=0:',(o[o.d==0].drop_duplicates('patient_id').timey0<1).mean())
