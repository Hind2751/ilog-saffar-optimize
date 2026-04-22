"""
i-LOG Supply Chain Simulator — Streamlit App (v3)
Équipe SAFFAR | Univers 2 | KEDGE / UM6P
Corrections : suppression contraintes stockage central + export + MP
              deux modes objectif : profit pur / profit + taux de service
"""
import streamlit as st
import pulp, numpy as np, copy, warnings, time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from dataclasses import dataclass, field
from typing import Dict
warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="i-LOG · SAFFAR Planner",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600&family=JetBrains+Mono:wght@400;600&display=swap');
html,body,[class*="css"]{font-family:'Space Grotesk',sans-serif;}
.stApp{background:#0d1117;}
section[data-testid="stSidebar"]{background:#0d1117;border-right:1px solid #21262d;}
.block-container{padding:1.5rem 2rem;}

.kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:24px;}
.kpi{background:#161b22;border:1px solid #21262d;border-radius:10px;padding:16px 20px;}
.kpi-label{font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:#6e7681;margin-bottom:6px;}
.kpi-val{font-family:'JetBrains Mono',monospace;font-size:26px;font-weight:600;color:#e6edf3;}
.kpi-sub{font-size:11px;margin-top:4px;}
.green{color:#3fb950;} .red{color:#f85149;} .blue{color:#58a6ff;} .amber{color:#d29922;}

.section-title{font-size:13px;font-weight:600;letter-spacing:1px;text-transform:uppercase;
  color:#6e7681;border-bottom:1px solid #21262d;padding-bottom:8px;margin:20px 0 12px;}

.pill{display:inline-block;padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;}
.pill-green{background:#0d4429;color:#3fb950;}
.pill-red{background:#490c0c;color:#f85149;}
.pill-blue{background:#0c2a4a;color:#58a6ff;}
.pill-amber{background:#3a2800;color:#d29922;}

.mode-badge{background:#1f2937;border:1px solid #374151;border-radius:8px;
  padding:10px 16px;margin-bottom:16px;font-size:13px;color:#9ca3af;}
.mode-badge b{color:#f9fafb;}

.stButton>button{background:#238636;color:#fff;border:none;border-radius:8px;
  padding:12px 0;font-size:14px;font-weight:600;width:100%;letter-spacing:.3px;
  transition:all .15s;}
.stButton>button:hover{background:#2ea043;transform:translateY(-1px);}

div[data-testid="stDataFrame"]{border:1px solid #21262d;border-radius:8px;}
</style>
""", unsafe_allow_html=True)

# ─── PARAMÈTRES ───────────────────────────────────────────────────────────────
MP  = ['Biotex','Linotex','Seatex']
MK  = ['Saffar','Polis','Albali','Izar','Zibal']
EXP = ['Polis','Albali','Izar','Zibal']
BOM = {'Biotex':12,'Linotex':4,'Seatex':8}
LEAD_MP_L = {'Biotex':2,'Linotex':4,'Seatex':1}
LEAD_MP_A = {'Biotex':0,'Linotex':1,'Seatex':0}
COST_MP_L = {'Biotex':.20,'Linotex':.30,'Seatex':.15}
COST_MP_A = {'Biotex':.30,'Linotex':1.0,'Seatex':.25}
LEAD_PF_L = {'Saffar':0,'Polis':1,'Albali':2,'Izar':2,'Zibal':3}
LEAD_PF_A = {m:0 for m in MK}
COST_PF_L = {'Saffar':0,'Polis':5,'Albali':7,'Izar':7,'Zibal':9}
COST_PF_A = {'Saffar':0,'Polis':8,'Albali':12,'Izar':12,'Zibal':15}
CAP_N=3370; CAP_M=1500; MAINT={7,8}; C_FIX=100.; C_VAR=.20
CAP_MP0=50000; LOC_CAP_MP=4000; LOC_FIX_MP=50.; LOC_VAR_MP=.40
WH_FIX_MP=.02; WH_VAR_MP=.02; WH_MAN_MP=.06; SPOT_MP=.80
CAP_PF0=2500; CAP_EXP=500; LOC_CAP_PF=50; LOC_FIX_PF=150.; LOC_VAR_PF=2.
WH_FIX_PF=.40; WH_VAR_PF=.50; WH_MAN_PF=2.; SPOT_PF=5.; PRICE=30.; T_MAX=10
PEN_PF={'Saffar':6,'Polis':10,'Albali':15,'Izar':15,'Zibal':25}
PEN_MP=COST_MP_L
INIT_MP={'Biotex':67200,'Linotex':22400,'Seatex':32000}
INIT_PF={'Saffar':2000,'Polis':800,'Albali':1120,'Izar':1120,'Zibal':1120}

DEMAND_REEL = {
    0:{'Saffar':400,'Polis':400,'Albali':400,'Izar':400,'Zibal':400},
    1:{'Saffar':426,'Polis':387,'Albali':410,'Izar':388,'Zibal':392},
    2:{'Saffar':410,'Polis':425,'Albali':427,'Izar':424,'Zibal':431},
    3:{'Saffar':444,'Polis':416,'Albali':442,'Izar':411,'Zibal':429},
    4:{'Saffar':418,'Polis':457,'Albali':427,'Izar':452,'Zibal':444},
    5:{'Saffar':444,'Polis':484,'Albali':464,'Izar':479,'Zibal':480},
    6:{'Saffar':488,'Polis':474,'Albali':468,'Izar':485,'Zibal':466},
    7:{'Saffar':470,'Polis':513,'Albali':471,'Izar':518,'Zibal':498},
    8:{'Saffar':508,'Polis':464,'Albali':489,'Izar':466,'Zibal':470},
    9:{'Saffar':500,'Polis':490,'Albali':510,'Izar':500,'Zibal':500},
   10:{'Saffar':525,'Polis':515,'Albali':535,'Izar':525,'Zibal':525},
}
REEL = {
    1:(2000,1993,10,99.5,31196), 2:(2000,2043,74,96.5,11637),
    3:(2000,2068,74,96.5,-9741), 4:(2250,2198,0,100.,11467),
    5:(2250,2323,28,98.8,5091),  6:(3370,2294,87,96.3,18270),
    7:(1500,2470,0,100.,23452),  8:(1505,2358,39,98.4,9785),
    9:(2625,2391,7,99.7,15198),
}

# ─── MODÈLES ──────────────────────────────────────────────────────────────────
@dataclass
class State:
    t:int=0
    stk_mp:Dict=field(default_factory=lambda:{'Biotex':24000,'Linotex':8000,'Seatex':16000})
    stk_pf_central:float=2000.
    stk_pf:Dict=field(default_factory=lambda:{k:400 for k in EXP})
    pipe_mp:Dict=field(default_factory=lambda:{
        'Biotex':{1:24000,2:19200},'Linotex':{1:8000,2:6400},'Seatex':{1:16000}})
    pipe_pf:Dict=field(default_factory=lambda:{
        'Polis':{1:400},'Albali':{1:400,2:320},'Izar':{1:400,2:320},'Zibal':{1:400,2:320}})
    cap_mp:float=50000.; cap_pf:float=2500.
    def clone(self):return copy.deepcopy(self)

class Demand:
    def __init__(self,seed=42,observed=None):
        self.obs=observed or DEMAND_REEL
        self.rng=np.random.default_rng(seed)
        self.trend=self._est()
    def _est(self):
        ps=[p for p in self.obs if p>=1];tr={}
        for m in MK:
            v=[self.obs[p][m] for p in ps if m in self.obs.get(p,{})]
            tr[m]=max(1.,min((v[-1]/v[0])**(1/(len(v)-1)) if len(v)>=2 else 1.05,1.10))
        return tr
    def forecast(self,t,mkt):
        if t in self.obs and mkt in self.obs[t]:return float(self.obs[t][mkt])
        ps=[p for p in self.obs if p<t and mkt in self.obs.get(p,{})]
        if not ps:return 400.
        lp=max(ps);lv=self.obs[lp][mkt];n=t-lp
        proj=lv*(self.trend[mkt]**n)
        pv=self.forecast(t-1,mkt) if t>1 else lv
        return round(max(pv*.9,min(proj,pv*1.1)))

def sc_mp(u,cap):
    ex=max(0.,u-cap);lo=min(ex,LOC_CAP_MP);sp=max(0.,ex-LOC_CAP_MP)
    return (LOC_FIX_MP+LOC_VAR_MP*lo if lo>0 else 0.),SPOT_MP*sp,lo,sp
def sc_pf(u,cap):
    ex=max(0.,u-cap);lo=min(ex,LOC_CAP_PF);sp=max(0.,ex-LOC_CAP_PF)
    return (LOC_FIX_PF+LOC_VAR_PF*lo if lo>0 else 0.),SPOT_PF*sp,lo,sp

def solve_lp(state,t0,t_end,demand,svc_min,pdm_min,lam_svc,lam_pdm,n_teams=4):
    periods=list(range(t0,t_end+1))
    prob=pulp.LpProblem(f'ilog_{t0}',pulp.LpMaximize)
    prod ={t:pulp.LpVariable(f'p_{t}',0,CAP_M if t in MAINT else CAP_N) for t in periods}
    cmd_l={(m,t):pulp.LpVariable(f'cl_{m}_{t}',0) for m in MP for t in periods}
    cmd_a={(m,t):pulp.LpVariable(f'ca_{m}_{t}',0) for m in MP for t in periods}
    sl   ={(k,t):pulp.LpVariable(f'sl_{k}_{t}',0) for k in MK for t in periods}
    sa   ={(k,t):pulp.LpVariable(f'sa_{k}_{t}',0) for k in MK for t in periods}
    smp  ={(m,t):pulp.LpVariable(f'sm_{m}_{t}',0) for m in MP for t in periods}
    spfc ={t:pulp.LpVariable(f'sc_{t}',0) for t in periods}
    spf  ={(k,t):pulp.LpVariable(f'sf_{k}_{t}',0) for k in EXP for t in periods}
    sv   ={(k,t):pulp.LpVariable(f'sv_{k}_{t}',0) for k in MK for t in periods}
    ds   ={t:pulp.LpVariable(f'ds_{t}',0) for t in periods}
    dp   ={t:pulp.LpVariable(f'dp_{t}',0) for t in periods}
    # variables coût spot pour les entrepôts (pas de contrainte dure)
    cspot_mp={(m,t):pulp.LpVariable(f'csm_{m}_{t}',0) for m in MP for t in periods}
    cspot_pfc={t:pulp.LpVariable(f'cspc_{t}',0) for t in periods}
    cspot_pf ={(k,t):pulp.LpVariable(f'cspf_{k}_{t}',0) for k in EXP for t in periods}
    if t_end==T_MAX:
        skmp={m:pulp.LpVariable(f'skm_{m}',0) for m in MP}
        skpf={k:pulp.LpVariable(f'skp_{k}',0) for k in MK}

    def rml(m,t):
        ll=LEAD_MP_L[m];src=t-ll
        if ll==0:return cmd_l[m,t]
        return state.pipe_mp[m].get(t,0) if src<t0 else cmd_l[m,src]
    def rma_d(m,t):
        la=LEAD_MP_A[m]
        if la==0:return 0
        src=t-la
        if src<t0:return state.pipe_mp[m].get(t,0)
        return cmd_a[m,src] if src>=t0 else 0
    def rpl(k,t):
        ll=LEAD_PF_L[k];src=t-ll
        if ll==0:return sl[k,t]
        return state.pipe_pf.get(k,{}).get(t,0) if src<t0 else sl[k,src]
    def rpa(k,t):return sa[k,t] if LEAD_PF_A[k]==0 else 0
    def smp0(m,t):return state.stk_mp[m] if t==t0 else smp[m,t-1]
    def spfc0(t):return state.stk_pf_central if t==t0 else spfc[t-1]
    def spf0(k,t):return state.stk_pf.get(k,0) if t==t0 else spf[k,t-1]

    for t in periods:
        dem={k:demand.forecast(t,k) for k in MK};dtot=sum(dem.values())
        for m in MP:
            air0=cmd_a[m,t] if LEAD_MP_A[m]==0 else 0
            prob+=prod[t]*BOM[m]<=smp0(m,t)+air0
            recv=rml(m,t)+rma_d(m,t)
            prob+=smp[m,t]==smp0(m,t)+air0-prod[t]*BOM[m]+recv
            prob+=smp[m,t]>=0
            # CORRECTION : pas de contrainte dure sur le plafond MP
            # Le coût spot est intégré dans l'objectif via cspot_mp
            prob+=cspot_mp[m,t]>=SPOT_MP*(smp[m,t]-state.cap_mp-LOC_CAP_MP)
        ts=pulp.lpSum(sl[k,t]+sa[k,t] for k in MK)
        prob+=spfc[t]==spfc0(t)-ts+prod[t];prob+=spfc[t]>=0
        # CORRECTION : suppression contrainte plafond stockage central
        # prob += spfc[t] <= state.cap_pf + LOC_CAP_PF  ← SUPPRIMÉE
        prob+=cspot_pfc[t]>=SPOT_PF*(spfc[t]-state.cap_pf-LOC_CAP_PF)
        prob+=sv['Saffar',t]<=dem['Saffar']
        prob+=sv['Saffar',t]<=spfc0(t)-pulp.lpSum(sl[k,t]+sa[k,t] for k in MK if k!='Saffar')
        prob+=sv['Saffar',t]>=0;prob+=sl['Saffar',t]==sv['Saffar',t];prob+=sa['Saffar',t]==0
        for k in EXP:
            rv=rpl(k,t)+rpa(k,t)
            prob+=sv[k,t]<=dem[k];prob+=sv[k,t]<=spf0(k,t);prob+=sv[k,t]>=0
            prob+=spf[k,t]==spf0(k,t)-sv[k,t]+rv;prob+=spf[k,t]>=0
            # CORRECTION : suppression contrainte plafond stockage export
            # prob += spf[k,t] <= CAP_EXP + LOC_CAP_PF  ← SUPPRIMÉE
            prob+=cspot_pf[k,t]>=SPOT_PF*(spf[k,t]-CAP_EXP-LOC_CAP_PF)
        tsv=pulp.lpSum(sv[k,t] for k in MK)
        prob+=ds[t]>=svc_min*dtot-tsv;vt=dtot*n_teams
        prob+=dp[t]>=pdm_min*vt-tsv
    if t_end==T_MAX:
        for m in MP:prob+=skmp[m]>=INIT_MP[m]-smp[m,T_MAX]
        for k in MK:
            ref=spfc[T_MAX] if k=='Saffar' else spf.get((k,T_MAX),0)
            prob+=skpf[k]>=INIT_PF[k]-ref

    rev  =pulp.lpSum(sv[k,t]*PRICE for k in MK for t in periods)
    cpr  =pulp.lpSum(C_FIX+prod[t]*C_VAR for t in periods)
    cmp  =pulp.lpSum(cmd_l[m,t]*COST_MP_L[m]+cmd_a[m,t]*COST_MP_A[m] for m in MP for t in periods)
    cpf  =pulp.lpSum(sl[k,t]*COST_PF_L[k]+sa[k,t]*COST_PF_A[k] for k in MK for t in periods)
    cwh_mp=pulp.lpSum(
        state.cap_mp*WH_FIX_MP
        +pulp.lpSum(smp[m,t]*WH_VAR_MP for m in MP)
        +pulp.lpSum(prod[t]*BOM[m]*WH_MAN_MP for m in MP)
        +pulp.lpSum(cspot_mp[m,t] for m in MP)
        for t in periods)
    cwh_pf=pulp.lpSum(
        state.cap_pf*WH_FIX_PF+spfc[t]*WH_VAR_PF
        +cspot_pfc[t]
        +pulp.lpSum(spf[k,t]*WH_VAR_PF+cspot_pf[k,t] for k in EXP)
        +pulp.lpSum(sv[k,t]*WH_MAN_PF for k in MK)
        for t in periods)
    cend=0
    if t_end==T_MAX:
        cend=pulp.lpSum(skmp[m]*PEN_MP[m] for m in MP)+pulp.lpSum(skpf[k]*PEN_PF[k] for k in MK)
    pen=lam_svc*pulp.lpSum(ds[t] for t in periods)+lam_pdm*pulp.lpSum(dp[t] for t in periods)
    prob+=rev-cpr-cmp-cpf-cwh_mp-cwh_pf-cend-pen
    pulp.PULP_CBC_CMD(msg=0,timeLimit=60,gapRel=0.005).solve(prob)

    def v(x):return max(0.,pulp.value(x) or 0.)
    t=t0
    return {'period':t,'status':pulp.LpStatus[prob.status],'prod':round(v(prod[t])),
            'cmd_l':{m:round(v(cmd_l[m,t])) for m in MP},
            'cmd_a':{m:round(v(cmd_a[m,t])) for m in MP},
            'ship_l':{k:round(v(sl[k,t])) for k in MK},
            'ship_a':{k:round(v(sa[k,t])) for k in MK}}

def simulate_step(state,dec,dem_dict):
    s=state;t=dec['period']
    prod=dec['prod'];cmd_l=dec['cmd_l'];cmd_a=dec['cmd_a']
    ship_l=dec['ship_l'];ship_a=dec['ship_a']
    cap_u=CAP_M if t in MAINT else CAP_N
    for m in MP:
        if LEAD_MP_A[m]==0:s.stk_mp[m]+=cmd_a[m]
    max_p=min(cap_u,*(int(s.stk_mp[m]/BOM[m]) for m in MP))
    prod=min(prod,max_p);cons={m:prod*BOM[m] for m in MP}
    for m in MP:s.stk_mp[m]-=cons[m]
    for m in MP:
        ll=LEAD_MP_L[m];arr=t+ll if ll>0 else t+1
        s.pipe_mp[m][arr]=s.pipe_mp[m].get(arr,0)+cmd_l[m]
        la=LEAD_MP_A[m]
        if la>0:s.pipe_mp[m][t+la]=s.pipe_mp[m].get(t+la,0)+cmd_a[m]
    for m in MP:s.stk_mp[m]+=s.pipe_mp[m].pop(t,0)
    total_mp=sum(s.stk_mp[m] for m in MP)
    clmp,csmp,lomp,spmp=sc_mp(total_mp,s.cap_mp)
    cwh_mp=s.cap_mp*WH_FIX_MP+min(total_mp,s.cap_mp)*WH_VAR_MP+sum(cons.values())*WH_MAN_MP+clmp

    te=sum(ship_l[k]+ship_a[k] for k in EXP)
    if te>s.stk_pf_central and te>0:
        f=s.stk_pf_central/te
        ship_l={k:int(ship_l[k]*f) for k in MK};ship_a={k:int(ship_a[k]*f) for k in MK}
        te=sum(ship_l[k]+ship_a[k] for k in EXP)
    s.stk_pf_central-=te
    for k in EXP:
        ll=LEAD_PF_L[k];arr=t+ll if ll>0 else t+1
        s.pipe_pf.setdefault(k,{})[arr]=s.pipe_pf.get(k,{}).get(arr,0)+ship_l[k]
        if LEAD_PF_A[k]==0 and ship_a[k]>0:
            s.pipe_pf[k][t+1]=s.pipe_pf[k].get(t+1,0)+ship_a[k]
    saf_s=min(dem_dict['Saffar'],s.stk_pf_central)
    s.stk_pf_central-=saf_s;s.stk_pf_central+=prod
    clpfc,cspfc,lopfc,sppfc=sc_pf(s.stk_pf_central,s.cap_pf)
    cwh_pf=s.cap_pf*WH_FIX_PF+min(s.stk_pf_central,s.cap_pf)*WH_VAR_PF+clpfc

    sv_d={'Saffar':saf_s};lv_d={'Saffar':dem_dict['Saffar']-saf_s}
    stk_detail={}
    cwh_exp=0.;cspex=0.;lopex=0.;sppex=0.
    for k in EXP:
        s.stk_pf.setdefault(k,0.)
        sold=min(dem_dict[k],s.stk_pf[k]);s.stk_pf[k]-=sold
        sv_d[k]=sold;lv_d[k]=dem_dict[k]-sold
        recv=s.pipe_pf.get(k,{}).pop(t,0)
        s.stk_pf[k]+=recv
        cl,cs,lo,sp=sc_pf(s.stk_pf[k],CAP_EXP)
        cwh_exp+=min(s.stk_pf[k],CAP_EXP)*WH_VAR_PF+cl;cspex+=cs
        stk_detail[k]={'stock':round(s.stk_pf[k]),'location':round(lo),'spot':round(sp),
                       'transit_in':round(recv),'ship_out':round(ship_l[k]+ship_a[k])}
    # pipeline détail (transits futurs)
    pipe_detail={}
    for k in EXP:
        pipe_detail[k]={}
        for dt,qty in s.pipe_pf.get(k,{}).items():
            if qty>0:pipe_detail[k][dt]=round(qty)
    # MP pipeline
    mp_pipe_detail={}
    for m in MP:
        mp_pipe_detail[m]={}
        for dt,qty in s.pipe_mp.get(m,{}).items():
            if qty>0:mp_pipe_detail[m][dt]=round(qty)

    tsv=sum(sv_d.values());tdem=sum(dem_dict.values())
    ctrmp=sum(cmd_l[m]*COST_MP_L[m]+cmd_a[m]*COST_MP_A[m] for m in MP)
    ctrpf=sum(ship_l[k]*COST_PF_L[k]+ship_a[k]*COST_PF_A[k] for k in MK)
    cpr=C_FIX+prod*C_VAR
    cwh=cwh_mp+cwh_pf+tsv*WH_MAN_PF+cwh_exp
    cspot=csmp+cspfc+cspex
    ctot=cpr+ctrmp+ctrpf+cwh+cspot
    profit=tsv*PRICE-ctot;s.t=t

    # détail stockage MP
    mp_stk_detail={}
    for m in MP:
        stk=s.stk_mp[m]
        lo_m=min(max(0,stk-s.cap_mp),LOC_CAP_MP)
        sp_m=max(0,stk-s.cap_mp-LOC_CAP_MP)
        mp_stk_detail[m]={'stock':round(stk),'own':round(min(stk,s.cap_mp)),
                          'location':round(lo_m),'spot':round(sp_m)}

    return {'t':t,'prod':prod,'cap':cap_u,'demand':dem_dict,'sales':sv_d,'lost':lv_d,
            'total_demand':tdem,'total_sales':tsv,'total_lost':sum(lv_d.values()),
            'service':round(100*tsv/tdem,1) if tdem>0 else 100.,
            'ca':round(tsv*PRICE),'c_prod':round(cpr),'c_mp':round(ctrmp),
            'c_pf':round(ctrpf),'c_wh':round(cwh),'c_spot':round(cspot),
            'c_total':round(ctot),'profit':round(profit),
            'ship_l':dict(ship_l),'ship_a':dict(ship_a),
            'cmd_l':dict(cmd_l),'cmd_a':dict(cmd_a),
            'stk_pf_central':round(s.stk_pf_central),
            'stk_pf_central_loc':round(lopfc),'stk_pf_central_spot':round(sppfc),
            'stk_mp_total':round(total_mp),'stk_mp_spot':round(spmp),'stk_mp_loc':round(lomp),
            'stk_detail':stk_detail,'pipe_detail':pipe_detail,
            'mp_stk_detail':mp_stk_detail,'mp_pipe_detail':mp_pipe_detail}

def run_simulation(horizon,svc_min,pdm_min,lam_svc,lam_pdm,progress_cb=None):
    demand=Demand(seed=42,observed=DEMAND_REEL)
    state=State();results=[];cumul=0
    for t in range(1,T_MAX+1):
        t_end=T_MAX if horizon is None else min(t+horizon-1,T_MAX)
        dec=solve_lp(state,t,t_end,demand,svc_min,pdm_min,lam_svc,lam_pdm)
        dem_t=DEMAND_REEL.get(t,{k:demand.forecast(t,k) for k in MK})
        res=simulate_step(state,dec,dem_t)
        cumul+=res['profit'];res['cumul']=cumul
        results.append(res)
        if progress_cb:progress_cb(t)
    return results

# ─── HEADER ───────────────────────────────────────────────────────────────────
st.markdown("""
<div style="display:flex;align-items:center;gap:16px;margin-bottom:24px;
  padding:20px 24px;background:#161b22;border:1px solid #21262d;border-radius:12px;">
  <div style="font-size:36px;">🚛</div>
  <div>
    <div style="font-size:20px;font-weight:600;color:#e6edf3;">i-LOG Supply Chain Optimizer</div>
    <div style="font-size:13px;color:#6e7681;margin-top:2px;">
      Équipe SAFFAR · Univers 2 · KEDGE / UM6P · 10 périodes · Données réelles P1–P9
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    st.markdown("### Mode objectif")
    mode = st.radio("", ["💰 Profit pur", "🎯 Profit + Taux de service"],
                    index=0, label_visibility="collapsed")
    profit_pur = (mode == "💰 Profit pur")

    if profit_pur:
        st.markdown("""<div class="mode-badge">Objectif : <b>max Revenus − Coûts</b><br>
        Sans contrainte sur service ni PDM</div>""", unsafe_allow_html=True)
        lam_svc=0.; lam_pdm=0.; svc_min=0.; pdm_min=0.
    else:
        st.markdown("""<div class="mode-badge">Objectif : <b>max Profit − λ·dev_service</b><br>
        Le LP est pénalisé si le taux de service est insuffisant</div>""", unsafe_allow_html=True)
        svc_pct=st.slider("Taux de service cible (%)",80,100,95,step=1)
        lam_svc=st.slider("λ pénalité service (€/u)",10,200,60,step=10)
        svc_min=svc_pct/100.; pdm_min=0.25; lam_pdm=40.

    st.markdown("### Horizon de planification")
    hz=st.radio("",["Complet (10P)","Glissant 5P","Glissant 3P"],
                index=0,label_visibility="collapsed")
    HORIZON=None if "Complet" in hz else (5 if "5" in hz else 3)

    st.markdown("---")
    run_btn=st.button("▶ Lancer l'optimisation")

    st.markdown("---")
    st.markdown("**Référence réelle SAFFAR (P1–P9)**")
    rc=sum(r[4] for r in REEL.values())
    rs=round(100*(1-sum(r[2] for r in REEL.values())/sum(sum(DEMAND_REEL[t].values()) for t in range(1,10))),1)
    st.markdown(f"Profit cumulé : **{rc:+,} €**")
    st.markdown(f"Taux de service : **{rs}%**")
    st.markdown(f"Ventes perdues : **{sum(r[2] for r in REEL.values())} u**")

# ─── MAIN ─────────────────────────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results=None

if run_btn:
    pb=st.progress(0,text="Initialisation…")
    def cb(t):pb.progress(t/T_MAX,text=f"⚙️ Optimisation P{t}/{T_MAX} — horizon [{t}→{T_MAX if HORIZON is None else min(t+(HORIZON or 10)-1,T_MAX)}]")
    t0=time.time()
    st.session_state.results=run_simulation(HORIZON,svc_min,pdm_min,lam_svc,lam_pdm,cb)
    pb.progress(1.0,text=f"✅ Terminé en {time.time()-t0:.1f}s")

if st.session_state.results:
    R=st.session_state.results
    periods=list(range(1,T_MAX+1))

    # ── KPIs ──────────────────────────────────────────────────────────────────
    cumul_lp=R[-1]['cumul']
    tot_sv=sum(r['total_sales'] for r in R)
    tot_dem=sum(r['total_demand'] for r in R)
    tot_lost=sum(r['total_lost'] for r in R)
    svc_g=round(100*tot_sv/tot_dem,1)
    ecart=cumul_lp-sum(r[4] for r in REEL.values())

    def pill(txt,cls):return f'<span class="pill pill-{cls}">{txt}</span>'

    st.markdown(f"""
    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">Profit LP cumulé</div>
        <div class="kpi-val {'green' if cumul_lp>0 else 'red'}">{cumul_lp:+,.0f} €</div>
        <div class="kpi-sub {'green' if ecart>=0 else 'red'}">vs réel SAFFAR {ecart:+,.0f} €</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Taux de service</div>
        <div class="kpi-val blue">{svc_g}%</div>
        <div class="kpi-sub amber">réel SAFFAR {rs}%</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Ventes perdues</div>
        <div class="kpi-val {'green' if tot_lost<319 else 'red'}">{tot_lost:,} u</div>
        <div class="kpi-sub amber">réel 319 u · min théo. 158 u</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Mode objectif</div>
        <div class="kpi-val" style="font-size:16px;color:#e6edf3;">{'Profit pur' if profit_pur else 'Profit + Service'}</div>
        <div class="kpi-sub blue">Horizon : {'Complet' if HORIZON is None else f'Glissant {HORIZON}P'}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── TABS ──────────────────────────────────────────────────────────────────
    tab1,tab2,tab3,tab4=st.tabs(["📊 Performance","📦 Stocks & Transits","🏭 Production & MP","📋 Tableau détaillé"])

    # ══ TAB 1 : Performance ═══════════════════════════════════════════════════
    with tab1:
        col1,col2=st.columns(2)
        p_lp=[r['profit'] for r in R[:9]]
        p_r =[REEL[t][4] for t in range(1,10)]
        c_lp=[r['cumul'] for r in R[:9]]
        c_r =[sum(REEL[i][4] for i in range(1,t+1)) for t in range(1,10)]
        s_lp=[r['service'] for r in R[:9]]
        s_r =[REEL[t][3] for t in range(1,10)]
        xs   =list(range(1,10))

        with col1:
            fig=go.Figure()
            fig.add_bar(x=xs,y=p_lp,name="LP",marker_color="#238636",opacity=.85)
            fig.add_bar(x=xs,y=p_r,name="Réel SAFFAR",marker_color="#d29922",opacity=.75)
            fig.add_hline(y=0,line_color="#6e7681",line_width=1)
            fig.update_layout(title="Profit par période (€)",barmode="group",
                height=300,plot_bgcolor="#0d1117",paper_bgcolor="#161b22",
                font_color="#c9d1d9",legend=dict(bgcolor="#161b22",font_size=11),
                yaxis=dict(tickformat=",.0f",gridcolor="#21262d"),
                xaxis=dict(tickmode="linear",gridcolor="#21262d"),margin=dict(t=36,b=20,l=10,r=10))
            st.plotly_chart(fig,use_container_width=True)

        with col2:
            fig2=go.Figure()
            fig2.add_scatter(x=xs,y=c_lp,mode="lines+markers",name="LP",
                line=dict(color="#58a6ff",width=2.5),marker=dict(size=7))
            fig2.add_scatter(x=xs,y=c_r,mode="lines+markers",name="Réel SAFFAR",
                line=dict(color="#d29922",width=2,dash="dash"),marker=dict(size=6))
            fig2.update_layout(title="Profit cumulé (€)",height=300,
                plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
                legend=dict(bgcolor="#161b22",font_size=11),
                yaxis=dict(tickformat=",.0f",gridcolor="#21262d"),
                xaxis=dict(tickmode="linear",gridcolor="#21262d"),margin=dict(t=36,b=20,l=10,r=10))
            st.plotly_chart(fig2,use_container_width=True)

        col3,col4=st.columns(2)
        with col3:
            fig3=go.Figure()
            fig3.add_scatter(x=xs,y=s_lp,mode="lines+markers",name="LP",
                line=dict(color="#3fb950",width=2.5),marker=dict(size=7))
            fig3.add_scatter(x=xs,y=s_r,mode="lines+markers",name="Réel SAFFAR",
                line=dict(color="#d29922",width=2,dash="dash"),marker=dict(size=6))
            if not profit_pur:
                fig3.add_hline(y=svc_pct,line_color="#f85149",line_dash="dot",
                    annotation_text=f"Cible {svc_pct}%",annotation_font_color="#f85149")
            fig3.update_layout(title="Taux de service (%)",yaxis_range=[85,105],height=300,
                plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
                legend=dict(bgcolor="#161b22",font_size=11),
                yaxis=dict(gridcolor="#21262d"),xaxis=dict(tickmode="linear",gridcolor="#21262d"),
                margin=dict(t=36,b=20,l=10,r=10))
            st.plotly_chart(fig3,use_container_width=True)

        with col4:
            fig4=go.Figure()
            cats=["Production","Transp. MP","Transp. PF","Entreposage","Spot"]
            cols=["#1f6feb","#da3633","#e3b341","#388bfd","#8b949e"]
            for vals,name,col in zip(
                [[r['c_prod'] for r in R[:9]],[r['c_mp'] for r in R[:9]],
                 [r['c_pf'] for r in R[:9]],[r['c_wh'] for r in R[:9]],
                 [r['c_spot'] for r in R[:9]]],cats,cols):
                fig4.add_bar(x=xs,y=vals,name=name,marker_color=col)
            fig4.update_layout(title="Décomposition des coûts (€)",barmode="stack",height=300,
                plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
                legend=dict(bgcolor="#161b22",font_size=10,orientation="h",y=-.15),
                yaxis=dict(tickformat=",.0f",gridcolor="#21262d"),
                xaxis=dict(tickmode="linear",gridcolor="#21262d"),margin=dict(t=36,b=50,l=10,r=10))
            st.plotly_chart(fig4,use_container_width=True)

        # Ventes perdues par marché
        mkt_cols={"Saffar":"#58a6ff","Polis":"#3fb950","Albali":"#e3b341","Izar":"#bc8cff","Zibal":"#f85149"}
        fig5=make_subplots(rows=1,cols=2,subplot_titles=["LP optimal","Réel SAFFAR"],shared_yaxes=True)
        mrl={'Saffar':[0,0,0,0,0,31,0,39,4],'Polis':[0,12,0,0,28,0,0,0,0],
             'Albali':[10,27,12,0,0,38,0,0,0],'Izar':[0,12,28,0,0,10,0,0,0],'Zibal':[0,23,34,0,0,8,0,0,3]}
        for k in MK:
            fig5.add_bar(x=xs,y=[r['lost'].get(k,0) for r in R[:9]],name=k,
                marker_color=mkt_cols[k],row=1,col=1)
            fig5.add_bar(x=xs,y=mrl[k],name=k,marker_color=mkt_cols[k],showlegend=False,row=1,col=2)
        fig5.update_layout(barmode="stack",height=280,
            plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
            legend=dict(bgcolor="#161b22",font_size=10,orientation="h",y=-.18),
            title="Ventes perdues par marché (u)",
            yaxis=dict(gridcolor="#21262d"),yaxis2=dict(gridcolor="#21262d"),
            xaxis=dict(tickmode="linear"),xaxis2=dict(tickmode="linear"),
            margin=dict(t=50,b=60,l=10,r=10))
        st.plotly_chart(fig5,use_container_width=True)

    # ══ TAB 2 : Stocks & Transits ═════════════════════════════════════════════
    with tab2:
        st.markdown('<div class="section-title">Stocks PF entrepôt central (Saffar)</div>',unsafe_allow_html=True)
        fig_c=go.Figure()
        stk_c=[r['stk_pf_central'] for r in R]
        stk_c_loc=[r['stk_pf_central_loc'] for r in R]
        stk_c_spot=[r['stk_pf_central_spot'] for r in R]
        fig_c.add_bar(x=periods,y=[max(0,s-l-sp) for s,l,sp in zip(stk_c,stk_c_loc,stk_c_spot)],
            name="Entrepôt propre",marker_color="#238636")
        fig_c.add_bar(x=periods,y=stk_c_loc,name="Location",marker_color="#e3b341")
        fig_c.add_bar(x=periods,y=stk_c_spot,name="Spot",marker_color="#f85149")
        fig_c.add_hline(y=CAP_PF0,line_color="#58a6ff",line_dash="dot",
            annotation_text=f"Cap. propre {CAP_PF0}",annotation_font_color="#58a6ff")
        fig_c.update_layout(barmode="stack",height=280,
            plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
            legend=dict(bgcolor="#161b22",font_size=11),
            yaxis=dict(gridcolor="#21262d"),xaxis=dict(tickmode="linear",gridcolor="#21262d"),
            margin=dict(t=20,b=20,l=10,r=10))
        st.plotly_chart(fig_c,use_container_width=True)

        st.markdown('<div class="section-title">Stocks PF par marché export (fin de période)</div>',unsafe_allow_html=True)
        fig_ex=make_subplots(rows=2,cols=2,subplot_titles=list(EXP),shared_yaxes=False)
        pos=[(1,1),(1,2),(2,1),(2,2)]
        for idx,k in enumerate(EXP):
            r_idx,c_idx=pos[idx]
            stk_k=[r['stk_detail'][k]['stock'] for r in R]
            loc_k=[r['stk_detail'][k]['location'] for r in R]
            sp_k =[r['stk_detail'][k]['spot'] for r in R]
            own_k=[max(0,s-l-sp) for s,l,sp in zip(stk_k,loc_k,sp_k)]
            fig_ex.add_bar(x=periods,y=own_k,name="Propre",marker_color="#238636",
                showlegend=(idx==0),row=r_idx,col=c_idx)
            fig_ex.add_bar(x=periods,y=loc_k,name="Location",marker_color="#e3b341",
                showlegend=(idx==0),row=r_idx,col=c_idx)
            fig_ex.add_bar(x=periods,y=sp_k,name="Spot",marker_color="#f85149",
                showlegend=(idx==0),row=r_idx,col=c_idx)
            fig_ex.add_hline(y=CAP_EXP,line_color="#58a6ff",line_dash="dot",row=r_idx,col=c_idx)
        fig_ex.update_layout(barmode="stack",height=480,
            plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
            legend=dict(bgcolor="#161b22",font_size=11),
            margin=dict(t=40,b=20,l=10,r=10))
        st.plotly_chart(fig_ex,use_container_width=True)

        # Tableau transits PF
        st.markdown('<div class="section-title">Transits PF en cours (unités en route vers les marchés)</div>',unsafe_allow_html=True)
        tr_rows=[]
        for r in R:
            row={"Période":f"P{r['t']}"}
            for k in EXP:
                pipe=r['pipe_detail'].get(k,{})
                for dt,qty in sorted(pipe.items()):
                    row[f"{k} +{dt-r['t']}P"]=qty
            tr_rows.append(row)
        df_tr=pd.DataFrame(tr_rows).fillna(0).astype({c:(int if c!="Période" else str) for c in pd.DataFrame(tr_rows).fillna(0).columns})
        st.dataframe(df_tr,use_container_width=True,hide_index=True)

        # Expéditions
        st.markdown('<div class="section-title">Expéditions PF décidées (unités / période)</div>',unsafe_allow_html=True)
        ship_rows=[]
        for r in R:
            row={"Période":f"P{r['t']}"}
            for k in MK:
                row[f"{k} L"]=r['ship_l'].get(k,0)
                row[f"{k} A"]=r['ship_a'].get(k,0)
            ship_rows.append(row)
        st.dataframe(pd.DataFrame(ship_rows),use_container_width=True,hide_index=True)

    # ══ TAB 3 : Production & MP ═══════════════════════════════════════════════
    with tab3:
        col1,col2=st.columns(2)
        with col1:
            fig_pr=go.Figure()
            prods=[r['prod'] for r in R]
            caps =[r['cap']  for r in R]
            fig_pr.add_bar(x=periods,y=prods,name="Production",marker_color="#388bfd")
            fig_pr.add_scatter(x=periods,y=caps,mode="lines+markers",name="Capacité",
                line=dict(color="#f85149",width=2,dash="dash"),marker=dict(size=6))
            fig_pr.update_layout(title="Production vs Capacité (u)",height=280,
                plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
                legend=dict(bgcolor="#161b22",font_size=11),
                yaxis=dict(gridcolor="#21262d"),xaxis=dict(tickmode="linear",gridcolor="#21262d"),
                margin=dict(t=36,b=20,l=10,r=10))
            st.plotly_chart(fig_pr,use_container_width=True)

        with col2:
            fig_mp=go.Figure()
            mp_colors={"Biotex":"#1f6feb","Linotex":"#3fb950","Seatex":"#bc8cff"}
            for m in MP:
                stk_m=[r['mp_stk_detail'][m]['stock'] for r in R]
                fig_mp.add_scatter(x=periods,y=stk_m,mode="lines+markers",name=m,
                    line=dict(color=mp_colors[m],width=2),marker=dict(size=6))
            fig_mp.update_layout(title="Stocks MP (u)",height=280,
                plot_bgcolor="#0d1117",paper_bgcolor="#161b22",font_color="#c9d1d9",
                legend=dict(bgcolor="#161b22",font_size=11),
                yaxis=dict(gridcolor="#21262d"),xaxis=dict(tickmode="linear",gridcolor="#21262d"),
                margin=dict(t=36,b=20,l=10,r=10))
            st.plotly_chart(fig_mp,use_container_width=True)

        st.markdown('<div class="section-title">Tableau stocks MP (propre / location / spot)</div>',unsafe_allow_html=True)
        mp_rows=[]
        for r in R:
            row={"P":f"P{r['t']}"}
            for m in MP:
                d=r['mp_stk_detail'][m]
                row[f"{m} total"]=d['stock']
                row[f"{m} propre"]=d['own']
                row[f"{m} location"]=d['location']
                row[f"{m} spot"]=d['spot']
            mp_rows.append(row)
        st.dataframe(pd.DataFrame(mp_rows),use_container_width=True,hide_index=True)

        st.markdown('<div class="section-title">Commandes MP passées (u / période)</div>',unsafe_allow_html=True)
        cmd_rows=[]
        for r in R:
            row={"P":f"P{r['t']}"}
            for m in MP:
                row[f"{m} terrestre"]=r['cmd_l'].get(m,0)
                row[f"{m} aérien"]=r['cmd_a'].get(m,0)
            cmd_rows.append(row)
        st.dataframe(pd.DataFrame(cmd_rows),use_container_width=True,hide_index=True)

        st.markdown('<div class="section-title">Transits MP en cours (u en route)</div>',unsafe_allow_html=True)
        mpt_rows=[]
        for r in R:
            row={"P":f"P{r['t']}"}
            for m in MP:
                for dt,qty in sorted(r['mp_pipe_detail'].get(m,{}).items()):
                    row[f"{m} arr.P{dt}"]=qty
            mpt_rows.append(row)
        if mpt_rows:
            st.dataframe(pd.DataFrame(mpt_rows).fillna(0),use_container_width=True,hide_index=True)

    # ══ TAB 4 : Tableau détaillé ══════════════════════════════════════════════
    with tab4:
        rows=[]
        cumul_r=0
        for r in R:
            t=r['t'];reel=REEL.get(t)
            cumul_r+=(reel[4] if reel else 0)
            rows.append({
                "P":f"P{t}","Mode maint.":"✓" if t in MAINT else "","Prod LP":r['prod'],
                "Cap":r['cap'],"Ventes LP":r['total_sales'],"Perdues LP":r['total_lost'],
                "Svc LP":f"{r['service']}%",
                "CA LP":f"{r['ca']:,} €","Coûts":f"{r['c_total']:,} €",
                "Profit LP":f"{r['profit']:+,} €","Cumul LP":f"{r['cumul']:+,} €",
                "Prod réel":reel[0] if reel else "—","Ventes réel":reel[1] if reel else "—",
                "Perdues réel":reel[2] if reel else "—",
                "Profit réel":f"{reel[4]:+,} €" if reel else "—",
                "Cumul réel":f"{cumul_r:+,} €" if reel else "—",
                "Ecart":f"{r['profit']-(reel[4] if reel else 0):+,} €" if reel else "—",
            })
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)

        st.markdown('<div class="section-title">Ventes par marché (LP vs demande réelle)</div>',unsafe_allow_html=True)
        ventes_rows=[]
        for r in R:
            row={"P":f"P{r['t']}","Demande totale":r['total_demand'],"Ventes totales":r['total_sales']}
            for k in MK:
                row[f"Dem {k}"]=r['demand'].get(k,0)
                row[f"Vte {k}"]=round(r['sales'].get(k,0))
                row[f"Pdu {k}"]=round(r['lost'].get(k,0))
            ventes_rows.append(row)
        st.dataframe(pd.DataFrame(ventes_rows),use_container_width=True,hide_index=True)

else:
    st.markdown("""
    <div style="text-align:center;padding:80px 20px;color:#6e7681;">
      <div style="font-size:56px;margin-bottom:20px;">🚛</div>
      <div style="font-size:20px;font-weight:500;color:#8b949e;">Simulateur prêt</div>
      <div style="margin-top:10px;font-size:14px;line-height:1.6;">
        Choisissez le mode objectif et l'horizon dans la barre latérale<br>
        puis cliquez sur <strong style="color:#3fb950;">▶ Lancer l'optimisation</strong>
      </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='text-align:center;color:#30363d;font-size:11px;margin-top:40px;'>i-LOG · KEDGE Business School / UM6P · Équipe SAFFAR Univers 2 · Solveur CBC via PuLP</div>", unsafe_allow_html=True)
