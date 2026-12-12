"""Rebuild the gallery after studio.py and verify.py."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
B=ROOT/'materials'
def make_rows():
 rows=[]
 for i in range(1,101):
  key=f'{i:03}'
  row=json.loads((B/'lessons'/f'{key}.json').read_text(encoding='utf8'))
  assert row['id']==key and row['graph']['edges']
  row.pop('links',None)
  a,b=row['values']
  test=row['test']
  unit={'薄膜':' nm','主光の幅':' m','主光の出力':' W'}.get(test,'')
  names={'層の倍率':'倍率','金属境界':'しきい値','バンプ':'強さ','粗さ上限':'変換先の最大','コート':'コートのウェイト','コート粗さ':'コートの粗さ','透過':'伝播のウェイト','散乱':'サブサーフェスのウェイト','薄膜':'薄膜の厚さ (nm)','吸収':'密度','発光':'放射の強さ','シーン':'シーンのウェイト','回転':'異方性の回転'}
  field=names.get(test,test)
  if not test.startswith('主光'):
   for j,n in enumerate(row['graph']['nodes']):
    if n['type']=='MAPPING' or n['role'] in ('緯糸','微細な肌','模様の凹凸','濃淡の反復'):continue
    if field in n['params'] and n['params'][field]==a:
     row['focus']=[j,field]
     break
   assert 'focus' in row,(key,test,a,row['graph']['nodes'])
  if i in (31,81,85):test='縦糸（帯 X）のスケール'
  elif test in ['スケール','歪み']:test='色を決めるテクスチャの'+test
  elif test=='バンプ':test='微細な肌のバンプの強さ'
  elif test=='粗さ上限':test='範囲マッピングの変換先最大値'
  row['controls']=f'{test}を {a}{unit} から {b}{unit} に変えて比べる。'
  rows.append(row)
 return rows
def publish():
 rows=make_rows()
 for row in rows:
  key=row['id']
  row.update(compare=f'materials/compare/{key}.png',file=f'materials/assets/{key}.blend',image=f'materials/previews/{key}.png')
  for field in ['file','image','compare']:assert (ROOT/row[field]).is_file()
 (ROOT/'catalog.js').write_bytes(('window.IROBAN_CATALOG = '+json.dumps(rows,ensure_ascii=False,indent=2)+';\n').encode())
if __name__=='__main__':publish()
