"""Offline project and tuning checks. Does not execute C#."""
from pathlib import Path
import json, math, re, unittest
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
    def test_assets(self):
        src=read('Assets/Editor/Forge.cs')
        self.assertEqual(len(re.findall(r'"[A-F0-9]{6}"',src)),10)
        self.assertEqual(src.split('new GameObject(new[]{')[1].split('}')[0].count('"'),22)
        self.assertIn('Resources.Load<TextAsset>("Balance")',read('Assets/Game/Wanderer.cs'))
if __name__=='__main__': unittest.main()
