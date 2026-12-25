"""재질: 전부 절차적 셰이더. 계절/눈/안개/야간 값은 ENV 노드그룹 하나로 전 재질에 전달."""
import bpy
ENV_SPEC = dict(snow=0., haze=3000., hazecol=(.6,.7,.8,1), night=0., grass=(.1,.2,.05,1), leaf=(.1,.2,.05,1), pave=0., time=0., heat=0.)
ENV_N = {}
def make_env():
    g = bpy.data.node_groups.new("ENV","ShaderNodeTree"); o = None
    for k,v in ENV_SPEC.items():
        g.interface.new_socket(k, in_out='OUTPUT', socket_type='NodeSocketColor' if isinstance(v,tuple) else 'NodeSocketFloat')
    o = g.nodes.new('NodeGroupOutput')
    for k,v in ENV_SPEC.items():
        n = g.nodes.new('ShaderNodeRGB' if isinstance(v,tuple) else 'ShaderNodeValue'); n.outputs[0].default_value = v
        g.links.new(n.outputs[0], o.inputs[k]); ENV_N[k] = n
    return g
def setenv(**kw):
    for k,v in kw.items(): ENV_N[k].outputs[0].default_value = v
class NT:
    def __init__(s, nt):
        s.nt = nt; nt.nodes.clear(); s._e = s._g = None
    def new(s, typ, ins=None, out=0, **props):
        n = s.nt.nodes.new(typ)
        for k,v in props.items(): setattr(n,k,v)
        for k,v in (ins or {}).items(): s.put(n.inputs[k], v)
        return n if out is None else n.outputs[out]
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        else:
            if hasattr(sock.default_value,'__len__') and not hasattr(v,'__len__'): v = [v]*len(sock.default_value)
            if hasattr(v,'__len__') and len(v)==3 and len(sock.default_value)==4: v = (*v,1)
            sock.default_value = v
    def m(s, op, a, b=0., c=0., clamp=False): return s.new('ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=clamp)
    def mix(s, f, a, b, mode='MIX'):
        n = s.new('ShaderNodeMix',out=None,data_type='RGBA',blend_type=mode)
        s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def ss(s, x, a, b): # smoothstep
        n = s.new('ShaderNodeMapRange',out=None,interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,0.,1.)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def noise(s, vec, scale, detail=4, w=None, rough=.55):
        i = {'Vector':vec,'Scale':scale,'Detail':detail,'Roughness':rough}
        if w is not None: i['W'] = w
        return s.new('ShaderNodeTexNoise',i,noise_dimensions='4D' if w is not None else '3D')
    def env(s, k):
        if s._e is None: s._e = s.new('ShaderNodeGroup',out=None,node_tree=bpy.data.node_groups['ENV'])
        return s._e.outputs[k]
    def sep(s, v): return s.new('ShaderNodeSeparateXYZ',{0:v},out=None).outputs
    def comb(s, x, y, z=0.): return s.new('ShaderNodeCombineXYZ',{0:x,1:y,2:z})
    def coord(s, k='Object'): return s.new('ShaderNodeTexCoord',out=k)
    def pos(s): return s.new('ShaderNodeNewGeometry',out='Position')
    def objinfo(s, k): return s.new('ShaderNodeObjectInfo',out=k)
    def finish(s, col, rough=.8, metal=0., bump=None, bstr=.4, bdist=.05, emis=None, estr=0., snow=True, char=False, spec=.3, sub=None, haze=True, alpha=None):
        if char:
            c = s.sep(s.objinfo('Color'))[0]; nz = s.noise(s.pos(),1.3,5)
            f = s.m('MULTIPLY',c,s.m('ADD',.75,s.m('MULTIPLY',nz,.5)),clamp=True)
            col = s.mix(f,col,(.012,.010,.009))
            glow = s.m('MULTIPLY',s.m('MULTIPLY',s.ss(s.noise(s.pos(),4.,4,w=s.env('time')),.56,.8),f),s.env('heat'))
            emis = (1.,.16,.02); estr = s.m('MULTIPLY',glow,1.5)
        if snow:
            nz = s.sep(s.new('ShaderNodeNewGeometry',out='Normal'))[2]
            k = s.m('MULTIPLY',s.ss(s.m('ADD',nz,s.m('MULTIPLY',s.noise(s.pos(),.9,4),.5)),.75,1.0),s.env('snow'),clamp=True)
            col = s.mix(k,col,(.82,.86,.92)); 
        i = {'Base Color':col,'Roughness':rough,'Metallic':metal,'Specular IOR Level':spec}
        if bump is not None: i['Normal'] = s.new('ShaderNodeBump',{'Height':bump,'Strength':bstr,'Distance':bdist})
        if emis is not None: i['Emission Color'] = emis; i['Emission Strength'] = estr
        sh = s.new('ShaderNodeBsdfPrincipled',i)
        if haze:
            d = s.new('ShaderNodeCameraData',out='View Distance')
            f = s.m('SUBTRACT',1.,s.m('EXPONENT',s.m('MULTIPLY',s.m('DIVIDE',d,s.env('haze')),-1.)))
            f = s.m('MULTIPLY',f,s.new('ShaderNodeLightPath',out='Is Camera Ray'))
            sh = s.new('ShaderNodeMixShader',{0:f,1:sh,2:s.new('ShaderNodeEmission',{0:s.env('hazecol'),1:1.})})
        s.new('ShaderNodeOutputMaterial',{0:sh},out=None)
M = {}
def mat(name):
    def deco(fn):
        m = bpy.data.materials.new(name); m.use_nodes = True; fn(NT(m.node_tree)); M[name] = m; return fn
    return deco
def simple(name, col, rough=.75, var=.15, scale=3., **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = NT(m.node_tree)
    isl = n.new('ShaderNodeNewGeometry',out='Random Per Island')
    k = n.m('ADD',1-var, n.m('MULTIPLY',n.m('ADD',isl,n.noise(n.pos(),scale,4)),var))
    c = n.mix(1.,col,n.comb(k,k,k),'MULTIPLY'); n.finish(c,rough,**kw); M[name] = m
def build_materials():
    make_env()
    W = dict(char=True)
    simple('red',(.24,.045,.028),.6,**W); simple('redboard',(.20,.05,.03),.65,.35,5,**W)
    simple('green',(.035,.17,.115),.6,.3,**W); simple('dgreen',(.02,.10,.075),.65,.3,**W); simple('blue',(.03,.10,.30),.55,**W)
    simple('orange',(.62,.17,.04),.55,**W); simple('cream',(.75,.68,.52),.6,**W); simple('ochre',(.50,.30,.10),.65,**W)
    simple('board',(.16,.10,.06),.85,.4,2,**W); simple('dark',(.03,.025,.022),.9)
    simple('plaster',(.62,.60,.55),.9,.2,1.,char=True); simple('wood',(.30,.19,.10),.8,.4); simple('newwood',(.55,.36,.19),.75,.3)
    simple('steel',(.42,.44,.46),.45,.2,metal=.7); simple('thatch',(.40,.30,.15),1.,.45,5); simple('mud',(.45,.33,.21),.95,.3,1.5)
    simple('hanji',(.75,.68,.55),.9); simple('brickred',(.32,.11,.07),.9,.4,2); simple('conc',(.42,.41,.38),.9,.25,.4); simple('rubble',(.30,.27,.24),1.,.5,1.)
    simple('sand',(.45,.38,.24),1.,.4,3); simple('olive',(.10,.115,.05),.8,.3); simple('rubber',(.02,.02,.02),.9); simple('trunk',(.12,.085,.06),.95,.4)
    simple('granite',(.40,.375,.335),.85,.25,2); simple('lead',(.1,.1,.1),.6); simple('iron',(.09,.08,.075),.5,.3,metal=.5); simple('white',(.8,.8,.78),.6)
    for k,c in dict(cw=(.78,.76,.70),cwb=(.62,.66,.70),cind=(.06,.09,.20),cred=(.42,.05,.06),cgrn=(.10,.26,.16),cblk=(.018,.018,.02),cskin=(.55,.33,.22),
        cgray=(.25,.25,.27),cnavy=(.03,.04,.10),cpink=(.70,.30,.36),cyel=(.70,.50,.12),cbrn=(.22,.14,.08),csky=(.20,.42,.62),corg=(.75,.25,.06)).items(): simple(k,c,.85,.12,6)
    @mat('stone')
    def _(n):
        g = n.new('ShaderNodeNewGeometry',out=None); r = g.outputs['Random Per Island']; p = g.outputs['Position']
        c = n.mix(r,(.25,.22,.18),(.50,.445,.37)); f = n.noise(p,.35,6); c = n.mix(n.ss(f,.45,.75),c,(.20,.185,.16))
        fine = n.noise(p,7,6); c = n.mix(.35,c,n.new('ShaderNodeValToRGB',{0:fine}),'OVERLAY')
        n.finish(c,.92,bump=n.noise(p,3.5,8),bstr=.55,bdist=.12)
    @mat('newstone')
    def _(n):
        r = n.new('ShaderNodeNewGeometry',out='Random Per Island'); n.finish(n.mix(r,(.56,.53,.48),(.72,.69,.63)),.85,bump=n.noise(n.pos(),5,6),bstr=.4)
    @mat('tile')
    def _(n):
        uv = n.sep(n.coord('UV')); p = n.pos()
        r = n.new('ShaderNodeTexWhiteNoise',{0:n.comb(n.m('FLOOR',uv[0]),n.m('FLOOR',uv[1]))},noise_dimensions='2D')
        c = n.mix(r,(.040,.042,.046),(.105,.108,.112)); c = n.mix(n.ss(n.noise(p,.5,5),.5,.8),c,(.11,.115,.085))
        h = n.m('FRACT',uv[1]); n.finish(c,.62,bump=h,bstr=.8,bdist=.05,char=True,spec=.4)
    @mat('thatch2')
    def _(n):
        n.finish(n.mix(n.noise(n.coord(),2,6),(.22,.16,.08),(.52,.40,.21)),1.,bump=n.noise(n.coord(),9,6),bstr=.8,bdist=.1)
    @mat('ground')
    def _(n):
        p = n.pos(); a = n.noise(p,.045,6); b = n.noise(p,1.2,8)
        dirt = n.mix(b,(.26,.185,.115),(.44,.34,.23)); g = n.mix(b,n.env('grass'),n.mix(.5,n.env('grass'),(.3,.24,.12)))
        x,y,z = n.sep(p); r = n.m('ABSOLUTE',x) # 길(중앙)은 흙, 주변은 풀
        gm = n.m('MULTIPLY',n.ss(a,.47,.6),n.ss(n.m('ADD',r,n.m('MULTIPLY',a,20.)),16.,40.))
        far = n.ss(y,60.,220.); gm = n.m('MAXIMUM',gm,n.m('MULTIPLY',far,.8))
        c = n.mix(gm,dirt,g); asp = n.mix(b,(.045,.045,.048),(.085,.085,.088))
        k = n.ss(n.m('ADD',n.noise(p,.03,3),n.m('MULTIPLY',n.env('pave'),1.4)),.85,1.05); c = n.mix(k,c,asp)
        n.finish(c,.92,bump=b,bstr=.5,bdist=.08)
    @mat('asphalt')
    def _(n):
        b = n.noise(n.pos(),2.,8); n.finish(n.mix(b,(.04,.04,.043),(.085,.085,.088)),.75,bump=b,bstr=.2)
    @mat('lawn')
    def _(n):
        b = n.noise(n.pos(),3.,8); n.finish(n.mix(b,n.env('grass'),n.mix(.4,n.env('grass'),(.02,.04,.01))),1.,bump=b,bstr=.8,bdist=.15)
    @mat('pave')
    def _(n):
        t = n.new('ShaderNodeTexBrick',{'Vector':n.pos(),'Color1':(.52,.50,.46,1),'Color2':(.40,.385,.36,1),'Mortar':(.2,.19,.18,1),'Scale':1.,'Mortar Size':.015,'Brick Width':1.4,'Row Height':.7})
        n.finish(t,.7)
    @mat('leaf')
    def _(n):
        r = n.new('ShaderNodeNewGeometry',out='Random Per Island'); o = n.objinfo('Random')
        c = n.new('ShaderNodeHueSaturation',{'Color':n.env('leaf'),'Value':n.m('ADD',.55,n.m('MULTIPLY',r,.9)),'Hue':n.m('ADD',.48,n.m('MULTIPLY',o,.04))})
        n.finish(c,.8,snow=True)
    simple('pine',(.035,.075,.03),.9,.6,1.)
    @mat('mount')
    def _(n):
        p = n.pos(); nz = n.sep(n.new('ShaderNodeNewGeometry',out='Normal'))[2]; a = n.noise(p,.012,8)
        rock = n.mix(n.noise(p,.03,8),(.13,.125,.11),(.25,.24,.215)); f = n.mix(n.noise(p,.05,8),n.mix(.6,n.env('leaf'),(.02,.035,.015)),n.env('leaf'))
        n.finish(n.mix(n.ss(n.m('ADD',nz,n.m('MULTIPLY',a,.45)),.88,1.02),rock,f),1.,bump=n.noise(p,.04,8),bstr=1.,bdist=9.)
    @mat('water')
    def _(n):
        n.finish((.02,.035,.03),.06,bump=n.noise(n.pos(),1.5,3,w=n.env('time')),bstr=.15,bdist=.05,spec=.6,snow=True)
    def facade(name, wall, glass, cw, ch, fw, fh, lit, gr=.12):
        @mat(name)
        def _(n):
            x,y,z = n.sep(n.coord()); o = n.objinfo('Random'); u = n.m('DIVIDE',n.m('ADD',n.m('ADD',x,y),500.),cw); v = n.m('DIVIDE',z,ch)
            fu,fv = n.m('FRACT',u),n.m('FRACT',v)
            nz = n.sep(n.new('ShaderNodeNewGeometry',out='Normal'))[2]
            k = n.m('MULTIPLY',n.m('MULTIPLY',n.m('LESS_THAN',fu,fw),n.m('LESS_THAN',fv,fh)),n.m('LESS_THAN',nz,.5))
            wn = n.new('ShaderNodeTexWhiteNoise',{0:n.comb(n.m('FLOOR',u),n.m('FLOOR',v),n.m('MULTIPLY',o,99.))},noise_dimensions='3D')
            w = n.new('ShaderNodeHueSaturation',{'Color':wall,'Value':n.m('ADD',.65,n.m('MULTIPLY',o,.7)),'Saturation':n.m('ADD',.6,o)})
            w = n.mix(n.m('MULTIPLY',n.noise(n.coord(),.3,5),.35),w,(.12,.11,.1))
            c = n.mix(k,w,n.mix(wn,glass,(.02,.03,.04)))
            e = n.m('MULTIPLY',n.m('MULTIPLY',n.m('GREATER_THAN',wn,1-lit),k),n.m('MULTIPLY',n.env('night'),n.m('MULTIPLY',n.m('POWER',wn,6.),.75)))
            n.finish(c,n.m('SUBTRACT',.85,n.m('MULTIPLY',k,.85-gr)),emis=n.mix(o,(1.,.62,.28),(1.,.86,.62)),estr=e,spec=.5,snow=False)
    facade('b_col',(.30,.13,.09),(.06,.07,.08),2.6,3.6,.42,.55,.35)
    facade('b_60',(.46,.43,.37),(.05,.07,.08),2.8,3.3,.62,.5,.42)
    facade('b_80',(.34,.27,.21),(.05,.06,.075),1.9,3.5,.7,.55,.45)
    facade('b_00',(.36,.42,.47),(.06,.13,.19),1.5,3.8,.92,.80,.38,.05)
    @mat('paint')
    def _(n): n.finish(n.objinfo('Color'),.3,spec=.6)
    simple('glass',(.02,.03,.04),.08,spec=.7)
    def glow(name, col, st, k='night', base=.0):
        @mat(name)
        def _(n): n.finish(col,.5,emis=col,estr=n.m('ADD',base,n.m('MULTIPLY',n.env(k),st)),snow=False,haze=False)
    glow('head',(1.,.93,.78),30); glow('tail',(1.,.04,.02),10); glow('lamp',(1.,.72,.38),18); glow('siren',(1.,.03,.02),30,base=4.); glow('sirenb',(.05,.2,1.),30,base=4.)
    glow('tramwin',(1.,.75,.42),4)
    def card(name, flame):
        @mat(name)
        def _(n):
            uv = n.sep(n.coord('UV')); o = n.objinfo('Random'); col = n.objinfo('Color'); al = n.objinfo('Alpha'); T = n.env('time')
            x = n.m('SUBTRACT',uv[0],.5); y = uv[1]; ox = n.m('MULTIPLY',o,50.)
            if flame:
                v = n.comb(n.m('ADD',n.m('MULTIPLY',x,3.),ox),n.m('SUBTRACT',n.m('MULTIPLY',y,2.2),n.m('MULTIPLY',T,2.4)),n.m('MULTIPLY',T,.6))
                nz = n.noise(v,1.6,6,rough=.6)
                w = n.m('SUBTRACT',1.,n.m('MULTIPLY',n.m('ABSOLUTE',x),n.m('ADD',2.1,n.m('MULTIPLY',y,1.5))))
                f = n.m('ADD',n.m('SUBTRACT',n.m('MULTIPLY',w,1.15),n.m('MULTIPLY',y,.95)),n.m('MULTIPLY',n.m('SUBTRACT',nz,.5),2.4))
                f = n.m('MULTIPLY',f,n.ss(y,0.,.12)); d = n.m('MULTIPLY',n.ss(f,.12,.55),al)
                r = n.new('ShaderNodeValToRGB',{0:f},out=None); e = r.color_ramp.elements
                e[0].position=.1; e[0].color=(.5,.03,.002,1); e[1].position=1.; e[1].color=(1.,.72,.28,1); q=e.new(.5); q.color=(1.,.24,.025,1)
                sh = n.new('ShaderNodeEmission',{0:r.outputs[0],1:n.m('ADD',.9,n.m('MULTIPLY',f,2.6))})
            else:
                r = n.m('SQRT',n.m('ADD',n.m('POWER',x,2.),n.m('POWER',n.m('SUBTRACT',y,.5),2.)))
                nz = n.noise(n.comb(n.m('ADD',n.m('MULTIPLY',x,2.),ox),n.m('SUBTRACT',n.m('MULTIPLY',y,2.),n.m('MULTIPLY',T,.5)),n.m('MULTIPLY',T,.5)),2.1,7,rough=.62)
                d = n.m('MULTIPLY',n.ss(n.m('SUBTRACT',n.m('ADD',nz,n.m('MULTIPLY',n.m('SUBTRACT',.5,r),1.3)),.62),0.,.45),al)
                d = n.m('MULTIPLY',d,n.ss(r,.5,.25))
                sh = n.new('ShaderNodeEmission',{0:n.mix(nz,n.mix(.7,col,(0,0,0)),col),1:1.4})
            sh = n.new('ShaderNodeMixShader',{0:d,1:n.new('ShaderNodeBsdfTransparent'),2:sh}); n.new('ShaderNodeOutputMaterial',{0:sh},out=None)
    card('flame',True); card('smoke',False)
W_N = {}
def build_world():
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True; n = NT(w.node_tree)
    def P(k,v):
        q = n.new('ShaderNodeRGB' if isinstance(v,tuple) else 'ShaderNodeValue',out=None); W_N[k]=q; return q.outputs[0]
    zen,hor,glow,cl,cd = [P(k,(.3,.4,.6,1)) for k in ('zen','hor','glow','cl','cd')]; cov,off,star,side = [P(k,0.) for k in ('cov','off','star','side')]
    d = n.coord('Generated'); x,y,z = n.sep(d); zz = n.m('MAXIMUM',z,0.)
    c = n.mix(n.m('POWER',zz,.55),hor,zen)
    g = n.m('MULTIPLY',n.ss(n.m('MULTIPLY',x,side),-.5,1.),n.m('EXPONENT',n.m('MULTIPLY',zz,-5.))); c = n.mix(g,c,glow)
    st = n.new('ShaderNodeTexVoronoi',{'Vector':d,'Scale':170.}); s = n.m('MULTIPLY',n.ss(st,.055,.0),star); c = n.mix(1.,c,n.comb(s,s,s),'ADD')
    q = n.m('ADD',zz,.12); v = n.comb(n.m('ADD',n.m('DIVIDE',x,q),off),n.m('DIVIDE',y,q),n.m('MULTIPLY',off,.35))
    a = n.noise(v,.75,9,rough=.58); b = n.noise(n.new('ShaderNodeVectorMath',{0:v,1:(.12,-.18,.1)},operation='ADD'),.75,6,rough=.58)
    f = n.m('MULTIPLY',n.ss(a,n.m('SUBTRACT',.72,cov),n.m('SUBTRACT',.95,cov)),n.ss(z,.0,.10))
    cc = n.mix(n.ss(n.m('SUBTRACT',a,b),-.12,.10),cd,cl); c = n.mix(n.m('MULTIPLY',f,.92),c,cc)
    n.new('ShaderNodeOutputWorld',{0:n.new('ShaderNodeBackground',{0:c,1:1.})},out=None)
    w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=256
def setworld(**kw):
    for k,v in kw.items(): W_N[k].outputs[0].default_value = v if not hasattr(v,'__len__') else (*[float(q) for q in v[:3]],1.)
