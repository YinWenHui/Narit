import sys, numpy as np, pandas as pd, sqlite3, struct
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use('Agg')
import tmkit as tk, pipeline_kit as pk, gnc_kit as gk
from scipy import stats
print('=== Q1 binned spectrum fit')
centers=np.arange(2100,2280,6.0)
rng=np.random.default_rng(7); true=lambda x: 900*np.exp(-0.5*((x-2186)/24)**2)+15
counts=rng.poisson(true(centers))
print(list(zip(centers.astype(int),counts))[:5],'...')
for m in ('gauss','gauss_bg'):
    try:
        r=tk.fit_peak(centers,counts,model=m); print(m,{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items() if k in('mu','fwhm','resolution_pct','chi2_red','aic')})
    except Exception as e: print(m,'ERR',repr(e))
print('=== Q2 packet hex decode')
p1=pk.build_packet(0x101,41,struct.pack('>IhHH',1000,2350,28010,812)); p2=pk.build_packet(0x101,43,struct.pack('>IhHH',1001,2351,28005,815))
hexs=(p1+p2).hex(); print(hexs)
for pkt in pk.split_stream(bytes.fromhex(hexs)):
    print(pkt if not isinstance(pkt,(bytes,bytearray)) else pk.parse_header(pkt))
print('=== Q3 quaternion pointing error')
qa=np.array([0.9239,0,0,0.3827]); qb=np.array([0.9063,0,0.0,0.4226])
print('err deg',round(gk.q_angle_between(qa,qb),3),'eulerA',np.round(gk.q_to_euler_zyx(qa),2),'eulerB',np.round(gk.q_to_euler_zyx(qb),2))
print('=== Q4 lunar orbit 100 km data per orbit 50 kbps, contact 40%')
T=gk.period(gk.R_M+100,gk.MU_M); print('T min',round(T/60,2),'orbits/day',round(86400/T,2),'MB/orbit gen 50kbps',round(50e3*T/8/1e6,2))
print('=== Q5 FFT period of HK')
t=np.arange(0,6*3600,10.0); s=20+3*np.sin(2*np.pi*t/7650)+rng.normal(0,.3,t.size)
try:
    f,P=tk.psd(s-s.mean(),1/10); i=np.argmax(P[1:])+1; print('psd peak period s',round(1/f[i],1))
except Exception as e: print('psd ERR',repr(e))
from scipy.signal import periodogram
f,P=periodogram(s-s.mean(),fs=0.1); i=np.argmax(P[1:])+1; print('periodogram peak period s',round(1/f[i],1),'(resolution limited)')
print('=== Q6 Poisson significance bg 2/s, 15 counts in 3 s')
mu=6; p=stats.poisson.sf(14,mu); print('p',p,'sigma',round(stats.norm.isf(p),2),'Li-Ma-ish simple (n-b)/sqrt(b)',round((15-6)/np.sqrt(6),2))
print('=== Q7 ROC / threshold for FAR')
y=np.r_[np.zeros(1000),np.ones(30)]; sc=np.r_[rng.normal(0,1,1000),rng.normal(3,1,30)]
from sklearn.metrics import roc_auc_score,roc_curve
print('AUC',round(roc_auc_score(y,sc),3)); fpr,tpr,th=roc_curve(y,sc); ok=fpr<=0.001; print('thr for FPR<=0.1%',round(th[ok][-1],3),'TPR',round(tpr[ok][-1],3))
print('=== Q8 SQL gaps-and-islands consecutive OOL runs')
db=sqlite3.connect(':memory:'); db.execute('create table hk(t int, temp real)')
vals=[20,21,31,32,33,22,21,35,36,20]; db.executemany('insert into hk values(?,?)',list(enumerate(vals)))
q='''with f as (select t,temp,(temp>30) ool from hk),
g as (select t,temp,ool, t - row_number() over (partition by ool order by t) grp from f)
select min(t) start_t,max(t) end_t,count(*) n,max(temp) peak from g where ool=1 group by grp having count(*)>=2 order by start_t'''
print(db.execute(q).fetchall())
q2='''select t,temp,avg(temp) over (order by t rows between 2 preceding and current row) ma3,
temp-lag(temp) over (order by t) dtemp from hk'''
print(db.execute(q2).fetchall()[:4])
print('=== Q9 temperature-gain drift correction')
T_=np.linspace(-10,30,40); peak=2186*(1-0.0012*(T_-20))+rng.normal(0,2,40)
b,a=np.polyfit(T_,peak,1); print('slope ADC/°C',round(b,3),'coef %/°C',round(100*b/(a+20*b),4)); corr=peak*(a+20*b)/(a+b*T_); print('std before',round(peak.std(),2),'after',round(corr.std(),2))
print('=== fixed helpers')
print(tk.dominant_period(s, dt=10))
print(tk.poisson_significance(15, 2, 3))
for r in pk.decode_hex(hexs[:-2] + '00'): print(r)
