"""Read-only official JLCPCB public catalog enumeration; no account or design upload."""
import json,csv,urllib.request,pathlib,hashlib
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('folder',default='catalog',nargs='?')
parser.add_argument('--download',action='store_true')
a=parser.parse_args();root=pathlib.Path(a.folder);root.mkdir(exist_ok=True)
url='https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2'
if a.download:
 page=1
 while True:
  q={'currentPage':page,'pageSize':100,'keyword':None,'componentLibraryType':'base','preferredComponentFlag':None,'stockFlag':None,'stockSort':None,'firstSortName':None,'secondSortName':None,'componentBrand':None,'componentSpecification':None,'componentAttributes':[],'searchSource':'search'}
  req=urllib.request.Request(url,data=json.dumps(q).encode(),headers={'Content-Type':'application/json'})
  body=urllib.request.urlopen(req,timeout=30).read()
  (root/f'page{page}.json').write_bytes(body)
  j=json.loads(body)['data']['componentPageInfo']
  if page>=j['pages']:break
  page+=1
# Export only catalog fields; never propagate temporary data-sheet download URLs or tokens.
rows=[];hashes=[];totals=set()
for f in sorted(root.glob('page*.json')):
 body=f.read_bytes();j=json.loads(body)['data']['componentPageInfo'];totals.add(j['total'])
 hashes.append({'file':f.name,'sha256':hashlib.sha256(body).hexdigest(),'count':len(j['list']),'page':j['pageNum']})
 rows+=j['list']
assert len(totals)==1 and len(rows)==next(iter(totals))==len({r['componentCode'] for r in rows})
assert all(r['componentLibraryType']=='base' for r in rows)
out=root/'catalog.csv'
with out.open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['sku','mpn','brand','category','package','catalog_description','stock','orderable','usd_1','classification'])
 for r in sorted(rows,key=lambda a:a['componentCode']):
  price=next((x['productPrice'] for x in r['componentPrices'] if x['startNumber']==1),'')
  w.writerow([r['componentCode'],r['componentModelEn'],r['componentBrandEn'],r['componentTypeEn'],r['componentSpecificationEn'],r['describe'],r['stockCount'],r['canPresaleNumber'],price,r['componentLibraryType']])
(root/'catalog_receipt.json').write_text(json.dumps({'retrieved_jst':'2026-12-29 10:54','total':len(rows),'pages':hashes},indent=2)+'\n')
