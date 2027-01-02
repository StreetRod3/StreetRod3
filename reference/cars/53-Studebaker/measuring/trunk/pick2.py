import io,contextlib,itertools,re,sys
import numpy as np
with contextlib.redirect_stdout(io.StringIO()): import move
x=float(sys.argv[1]); R=[]
for y,a,b in itertools.product((26.0,26.3,26.6,26.9,27.2),(.13,.17,.21),(-.15,-.18,-.21)):
    r=move.test(np.array([x,y,-84.75]),a,b); n=[float(q) for q in re.findall(r'(?:floor|lid|housing|room) ([+-]?[\d.]+)',r)]
    R.append((round(max(0,-n[0])+max(0,n[2])+max(0,.5-n[1]),2),x,y,a,b,n))
R.sort(key=lambda q:q[0]); [print(*q) for q in R[:5]]
