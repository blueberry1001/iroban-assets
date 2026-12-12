"""Build the public catalog directly from the lighting plans and rendered studies."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'part_a'
B=ROOT/'materials'
def read(path):return json.loads(path.read_text(encoding='utf8'))
def make_rows():
 tips=(ROOT/'src/light_notes.txt').read_text(encoding='utf8').splitlines()
 plans=read(A/'metadata/eevee-001-050.json')['items']
 front=read(A/'entries.json')
 assert len(front)==len(plans)==len(tips)==50
 for row,item,tip in zip(front,plans,tips):
  assert item['number']==row['id']
  d=item['detail']
  mats=[]
  for name,(col,r,m,c,grain) in d['materials'].items():
   col=d['default_palette'].get(col,col).lstrip('#')
   mats.append([name,col,r,m,c,grain])
  row.update(mats=mats,lighting=tip,rig=d['lights'],world=d['world_strength'],camera=d['camera'])
  if int(row['id'])>10:row['controls']=tip
 for i in range(51,101):
  key=f'{i:03}'
  row=read(B/'lessons'/f'{key}.json')
  assert row['id']==key
  assert row['links']
  unit={'薄膜':' nm','主光の幅':' m','主光の出力':' W'}.get(row['test'],'')
  a,b=row['values']
  test=row['test']
  if i in (81,85):test='縦糸（帯 X）のスケール'
  elif test in ['スケール','歪み']:test='色を決めるテクスチャの'+test
  elif test=='バンプ':test='微細な肌のバンプの強さ'
  elif test=='粗さ上限':test='範囲マッピングの変換先最大値'
  row['controls']=f'{test}を {a}{unit} から {b}{unit} に変えて比べる。'
  front.append(row)
 return front
def publish():
 parts=json.loads((ROOT.parent/'gallery/catalog.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
 related=read(ROOT/'src/related.json')
 rows=make_rows()
 for row in rows:
  key=row['id'];folder='materials' if 'steps' in row else 'part_a'
  if folder=='part_a':
   row['parts']=[dict(id=parts[n-1]['id'],title=parts[n-1]['title']) for n in related.get(key,[])]
  else:row['compare']='materials/'+row['compare']
  row.update(file=f'{folder}/assets/{key}.blend',image=f'{folder}/previews/{key}.png')
  for field in ['file','image','compare']:
   if field in row:assert (ROOT/row[field]).is_file()
 (ROOT/'catalog.js').write_text('window.IROBAN_CATALOG = '+json.dumps(rows,ensure_ascii=False,indent=2)+';\n',encoding='utf8')
if __name__=='__main__':publish()
