import re
def layers():
    s=open('js/gfx/bake.js').read(); b=re.search(r'export const SURF = \{(.*?)\};',s,re.S).group(1); return {k:i for i,k in enumerate(re.findall(r'(\w+): \[',b))}
