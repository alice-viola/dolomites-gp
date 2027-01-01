"""Inside of the two cars of the highest class: the one of the smaller rally car (tools/rally/inside.py) in the sizes of this folder, with its own colours and labels. Baked by python3 tools/lm/cabin_bake.py --rally pasubio | zugna"""
import os, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); import dims as D, shape as S          # of this folder, before the other file asks for them
_s = importlib.util.spec_from_file_location('inside_small', os.path.join(HERE, '../rally/inside.py')); M_ = importlib.util.module_from_spec(_s); sys.modules['inside_small'] = M_; _s.loader.exec_module(M_)
if D.HY:
    M_.RING = 'red'; C_ = dict(helm='#11164a', helm2='#ee2f25', helmsep='#f1f2f2', suit='#11164a', suit1='#7ea8e6', suit2='#0d0f1c', belt='#d3281f', glove2='#ee2f25', mark='#ee2f25', seat='#15171f'); T_ = dict(tag=['PASUBIO R1', 'CHASSIS 11   380 + 134 PS'], hub='11', revs=9, dials=['MAP', 'ALS', 'BATT'], keys=['IGN', 'START', 'PUMP', 'LIGHT', 'HYBRID', 'WIPER', 'INTERC', 'MAIN'])
else:
    M_.RING = 'red'; C_ = dict(helm='#d9dcdf', helm2='#ee2c1f', helmsep='#14161c', suit='#e6e7e8', suit1='#ee2c1f', suit2='#17181b', belt='#16181c', glove2='#ee2c1f', mark='#ee2c1f', seat='#17181b'); T_ = dict(tag=['ZUGNA R1', 'CHASSIS 69   375 PS'], hub='69', revs=9, dials=['MAP', 'ALS', 'OIL'])
for k, v in C_.items(): M_.PALETTE[M_.PAL[k]] = v
M_.HEAD_['text'].update(T_); globals().update({k: v for k, v in vars(M_).items() if not k.startswith('__') and k not in ('HERE', 'D', 'S')})
