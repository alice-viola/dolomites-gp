"""Inside of the Marmolada 4: the one of the small rally car (tools/rally/inside.py) in the sizes of this folder, with its own colours and labels. Baked by python3 tools/lm/cabin_bake.py --rally marmolada"""
import os, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); import dims as D, shape as S          # of this folder, before the other file asks for them
_s = importlib.util.spec_from_file_location('inside_small', os.path.join(HERE, '../rally/inside.py')); M_ = importlib.util.module_from_spec(_s); sys.modules['inside_small'] = M_; _s.loader.exec_module(M_)
M_.RING = 'red'
for k, v in dict(helm='#eef6fa', helm2='#0a4f78', helmsep='#e5432c', suit='#e3e9ec', suit1='#0a4f78', suit2='#17181b', belt='#b3262a', glove2='#e5432c', mark='#e5432c', seat='#191a1e').items(): M_.PALETTE[M_.PAL[k]] = v
M_.HEAD_['text'].update(dict(tag=['MARMOLADA 4', 'CHASSIS 43   476 PS'], hub='4', revs=9, dials=['BOOST', 'OIL', 'WATER'], keys=['IGN', 'START', 'PUMP', 'LIGHT', 'SPOTS', 'WIPER', 'FAN', 'MAIN'])); globals().update({k: v for k, v in vars(M_).items() if not k.startswith('__') and k not in ('HERE', 'D', 'S')})
