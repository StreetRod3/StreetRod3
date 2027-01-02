import sys; sys.argv=['x']
exec(open('cabin.py').read().split("def res(")[0])
import glob
K=min(glob.glob('cabin6_*.npy'),key=lambda f:float(open(f.replace('.npy','.txt')).read())); q=np.load(K); A,B=q[:7],q[7:14]
def ray(c,u,v):
    R=Ro.from_rotvec(c[:3]).as_matrix(); d=np.array([(u-800)/(c[6]*1000),(v-533.5)/(c[6]*1000),1])@R; return c[3:6],d/np.linalg.norm(d)
def on_plane(c,uv,p,n):
    o,d=ray(c,*uv); return o+d*(np.dot(np.array(p)-o,n)/np.dot(d,n))
def both(a,b,m=1):
    R=[ray(A,*a),ray(B,*b)]; R[1]=(R[1][0]*[m,1,1],R[1][1]*[m,1,1]); M=sum(np.eye(3)-np.outer(d,d) for _,d in R); X=np.linalg.solve(M,sum((np.eye(3)-np.outer(d,d))@o for o,d in R)); return X,[float(np.linalg.norm(np.cross(X-o,d))) for o,d in R]
