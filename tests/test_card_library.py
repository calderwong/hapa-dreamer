import tempfile,unittest,zlib,json,time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from dreamer import card_library as cl

class CardLibraryTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.app=SimpleNamespace(store=SimpleNamespace(root=Path(self.tmp.name)))
  self.c=cl.catalog(self.app);self.addCleanup(lambda:cl._cache.pop(str(self.app.store.root),None))
  rows=[cl.normalized('turn-cards',str(i),{'title':f'Card {i:03}','description':'A useful rule','image_prompt':'ocean light' if i==119 else '', 'created_at':'2026-01-02T00:00:00Z'}, {}) for i in range(120)]
  self.c.sources['turn-cards'].update(rows=rows,count=len(rows),state='ready')
 def test_wiki_preview_prefers_meaning_and_application(self):
  p=Path(self.tmp.name)/'example.md'
  p.write_text('# A protocol\n\nRetrieval ID: opaque-123\n\n## Description\n\nA method for resolving conflicting decisions.\n\n## Example use case\n\nUse it when two agents disagree.\n\n## Lineage\n\nAn original Card')
  o=cl.wiki_object(p)
  self.assertEqual(o['description'],'A method for resolving conflicting decisions.')
  self.assertEqual(o['utility'],'Use it when two agents disagree.')
  self.assertIn('opaque-123',o['content'])
 def test_full_collection_query_and_pagination(self):
  r=cl.query(self.app,q='ocean light');self.assertEqual(r['matching'],1);self.assertEqual(r['items'][0]['native_id'],'119')
  self.assertEqual(cl.query(self.app,after=96,order='name')['items'][-1]['native_id'],'119')
  self.assertEqual(cl.query(self.app,value='prompt')['matching'],1)
  self.assertEqual(cl.query(self.app,source='missing')['matching'],0)
 def test_overlap_and_unknown_are_explicit(self):
  self.c.sources['atlas'].update(rows=[cl.normalized('atlas','0',{'title':'Card 000'}, {})],count=1,state='ready')
  r=cl.query(self.app);self.assertEqual(r['total'],121);self.assertTrue(r['pending']);self.assertIsNone(next(s for s in r['sources'] if s['id']=='wiki')['count'])
  self.assertNotEqual(self.c.sources['atlas']['rows'][0]['id'],self.c.sources['turn-cards']['rows'][0]['id'])
 def test_native_fields_and_embedded_media(self):
  r=cl.normalized('anvil','a',{'card_json':json.dumps({'title':'Forge','description':'Try this','skills':[{'name':'Focus'}],'image_prompt':'light'})}, {})
  self.assertEqual(r['title'],'Forge');self.assertTrue(r['has_abilities']);self.assertIn('focus',zlib.decompress(r['_text']).decode())
  self.assertNotIn('AAAA',cl.clean('data:image/png;base64,'+'A'*1000))
 def test_failure_retains_previous_reading_and_no_tight_retry(self):
  for s in self.c.sources.values():s['next']=time.monotonic()+300
  self.c.sources['turn-cards']['next']=0
  with patch.object(cl,'fingerprint',return_value='new'),patch.object(cl,'generate',side_effect=OSError('offline')):self.c.poll()
  s=self.c.sources['turn-cards'];self.assertEqual(s['state'],'stale');self.assertEqual(s['count'],120);self.assertGreater(s['next'],time.monotonic()+290)
 def test_changed_file_never_commits_wrong_offsets(self):
  for s in self.c.sources.values():s['next']=time.monotonic()+300
  self.c.sources['builder-items']['next']=0
  with patch.object(cl,'fingerprint',side_effect=['before','after']),patch.object(cl,'generate',return_value=iter([])):self.c.poll()
  self.assertIsNone(self.c.sources['builder-items']['count']);self.assertEqual(self.c.sources['builder-items']['state'],'unavailable')
 def test_budget_retains_old_edition(self):
  for s in self.c.sources.values():s['next']=time.monotonic()+300
  self.c.sources['turn-cards']['next']=0
  row=cl.normalized('turn-cards','new',{'title':'New'}, {})
  with patch.object(cl,'fingerprint',return_value='new'),patch.object(cl,'generate',return_value=(x for x in [row])),patch.object(cl,'MAX_CACHE',1):self.c.poll()
  self.assertEqual(self.c.sources['turn-cards']['count'],120)

if __name__=='__main__':unittest.main()
