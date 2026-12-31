exec(open('cabmeas.py').read()); print(K); nP=len(N); X=q[17:17+3*nP].reshape(-1,3); cv=q[22+3*nP]
for n,x in zip(N,X): print(n,x.round(2))
print('wheel',q[17+3*nP:22+3*nP].round(3),'dash curve',cv.round(5))
D=X[[N.index(k) for k in('sw4','sw5','sw6','lock','knobL','knobM','knobR')]]; y0=D[:,1].mean(); z0=(D[:,2]+cv*D[:,0]**2).mean(); print('dash y',y0.round(2),'z0',z0.round(2))
pl=((0,y0,z0),(0,0,1))
for n,uv in {'panel top left':(618,212),'panel foot left':(620,247),'seam top':(852,262),'foot at lock':(852,292),'glove top left':(1185,330),'glove foot left':(1172,380),'glove top right':(1568,425),'foot right':(1550,488),'glove lock':(1346,400),'radio left':(905,290),'radio right':(1003,322),'grille L top':(912,340),'grille R foot':(1078,432),'lower foot right':(1550,588),'lower foot mid':(1200,480)}.items(): print(n,on_plane(A,uv,*pl).round(1))
for n,a,b in (('oil face',(812,345),(172,315)),('clock face',(742,332),(130,340)),('speedo face',(650,300),(38,435)),('defrost knob',(835,205),(150,120)),('shift knob',(710,255),(315,155)),('floor vent',(903,626),(207,580))):
    v,e=both(a,b); print(n,v.round(2),'miss',np.round(e,2))
for y in (24,25,26,27): print('cushion y',y,'A',[on_plane(A,p,(0,y,0),(0,1,0))[[0,2]].round(1).tolist() for p in ((450,520),(700,640),(1000,790),(1300,990))],'B',[on_plane(B,p,(0,y,0),(0,1,0))[[0,2]].round(1).tolist() for p in ((545,312),(440,480),(350,730),(332,870))])
