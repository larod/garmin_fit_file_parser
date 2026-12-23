#!/usr/bin/env python3
"""Summarize a Garmin running .fit file as compact JSON. Usage: garmin_fit_file_parser.py FILE.fit [HR_LOW HR_HIGH]
Standard library only. Skips Connect IQ developer fields."""
import struct, datetime, json, sys
FMT={0:'B',1:'b',2:'B',0x83:'h',0x84:'H',0x85:'i',0x86:'I',7:'s',0x88:'f',0x89:'d',0x0A:'B',0x8B:'H',0x8C:'I',0x0D:'B',0x8E:'q',0x8F:'Q',0x90:'Q'}
INV={0:0xFF,1:0x7F,2:0xFF,0x83:0x7FFF,0x84:0xFFFF,0x85:0x7FFFFFFF,0x86:0xFFFFFFFF,0x0A:0,0x8B:0,0x8C:0}
def parse(path):
    d=open(path,'rb').read()
    hs=d[0]; end=hs+struct.unpack('<I',d[4:8])[0]; p=hs; defs={}; out={}; last=0
    while p<end:
        h=d[p];p+=1
        if not h&0x80 and h&0x40:
            a=d[p+1];e='>' if a else '<'
            g=struct.unpack(e+'H',d[p+2:p+4])[0];n=d[p+4];p+=5
            f=[tuple(d[p+3*i:p+3*i+3]) for i in range(n)];p+=3*n
            dev=0
            if h&0x20:
                m=d[p];p+=1;dev=sum(d[p+3*i+1] for i in range(m));p+=3*m
            defs[h&0x0F]=(g,e,f,dev);continue
        comp=h&0x80
        g,e,f,dev=defs[(h>>5)&3 if comp else h&0x0F];r={}
        for num,size,bt in f:
            raw=d[p:p+size];p+=size
            c=FMT.get(bt,'B');w=struct.calcsize(c) if c!='s' else 1
            if bt==7: r[num]=raw.split(b'\0')[0].decode(errors='replace');continue
            v=[x for x in struct.unpack(e+c*(size//w),raw[:size//w*w])]
            v=[None if x==INV.get(bt) else x for x in v]
            r[num]=v[0] if len(v)==1 else v
        p+=dev
        if comp:
            off=h&0x1F;last=(last&~31)+off+(32 if off<(last&31) else 0);r[253]=last
        elif r.get(253): last=r[253]
        out.setdefault(g,[]).append(r)
    return out

def pace(sec, miles):
    if not miles: return None
    x = round(sec / miles); return f"{x//60}:{x%60:02d}"
def speed_pace(mm_s): return pace(1609.344, mm_s / 1000) if mm_s else None
def avg(rows, k, scale=1, nd=0):
    v = [r[k] for r in rows if r.get(k) is not None]
    return round(sum(v) / len(v) / scale, nd or None) if v else None
def scaled(v, s): return None if v is None else round(v / s, 1)

def summarize(path, band=None):
    m = parse(path); s = m[18][0]; recs = m.get(20, [])
    steps = {w.get(254): w for w in m.get(27, [])}
    names = {0: "work", 1: "rest", 2: "warmup", 3: "cooldown", 4: "recovery"}
    groups = []
    for l in m.get(19, []):   # merge auto-laps that belong to the same workout step
        k = l.get(71)
        if groups and k is not None and groups[-1][0].get(71) == k: groups[-1].append(l)
        else: groups.append([l])
    segs = []; rep = 0
    for g in groups:
        sec = sum(l[8] for l in g) / 1000
        miles = sum(l.get(9) or 0 for l in g) / 160934.4
        rows = [r for l in g for r in recs if l[2] <= r[253] < l[2] + l[7] / 1000]
        kind = names.get(g[0].get(23), "lap")
        if kind == "work": rep += 1; kind = f"rep {rep}"
        cad = avg(rows, 4)
        seg = {"segment": kind, "time_s": round(sec), "miles": round(miles, 2),
               "pace_per_mi": pace(sec, miles), "avg_hr": avg(rows, 3),
               "max_hr": max((r[3] for r in rows if r.get(3)), default=None),
               "power_w": avg(rows, 7), "cadence_spm": cad and cad * 2,
               "step_length_m": avg(rows, 85, 10000, 2), "ground_contact_ms": avg(rows, 41, 10),
               "vert_osc_mm": avg(rows, 39, 10), "gct_balance_left_pct": avg(rows, 84, 100, 1),
               "temp_c": avg(rows, 13),
               "ascent_ft": round(sum(l.get(21) or 0 for l in g) * 3.281)}
        w = steps.get(g[0].get(71))
        if w and w.get(3) == 0 and w.get(5) and w.get(6):
            lo, hi = w[5], w[6]; v = miles * 1609344 / sec
            seg["target_pace"] = f"{speed_pace(hi)}-{speed_pace(lo)}"
            seg["vs_target"] = "faster" if v > hi else "slower" if v < lo else "inside"
        segs.append(seg)
    act = m.get(34, [{}])[0]
    t = act.get(5) or s[2]
    miles = s[9] / 160934.4; sec = s[8] / 1000
    out = {"date_local": str(datetime.datetime(1989, 12, 31) + datetime.timedelta(seconds=t)),
           "workout": (m.get(26, [{}])[0]).get(8),
           "total": {"miles": round(miles, 2), "time_s": round(sec), "pace_per_mi": pace(sec, miles),
                     "avg_hr": s.get(16), "max_hr": s.get(17), "power_w": s.get(20),
                     "ascent_ft": round((s.get(22) or 0) * 3.281), "calories": s.get(11),
                     "aerobic_te": scaled(s.get(24), 10), "anaerobic_te": scaled(s.get(137), 10),
                     "load": scaled(s.get(168), 65536), "rpe_of_10": scaled(s.get(193), 10),
                     "sweat_loss_ml": s.get(178)},
           "segments": segs}
    if band:
        hr = [r[3] for r in recs if r.get(3)]
        pct = lambda f: round(100 * sum(map(f, hr)) / len(hr))
        out["hr_band"] = {"range": f"{band[0]}-{band[1]}",
            "below_pct": pct(lambda h: h < band[0]),
            "inside_pct": pct(lambda h: band[0] <= h <= band[1]),
            "above_pct": pct(lambda h: h > band[1])}
    return out

if __name__ == "__main__":
    if len(sys.argv) not in (2, 4): sys.exit(__doc__)
    band = tuple(map(int, sys.argv[2:4])) if len(sys.argv) == 4 else None
    print(json.dumps(summarize(sys.argv[1], band), separators=(",", ":")).replace('},{', '},\n{'))
