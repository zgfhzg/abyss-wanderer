"""Offline project and tuning checks. Does not execute C#."""
from pathlib import Path
import json, math, re, unittest, struct
root=Path(__file__).resolve().parents[1]
def read(path): return (root/path).read_text()
b=json.loads(read('Assets/Resources/Balance.json'))
class Contract(unittest.TestCase):
    def test_project(self):
        self.assertIn('6000.0.',read('ProjectSettings/ProjectVersion.txt'))
        deps=json.loads(read('Packages/manifest.json'))['dependencies']
        self.assertEqual(deps['com.unity.render-pipelines.universal'],'17.0.3')
        for path in (root/'Assets').rglob('*.cs'):
            source=re.sub(r'"[^"]*"','',path.read_text())
            stack=[]
            for c in source:
                if c in '({[': stack.append(c)
                if c in ')}]': self.assertEqual(stack.pop(),'({['[')}]'.index(c)])
            self.assertFalse(stack)
    def test_schema(self):
        body=read('Assets/Game/Run.cs').split('class Balance {')[1].split('}')[0]
        fields=set()
        for typ,array,keys in re.findall(r'public (int|float)(\[\])? ([\w,]+);',body):
            for key in keys.split(','):
                fields.add(key)
                vals=b[key] if array else [b[key]]
                self.assertEqual(len(vals),5 if array else 1)
                for val in vals:
                    if typ=='int': self.assertIs(type(val),int)
                    self.assertTrue(math.isfinite(val) and val>0)
        self.assertEqual(set(b),fields)
        self.assertLessEqual(b['drop'],1)
    def test_first_room_fixture(self):
        self.assertEqual(b['xp']*2,b['xpStep'])
        for i in range(2):
            self.assertLess(math.hypot(4,.9)-b['pace'][i],4)
        self.assertLessEqual(b['enemyHp'][0],2*b['power'])
        self.assertLessEqual(b['enemyHp'][1],3*b['power'])
        self.assertLess(math.hypot(4,.9)-1.5*b['pace'][1]+.22,b['reach'])
    def test_timing(self):
        self.assertEqual([b[k] for k in ['charges','recharge','iframe','guard','guardCd']],[2,3,.3,.2,3])
        self.assertLess(b['interval'],b['chain'])
        self.assertGreater(min(b['warning']),b['guard'])
    def test_skin_companions(self):
        for name in ('Ash','Frost'):
            with self.subTest(name=name), (root/'Art'/(name+'.skinbin')).open('rb') as skin, (root/'Art'/(name+'.meshbin')).open('rb') as mesh:
                def get(f,fmt):
                    return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
                magic,n,count=get(skin,'4sII')
                self.assertEqual((magic,n,count),(b'AW01',17 if name=='Ash' else 18,6))
                names=[]
                for j in range(n):
                    label,parent,*xyz=get(skin,'16si3f')
                    names.append(label.rstrip(b'\0').decode())
                    self.assertTrue(-1<=parent<j and all(map(math.isfinite,xyz)))
                self.assertEqual(names[-6:],[x+side for side in 'RL' for x in ('Thigh','Shin','Foot')])
                for clip in ('Idle','Run','Parry','Slash','Return','Cleave'):
                    label,frames=get(skin,'16sI')
                    self.assertEqual(label.rstrip(b'\0').decode(),clip)
                    self.assertTrue(2<=frames<=128)
                    for _ in range(frames*n):
                        q=get(skin,'4f')
                        self.assertAlmostEqual(sum(x*x for x in q),1,places=5)
                mixed=0
                for _ in range(get(mesh,'I')[0]):
                    label,x,y,z,vertices,triangles=get(mesh,'16s3fII')
                    self.assertEqual(get(skin,'16sI'),(label,vertices))
                    for _ in range(vertices):
                        a,b,w=get(skin,'BBH')
                        self.assertTrue(a<n and b<n and w>=32768)
                        mixed+=w<65535
                    mesh.seek(vertices*24+triangles*6,1)
                self.assertGreater(mixed,300)
                self.assertEqual(skin.read(),b'')
    def test_assets(self):
        src=read('Assets/Editor/Forge.cs')
        names=re.findall(r'"(\w+)"',src.split('string name=new[]{')[1].split('}')[0])
        self.assertEqual(len(names),11)
        self.assertNotIn("PrimitiveType.Cube",src)
        self.assertIn('Resources.Load<TextAsset>("Balance")',read('Assets/Game/Wanderer.cs'))
        for name in names:
            with self.subTest(name=name), (root/'Art'/(name+'.meshbin')).open('rb') as f:
                def unpack(fmt):
                    return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
                parts=unpack('I')[0]
                self.assertEqual(parts,1 if name in ('Vault','Slime') else 8 if name in ('Ash','Frost') else 3)
                total=0
                heights=[]
                for part in range(parts):
                    label,x,y,z,n,t=unpack('16s3fII')
                    self.assertLess(n,65536)
                    self.assertEqual(label.rstrip(b'\0'),([b'Body',b'Blade',b'Weapon',b'Brand',b'ThighR',b'ShinR',b'ThighL',b'ShinL'] if parts==8 else [b'Body',b'Blade',b'Brand'])[part] if name!='Vault' else b'Vault')
                    verts=[unpack('3f4B2f' if parts==8 else '3f4B') for i in range(n)]
                    self.assertTrue(all(math.isfinite(q) for v in verts for q in v[:3]))
                    if parts==8:
                        heights.extend(v[1] for v in verts)
                        if part==0:
                            self.assertGreater(sum(v[6]==32 for v in verts),500)
                            portrait=[v for v in verts if v[6]==12]
                            flow=[v for v in verts if v[6]==16 and v[8]>0]
                            self.assertGreater(len(flow),2000)
                            self.assertTrue(all(0<v[7]<1 and v[8]<1 for v in flow))
                            self.assertTrue((root/"Assets/Game/SilverFlow.png").is_file())
                            self.assertIn('SetTexture("_SilverFlow",Atlas("SilverFlow"))',src)
                            self.assertGreaterEqual(len(portrait),468)
                            self.assertGreater(max(v[2] for v in portrait),.12)
                            atlas_half=0 if name=='Ash' else .5
                            self.assertTrue(all(atlas_half<v[7]<atlas_half+.5 for v in portrait))
                            if name=='Frost':
                                # Catch accidental re-use of the original jaw or shoulder plates.
                                jaw=[abs(v[0]) for v in portrait if v[1]<1.63]
                                self.assertTrue(.05<max(jaw)<.07)
                                self.assertTrue((root/'Assets/Game/Vigil.png').is_file())
                                self.assertIn('SetTexture("_Faces",Atlas("Vigil"))',src)
                                self.assertIn('SAMPLE_TEXTURE2D(_Faces',read('Assets/Game/Relic.shader'))
                        if part==1:
                            self.assertGreater(sum(v[6]==255 for v in verts),100)
                            self.assertTrue(any(v[6]==160 and v[1]>1.31 for v in verts))
                        if part==3:
                            self.assertFalse(any(v[6]==160 and v[1]>1.31 for v in verts))
                        if name=='Frost' and part==1:
                            self.assertTrue(.30<max(abs(v[0]) for v in verts if v[1]>1.32)<.35)
                        for v in verts:
                            if v[6] in (12,32,48,160) or (v[6]==16 and v[8]>0):
                                self.assertTrue(0<v[7]<1 and 0<v[8]<1)
                            else:self.assertEqual(v[7:],(0,0))
                        self.assertEqual(any(v[6]==160 for v in verts),part in (0,1,3,5,7))
                        if part>=4:
                            self.assertTrue(.49<y<.92)
                            self.assertTrue(x>0 if part<6 else x<0)
                    for a,b,c in struct.iter_unpack('<3H',f.read(t*6)):
                        self.assertLess(max(a,b,c),n)
                        self.assertEqual(len({a,b,c}),3)
                    total+=t
                self.assertEqual(f.read(),b'')
                if heights:self.assertTrue(6<=(max(heights)-min(heights))/.29<=7)
                self.assertLess(total,40000 if name=='Vault' else 24000 if parts==8 else 11000)
if __name__=='__main__': unittest.main()
