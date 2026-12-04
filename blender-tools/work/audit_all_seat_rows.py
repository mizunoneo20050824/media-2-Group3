import bpy,re,math
from collections import defaultdict
from mathutils import Vector

pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$')
groups=defaultdict(list)
for o in bpy.context.scene.objects:
    m=pat.fullmatch(o.name)
    if m and o.type=='MESH': groups[(int(m.group(1)),int(m.group(2)))].append((int(m.group(3)),o))

print('TOTAL',sum(map(len,groups.values())),'ROWS',len(groups),'BLOCKS',len(set(b for b,r in groups)))
for block in sorted(set(b for b,r in groups)):
    rows=[]
    for (b,r),items in groups.items():
        if b!=block: continue
        items.sort()
        ps=[o.matrix_world.translation.copy() for _,o in items]
        if len(ps)>1:
            # PCA axis from covariance, then orient along ascending object names.
            center=sum(ps,Vector())/len(ps)
            cov=[[sum((p[i]-center[i])*(p[j]-center[j]) for p in ps) for j in range(2)] for i in range(2)]
            theta=0.5*math.atan2(2*cov[0][1],cov[0][0]-cov[1][1])
            axis=Vector((math.cos(theta),math.sin(theta),0))
            if (ps[-1]-ps[0]).dot(axis)<0: axis=-axis
            coords=[(p-center).dot(axis) for p in ps]
            gaps=[coords[i+1]-coords[i] for i in range(len(coords)-1)]
            gapmin=min(gaps); gapmax=max(gaps); gapavg=sum(gaps)/len(gaps)
            residual=max(abs((p-center).cross(axis).z) for p in ps)
            end0=ps[0]; end1=ps[-1]
        else:
            gapmin=gapmax=gapavg=0; residual=0; end0=end1=ps[0]
        floors=[min((o.matrix_world@v.co).z for v in o.data.vertices) for _,o in items]
        rows.append((r,len(items),gapavg,gapmin,gapmax,residual,max(floors)-min(floors),sum(floors)/len(floors),end0,end1))
    rows.sort()
    print('BLOCK',block,'rows',len(rows),'count_by_row',','.join(f'{r}:{n}' for r,n,*_ in rows))
    bad=sorted(rows,key=lambda x:(x[4]-x[3]),reverse=True)[:3]
    for r,n,g,lo,hi,res,zspan,zmean,a,b in bad:
        print('  ROW',r,'n',n,'pitch',f'{g:.3f}[{lo:.3f},{hi:.3f}]','curve_dev',f'{res:.3f}','zspan',f'{zspan:.4f}','z',f'{zmean:.3f}','ends',tuple(round(v,2) for v in a),tuple(round(v,2) for v in b))

# Print per-row geometric extents for neighboring-number blocks to locate aisle irregularities.
for r in sorted(set(r for _,r in groups)):
    chunks=[]
    for b in sorted(set(b for b,rr in groups if rr==r)):
        items=sorted(groups[(b,r)])
        ps=[o.matrix_world.translation.copy() for _,o in items]
        chunks.append((b,Vector((sum(p.x for p in ps)/len(ps),sum(p.y for p in ps)/len(ps),0)),len(ps)))
    if r in (1,3,6,10,14,18,22,23,24):
        print('ROW_CENTERS',r,' '.join(f'{b}:{p.x:.1f},{p.y:.1f}({n})' for b,p,n in chunks))
