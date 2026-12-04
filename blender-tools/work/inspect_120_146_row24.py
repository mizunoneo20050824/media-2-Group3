import bpy, re

for block in ('120','146'):
    def row_items(row):
        pat=re.compile(rf'{block}-{row}-(\d+)')
        items=[]
        for o in bpy.context.scene.objects:
            m=pat.fullmatch(o.name)
            if m and o.type=='MESH': items.append((int(m.group(1)),o))
        return sorted(items)
    print('BLOCK',block)
    for row in (22,23,24):
        items=row_items(row)
        print('ROW',row,'N',len(items),'ids',([n for n,_ in items] if items else None))
        if len(items)>1:
            p=[o.matrix_world.translation.copy() for _,o in items]
            axis=p[-1]-p[0]; axis.z=0; axis.normalize()
            gaps=[(b-a).length for a,b in zip(p,p[1:])]
            print(' axis',tuple(round(v,4) for v in axis),'gap range',round(min(gaps),4),round(max(gaps),4),'anchor',tuple(round(v,4) for v in p[0]))
            for idx in (0,1,-2,-1): print(' seat',items[idx][0],tuple(round(v,4) for v in p[idx]))
            if row==24:
                bottoms=[]
                for _,o in items:
                    bottoms.append(min((o.matrix_world@v.co).z for v in o.data.vertices))
                print(' bottoms',round(min(bottoms),4),round(max(bottoms),4))
