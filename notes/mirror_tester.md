# Miroir Python du tester MT5 — `scripts/mirror_engine.py` (= `SCRIPTS/mirror_engine.py`, dossier suivi du repo)

**Résultat : 102/102 fichiers de trace rejoués en match EXACT.**
0 trade manquant, 0 trade en trop, `|drr| ≤ 5e-5` (le seul écart restant = l'arrondi à
4 décimales des lignes `V5TRADE`), `bars` identiques à 100 %, `entry` identiques à 1e-7
et `atr` identiques à 1e-6.

Validation :
- `C:/EAFarm/traces_sample/traces_idxwlw10` (F60, GBRIDXGBP, 24 fichiers, 2019-01-01→2026-09-30)
- `traces_idxwlw6` (F58, GBRIDXGBP, 16 fichiers)
- `traces_idxwlw2` (F55 L/l/X 0/1/3/4/8/10/66/73, GBRIDXGBP, 13 fichiers)
- `traces_idxwlw8` (F55 ids 72..79, GBRIDXGBP, 24 fichiers)
- `traces_idxwlw7` (F59, FRAIDXEUR, 24 fichiers : R0/R3, S0/S1/S15/S16, D1/D2, TR0/TR1/TR5, P/Q/H variés)
- `C:/EAFarm/traces_sample/dbg_usa30_2019Q1.log` (USA30IDXUSD, F55 ids **130** et **135**, 2019Q1) :
  les 153 `V5SIG` sont reproduits barre par barre (0 faux positif, 0 faux négatif, `atr` et `c1`
  exacts) et les 14 `V5TRADE` sont appariés (R = +3.8233, DD 4.00 = `V5DONE R=+3.8 DD=4.0`).

Rejoue tout : `python scripts/mirror_engine.py --all` (~2 min 15 s, 1 process, ~0,6 Go peak).

---

## 1. Ce que fait le tester (et qui n'était PAS dans les sims précédentes)

Chaque point ci-dessous a été découvert en cassant le match, puis vérifié à 100 %.

### 1.1 OnTick n'est appelé qu'à l'ouverture d'une barre M5
Le log du tester le dit : `OHLC bar states generating. OnTick executed on the bar begin only`.
Le template garde en plus `if(t==gLast) return;` sur `iTime(0)`. Tout le travail se fait donc
**une fois par barre M5**, sur les barres **clôturées** (`shift ≥ 1`). Aucun tick intermédiaire
n'est utilisé : `StepVirtuals` / `UpdateTrail` lisent uniquement `iHigh/iLow/iClose/iOpen(1)`.

### 1.2 Mapping des indices (le piège n°1)
A l'appel de la barre `k` (`iTime(0) = t[k]`, la barre qui vient de s'ouvrir) :
- `shift 1` = barre `k-1` (dernière barre clôturée) → c'est elle qui porte **signal, ATR, filtres** ;
- `vT0` (`AddVirtual`) = `iTime(1)` = `t[k-1]` → **le `t0` des V5TRADE est la barre SIGNAL**, pas la barre d'entrée ;
- `entry` = prix courant = **open de la barre `k`** (`o[k]`) ;
- `vT0` vu par `StepVirtuals` : chaque appel à l'appel de la barre `k` évalue `iTime(1)=t[k-1]`
  avec `vBar++`. Un trade créé à l'appel de la barre `k0` voit donc son 1er pas (vBar=1) sur la
  **barre d'entrée `k0`** (celle dont l'open a servi d'entry), puis `k0+1`, etc.
- ordre dans `OnTick` : `StepVirtuals()` (clôtures) **puis** `SessionOk()` **puis** signal **puis**
  `AddVirtual()` (une seule position virtuelle : `if(vN>0) return`). Un trade qui sort à l'appel
  de la barre `k` libère donc le slot pour un signal calculé sur `t[k-1]` au même appel.
- la fenêtre de test : le premier appel du tester (sur la 1re barre ≥ d1) évalue quand même la
  dernière barre **hors fenêtre** comme `shift 1`. C'est l'origine du 1er trade des traces
  2019-2026 : `t0 = 2018-12-31 12:25`, entrée = open de `2019-01-01 23:00` (après le trou des
  fêtes), sortie immédiate `crossed` (1 barre) → `rr = 0.4659`.

### 1.3 Data : NE PAS filtrer les barres plates (la consigne était fausse)
La consigne disait que les `.hcc` avaient été remplis avec le filtre
`exclure high<=low ou (high-low)/close < 2e-5`. **C'est faux** : avec ce filtre on tombe à
98,5 % de match et on rate 335 trades (GBRIDXGBP F60 opt_0). Preuve directe : un trade de
48 barres de la trace couvre 48 barres **brutes** dont 12 barres plates `high==low==close`
(ex. 2019-01-10 01:35→01:50) ; le `barpk=48` de la trace tombe sur la 48e barre brute.
Avec **toutes** les barres (dédoublonnage par timestamp seulement) : 100,00 %.
→ `load_m5` garde tout par défaut (`plateau_filter=False` ; l'option existe pour diagnostic).

### 1.4 Volume : `iVolume()` = `int(volume_csv)` (troncature), HTF = somme des M5
Les `.hcc` MT5 (`C:/EAFarm/MT5/IMPLAB/bases/Custom/history/AXBM5GBRIDXGBP/2018.hcc`, format
`int64 time + 4 doubles OHLC + 5 int32`, pas de 60 octets) stockent `tick_volume = trunc(colonne
volume du CSV)` : 1.41→1, 3.03→3, 2.72→2, 0.9→0. 99,8 % des barres M5 ont donc volume 0 ;
quelques barres ont 1, 2, 3… La barre H4/M30 a pour volume la **somme** des M5 du bloc.
Conséquence : `gAvgVol` est presque toujours < 1 et le `MathMax(gAvgVol,1.0)` du template rend
le ratio `volume / 1.0` : `id 2` (spike volume) est toujours faux, `id 3` (volume bas) est
vrai sauf dans les blocs H4/M30 contenant une barre à volume ≥ 1. C'est exactement ce qui
explique les 2 trades divergents de `F55_L3_l3` (2019-08-23 : barres 12:00, 12:05, 15:00 à
volume 1 → bloc H4 12:00-16:00 volume 3 → `id 3` faux → pas d'entrée à 16:00).
→ `VOL_MODE="trunc"` par défaut (`csv` = volume brut, `zero` = tout à 0).

### 1.5 Indicateurs : iATR, iADX, iMA, iBands, gRsiS, gAtrS
- **`iATR` (handle `hATR`, utilisé pour SL/TP/ATR des trades) = SMA(TR,14), PAS Wilder.**
  Vérifié sur la trace : au `t0=1546259100`, la trace imprime `atr_pips=60087.14` →
  ATR = 6.008714 = SMA des 14 TR ; Wilder donne 5.745962. (Même chose pour tous les trades.)
- **`gAtrS(tf,14,1)`** (portes `gCond`) = SMA des 14 TR aussi (moyenne simple, pas de lissage).
- **`gRsiS`** = RSI à moyenne simple des gains/pertes sur 14 transitions (pas Wilder).
- **`iMA`** = EMA récursive seedée par `close[0]` (`alpha=2/(p+1)`).
- **`iBands`** = SMA(p) ± dev·std_population.
- **`iADX`** : algorithme du built-in MT5 (`Indicators/Examples/ADX.mq5` + `MovingAverages.mqh`) :
  `PD_buffer = 100·+DM/TR` par barre, puis `+DI = EMA(alpha=2/15)` de ce ratio (seed 0), idem
  `-DI` ; `ADX = EMA(alpha=2/15)` du DX. **Ce n'est PAS le RMA de Wilder.** Utiliser
  `100·RMA(DM)/RMA(TR)` faisait chuter `F55_L74` (id 74 = `+DI - -DI < -12.43` sur H4) à 68 %
  de match ; l'algorithme exact donne 100 %. `id 6/7` (ADX H4/M30) et `F59 R8` utilisent le
  buffer ADX, `id 74` les buffers +DI/-DI.
- **Précision numérique** : impossible d'utiliser un `cumsum` sur 900k barres pour les sommes
  glissantes. Sur `x²` (prix ~1e4 → x²~1e8) le cumsum perd ~1e-3 en absolu, ce qui flippe des
  seuils **exacts** : `BBW bp = 15.000` pile (F58 `t15`, 2 trades sur 6382) et `RSI = 50.000`
  pile (F58 `T50`, 1 trade). Les moyennes/sommes glissantes sont calculées par somme directe
  sur la fenêtre (`sliding_window_view(...).sum(axis=1)`).

### 1.6 Spread : 2 points, chargé UNIQUEMENT à l'entrée des longs
Les symboles `AXBM5*` sont en `digits=5` ; les barres CSV sont des **bid** ; `ask = bid + 0.00002`.
`entry = SymbolInfoDouble(ASK)` pour un achat, `BID` pour une vente :
- long : `entry = o[k] + 0.00002` (vérifié sur 50/50 longs) ;
- short : `entry = o[k]` (vérifié sur 983/983 shorts F59 D2).
Aucun spread n'est déduit ailleurs : `rr` est calculé avec `entry` (ask) et les prix de sortie
des barres (bid) → l'effet est de 2 points sur le prix d'entrée. C'est le seul "coût spread".
`pip` du template : `0.0001` si digits 3/5 → `atr_pips = ATR/0.0001` (les ATR ~6 s'écrivent
60087.14 dans les traces, ce n'est pas un écart d'unité).

### 1.7 Sorties : `StepVirtuals` / `UpdateTrail` (portés à l'identique)
Sur la barre `s` (shift 1), pour la position ouverte :
1. `vBar++` ; MFE/MAE/pull/barPk mis à jour depuis H/L/C de la barre ;
2. `SL` testé **avant** `TP` :
   long : `if(lo<=vSL) fill=(vSL>op1)?op1:vSL ; else if(hi>=entry+tp) rr=tpmult/slmult` ;
   short : symétrique (`fill=(vSL<op1)?op1:vSL`, gap → open) ;
3. sinon sorties de service : `vBar>=InpMaxBars` ; `crossed` = (jour calendaire de la barre
   évaluée > jour de `vT0`) ou (année >) ; `sameDayClose` = même jour && heure>=21 &&
   heure(vT0)<21 ;
   `InpVolF` : 0/1 → `crossed || sameDayClose` ; 2 → aucune sortie de session ; 3 → `crossed` seul ;
   sortie à `close` avec `rr = side*(close-entry)/(slmult*atr)` ;
4. sinon `UpdateTrail` (tous les codes 1..47 et `1000+kind·100+ai·10+pi` ; `cand` monotone
   seulement : `if(cand>vSL) vSL=cand` pour un long ; pour `InpTrail<=0` no-op) ;
5. un trade n'est enregistré qu'à sa **sortie** → une position encore ouverte à la fin de la
   fenêtre n'apparaît pas dans les V5TRADE (et ne compte pas dans `gTrades`/`gEq`).
Le MFE/MAE/pull imprimés sont ceux d'avant la sortie ; le `rr` d'un TP = `tpmult/slmult` exact.

### 1.8 Mapping HTF (H4 / H1 / M30)
Les barres HTF sont obtenues en groupant les barres M5 par bloc `floor(t/secs)` secs
(aligné epoch : H4 = 00/04/08/12/16/20). Au tick d'ouverture de la barre `k` (temps `T=t[k]`),
`shift 1` d'un TF = **dernière barre HTF dont le bloc est strictement avant le bloc courant**
`floor(T/secs)*secs` (donc `searchsorted(htf_t, blockstart, 'left') - 1`).
Vérifié à 100 % sur les ids 0,1,3,4,8,9,10,65,66,72,73,74,75,76,77,78,79,130,135 en H4 et M30
(et pour `F58`: EMA200 H4/H1, `F60`: EMA50/200 H4, `F59`: EMA50/200 H4/H1 + ADX H4).

### 1.9 Les familles portées (identiques au template)
- **F55** : `gCond(InpLook, H4, thr=T) && gCond(InpLook2, M30, thr=t) && gCond(InpRev, M5, thr=T)`
  → `lng=sht=true`, puis `allowL/allowS` (`InpDir 1/2`, `InpTrend==1` = filtre EMA200 M5).
- **F57** : idem avec H1 à la place de H4.
- **F58** : DIP mean-reversion long-only (EMA20/50/200 M5, gRsiS<T, cp, lw, BBW bp < t, dhh100,
  EMA200 H4/H1 selon `InpLook` 1..8) ;
- **F59** : `gCond(0,H4,thr=T)` + régime (`InpTrend` 2..8 : EMA50/200 H4/H1, ADX H4>25) +
  `gCond(InpLook,M5,thr=t)` + `gCond(InpLook2,M30,thr=t)` ; swap si `InpRev==1` ;
- **F60** : switch de régime H4 (EMA50>EMA200) × `mom = c1>c2` M5, 4 variantes `InpLook`,
  swap si `InpRev==1`.
- `InpSess` 0..18 : heure de `iTime(1)` (= heure UTC de la barre signal, `t[s] % 86400 // 3600`).
- `InpVolF==1` : gate `vol < 1.5*vavg50` (avec volume tronqué).
- `InpDir 1/2` et `InpTrend==1` (gate EMA200 M5) s'appliquent à **toutes** les familles.

### 1.10 `gCond` portés
ids 0–45, 50–53, 64–79, 80–87, 100–105, 110–112, 120–123, 89, 130–150.
Conventions : index `j` = dernière barre clôturée ; `c1=c[j]`, `c2=c[j-1]`, `c3=c[j-2]`,
`c4=c[j-3]`, `h2/h3`, `o2`, `l2/l3` idem ; `atr = gAtrS(tf,14,1)` (nan → id faux) ;
fenêtres `k=2..N+1` → barres `j-1..j-N` (donc **excluent** la barre `j`) ; `k=1..N` → `j..j-N+1`.
**Non portés (lèvent une erreur explicite)** : ids 56–63 (canal HMA/ALMA stochastique), et le
trail SAR (`InpTrail` 33–35 ou kind 11) ; les familles autres que 55/57/58/59/60.
`InpAtrPer` est supposé = 14 (tous les tags tracés) : le handle ATR est câblé sur 14.

---

## 2. Ce qui ne matche pas / limites

- Rien sur les 102 traces (**570 098 V5TRADE appariés, 0 manquant, 0 en trop**) ni sur le dump
  debug (14/14 + 153/153 V5SIG). Le seul écart est `|drr| ≤ 5e-5` = arrondi d'affichage
  4 décimales des traces.
- **Non testé faute de trace** : F57 (H1) ; `InpVolF` 1/2/3 (aucun tag tracé ne les utilise) ;
  `InpTrend==1` générique ; `InpDir 2` sur F60/F58 ; `InpTrail` 2..47 hors 1/5 ; ids 2/5..7/11..19/
  20..45/46..49/54/55/80..87/100..105/110..112/120..123/130..150 (portés mais non exercés par
  les traces, sauf 130/135 et 74 validés par le dump/trace).
- **Les `.hcc` de `C:/EAFarm/MT5/IMPLAB/.../AXBM5GBRIDXGBP/` ne sont pas ceux des traces** :
  ils contiennent 54 barres M5 synthétiques en plus par an (dimanches 00:00 et 1er janvier,
  ex. 2019-01-01 00:00, 2019-01-06 00:00, open=high=low=close recopiés) et des volumes non nuls
  en 2018 (4 642 barres) — un import plus récent. Les traces matchent 100 % SANS ces barres
  (donc les runs de trace utilisaient les CSV bruts). Si un prochain import/ré-opt utilise ces
  `.hcc`, il faudra ajouter ces barres au miroir (ou re-importer les CSV).
- Le log debug du tester (fenêtre 2019-01-01→2019-03-31) timestamp les `V5SIG` avec `iTime(0)`
  (barre en cours) alors que `V5TRADE t0 = iTime(1) = iTime(0) - 300 s`.

---

## 3. Mode d'emploi

```bash
cd "C:/Users/Administrator/orca/workspaces/HISTORY - Copy/booby"   (ou tout repo contenant scripts/)

# 1) rejouer une trace et comparer trade-par-trade
python scripts/mirror_engine.py --trace C:/EAFarm/traces_sample/traces_idxwlw10/opt_0_AXBM5GBRIDXGBP_2019.01.01.txt

# 2) rejouer les 11 cas de reference (5 familles, 2 symboles)   ~45 s
python scripts/mirror_engine.py --batch

# 3) rejouer TOUTES les traces de traces_sample (102 fichiers)   ~2 min 15 s
python scripts/mirror_engine.py --all

# 4) stats facon funnel pour un symbole + une liste de tags + une fenetre
python scripts/mirror_engine.py --sym GBRIDXGBP \
  --tags "F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48,F55_L10_l73_T25_t25_R0_V0_S17_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H144" \
  --d1 2019.01.01 --d2 2026.09.30
# -> "n=... R=... mean=... dd=... R/DD=... t=..." + split par annee

# 5) batch : --tagfile tags.txt --json out.json (lecture API ci-dessous)
python scripts/mirror_engine.py --sym FRAIDXEUR --tagfile mes_tags.txt --d1 2019.01.01 --d2 2026.09.30 --json res.json
```

API Python (1 process, numpy seul, pas de multiprocessing) :

```python
import sys; sys.path.insert(0, "scripts")
import mirror_engine as M

mir = M.Mirror("GBRIDXGBP")              # charge les M5 une fois (~4 s, ~0.6 Go peak)
trades = mir.run(tag, "2019.01.01", "2026.09.30")   # ~3 s / tag (894k barres)
st = M.stats(trades)                     # n, R, mean, dd (maxDD sur cumsum R, formule EA), rdd, t, years{}
# trades = liste de dicts : tag, vid, side, rr, bars, atr, t0, mfe, mae, pull, barpk, entry
hdr, ref = M.parse_trace(path)           # lit une trace V5TRADE
M.compare(trades, ref)                   # matched / missing / extra / |drr| / bars_eq / entry / atr
```

`stats()` = mêmes définitions que le funnel / le EA : `R = sum(rr)`, `mean`, `dd = max(peak -
equity)` avec `peak = max(0, cummax(cumsum(rr)))` (formule exacte de `gPeak/gDD` dans le
template), `R/DD`, `t = mean/sd·sqrt(n)` (sd ddof=1), split par année UTC du `t0`.

Coûts mesurés : GBRIDXGBP (894 563 barres M5, 2012-12 → 2026-09) : load 4,0 s, run 3,0 s /
tag, pic RSS ~577 Mo. `--all` (102 traces, 2 symboles, Mirror réutilisé par symbole) = 2 min 15 s.
Exemple de sortie `--batch` (F60 opt_0, GBRIDXGBP 2019-2026) :
`match 22039/22039 (100.00%)  |drr| mean=0.00001  bars_eq=100.0%  SIM R=+80.4523 dd=170.2933 t=0.388`
vs trace `R=+80.4483 dd=170.2928 t=0.388` ; split annuel (trace) :
2018 n=1 +0.47 · 2019 n=2957 +37.93 · 2020 n=2863 −0.15 · 2021 n=2817 +17.71 ·
2022 n=2786 −32.15 · 2023 n=2802 −46.27 · 2024 n=2863 +5.75 · 2025 n=2766 +74.05 ·
2026 n=2184 +23.11.
