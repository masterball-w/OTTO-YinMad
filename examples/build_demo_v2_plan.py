import json, sys, os
sys.path.insert(0, "skills/otto-yinmad/scripts")
clips = json.load(open("work/otto/demo/corpus/syllables.json", encoding="utf-8"))["rows"]
byid = {r["id"]: r for r in clips}
plan = {"title": "OTTO 电棍音MAD v2", "bpm": 128, "intro_beats": 2.0, "tail_s": 4.2, "notes": []}

def add(bar, part, li, ck, midi, slot, dur, line=None, disp_k=0, **kw):
    cid = f"p{part}_l{li}_s{ck}"
    rec = byid[cid]
    n = {"t": bar * 4 + slot / 4.0, "dur": dur / 4.0, "midi": midi, "clip": cid,
         "char": rec["char"], "line": line if line is not None else rec["line_text"], "k": disp_k}
    n.update(kw); plan["notes"].append(n)

# === Bar 0 Am: 你白银觉得是我的锅 (p1 l0; target register = source + ~4st, two-pass rubberband) ===
for i,(m,slot,d,opt) in enumerate([
    (53,0,2,{}), (51,2,2,{"cents":-15}), (49,4,1,{"cents":+10}), (51,5,1,{"cents":+15,"scoop_st":-0.5}),
    (53,6,1,{}), (56,7,2,{"cents":-15}), (53,9,1,{}), (51,10,2,{"cents":+20}),
    (49,12,4,{"cents":-10,"vibrato_st":0.20,"vibrato_hz":5.2,"fall_st":-1.5})]):
    add(0,1,0,i,m,slot,d,**opt)

# === Bar 1 F: 那就是我的锅 (p1 l1; +2..+7st; rest 14-16 for scream) ===
for i,(m,slot,d,opt) in enumerate([
    (55,0,2,{"cents":-10}), (54,2,2,{}), (55,4,1,{"cents":+20}), (54,5,1,{}), (52,6,2,{"cents":-20}),
    (50,8,6,{"cents":-10,"vibrato_st":0.25,"vibrato_hz":5.0,"fall_st":-2.0})]):
    add(1,1,1,i,m,slot,d,**opt)

# === Bar 2 C: 为什么你知道吗 (p1 l2; target near source; 道 故意半音跑调) ===
for i,(m,slot,d,opt) in enumerate([
    (47,0,2,{}), (49,2,1,{}), (51,3,2,{"cents":-15}), (52,5,2,{}), (51,7,1,{}),
    (50,8,2,{"cents":+25}), (47,10,5,{"cents":+15,"vibrato_st":0.30,"vibrato_hz":5.6,"fall_st":-2.0})]):
    add(2,1,2,i,m,slot,d,**opt)

# === Bar 3 C: 你是职业选手吗 (p27 l0; 7 tokens) ===
for i,(m,slot,d,opt) in enumerate([
    (56,0,2,{"cents":-10}), (54,2,2,{}), (56,4,2,{"cents":+15}), (58,6,2,{}), (56,8,2,{}),
    (54,10,2,{"cents":-15}), (52,12,4,{"cents":+10,"vibrato_st":0.25,"vibrato_hz":5.5,"fall_st":-2.0})]):
    add(3,27,0,i,m,slot,d,**opt)

# === Bar 4 G: 我觉得我是 (p27 l1; 5 tokens, register near source; rest 14-16) ===
for i,(m,slot,d,opt) in enumerate([
    (50,0,2,{"cents":-10}), (52,2,2,{}), (50,4,2,{"cents":+15}), (50,6,2,{}),
    (50,8,6,{"vibrato_st":0.20,"vibrato_hz":5.6,"fall_st":-1.5})]):
    if i == 4:
        # borrow a cleaner "是" from p1 l0 and trim the next word's onset (works best by ASR)
        n = {"t": 4*4 + slot/4.0, "dur": d/4.0, "midi": m, "clip": "p1_l0_s5", "src_trim": 0.8,
             "char": "是", "line": "我觉得我是。", "k": 4}
        n.update(opt); plan["notes"].append(n)
    else:
        add(4,27,1,i,m,slot,d,**opt)

# === Bar 5 F: 这怎么这么菜呀 (p4 l1 k3..9; source is shouty ~340Hz, keep near source; 菜 跑调) ===
line2 = "这怎么这么菜呀？"
for i,(ck,m,slot,d,opt) in enumerate([
    (3,61,0,2,{"cents":-10}), (4,63,2,2,{}), (5,64,4,2,{"cents":-20}),
    (6,63,6,1,{}), (7,61,7,2,{"cents":+20}), (8,64,9,2,{"cents":+40}), (9,61,11,5,{"cents":+15,"vibrato_st":0.28,"vibrato_hz":5.4,"fall_st":-2.0})]):
    add(5,4,1,ck,m,slot,d,line=line2,disp_k=i,**opt)

# === Bar 6 C: 他都已经这样了 (p1 l4; target near source; rest 14-16) ===
for i,(m,slot,d,opt) in enumerate([
    (52,0,2,{}), (51,2,2,{"cents":-15}), (49,4,1,{}), (47,5,1,{"cents":+15}), (52,6,2,{}),
    (51,8,2,{"cents":-15}), (49,10,4,{"cents":+10,"vibrato_st":0.25,"vibrato_hz":5.3,"fall_st":-2.0})]):
    add(6,1,4,i,m,slot,d,**opt)

# === Bar 7 G: 干就完了 x2 (p21 l0 k11..14; stutter + long fall) ===
line4 = "干就完了。"
for i,(ck,m,slot,d,opt) in enumerate([
    (11,52,0,2,{}), (12,50,2,1,{}), (13,52,3,1,{}),
    (14,47,4,4,{"cents":+20,"vibrato_st":0.30,"vibrato_hz":5.7,"fall_st":-3.0}),
    (11,55,8,1,{"cents":+30}), (12,52,9,1,{}), (13,50,10,1,{}),
    (14,48,11,5,{"cents":-15,"vibrato_st":0.28,"vibrato_hz":5.2,"fall_st":-3.5})]):
    add(7,21,0,ck,m,slot,d,line=line4,disp_k=i,**opt)

TRANSPOSE = 1  # +1 semitone: clearer than raising more, still above source register
for n in plan["notes"]:
    n["midi"] += TRANSPOSE
plan["notes"].sort(key=lambda n: (n["t"], n["clip"]))
missing = [n["clip"] for n in plan["notes"] if n["clip"] not in byid]
assert not missing, missing[:5]
json.dump(plan, open("work/otto/demo_v2/plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
import numpy as np
iv=np.abs(np.diff([n["midi"] for n in plan["notes"]]))
print("notes", len(plan["notes"]), "last end beat", max(n["t"]+n["dur"] for n in plan["notes"]))
print("stepwise", round(float(np.mean(iv<=2)),3), "leap5", round(float(np.mean(iv>=5)),3), "same", round(float(np.mean(iv==0)),3))
