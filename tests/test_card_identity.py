import unittest,base64,tempfile
from pathlib import Path
from types import SimpleNamespace
from dreamer import card_library as cl,card_identity as ci

class IdentityTest(unittest.TestCase):
 def test_native_atlas_wiki_index_are_one_but_derived_skill_is_separate(self):
  path='/Users/test/Desktop/Hapa_Worldbuilding_Wiki/Cards/Card.md'
  rows=[cl.normalized('dev-proto','card-1',{'title':'Original'},{}),cl.normalized('atlas','atlas-1',{'metadata_json':'{"cardId":"card-1"}','title':'Index'},{}),cl.normalized('wiki','Card.md',{'type':'hapa_dev_proto_card','card_id':'card-1','title':'Teaching'}, {'path':path}),cl.normalized('brain-index','i1',{'metadata_json':'{"path":"'+path+'"}','title':'Search copy'},{}),cl.normalized('wiki','Skill.md',{'skill_id':'skill-1','source_card':'card-1','title':'Derived'}, {'path':path.replace('Card.md','Skill.md')})]
  groups,lookup,stats=ci.group(rows)
  self.assertEqual(stats['distinct_identities'],2);self.assertEqual(stats['multi_source_cards'],1);self.assertEqual(stats['linked_copies'],3)
  self.assertEqual(len(lookup[rows[0]['id']]['sources']),4)
 def test_envelope_origin_and_global_identity_link_native(self):
  enc=lambda x:base64.urlsafe_b64encode(x.encode()).decode().rstrip('=')
  gid='hapa-card:v1:'+enc('hapa-avatar-builder')+':'+enc('item/my-card')
  rows=[cl.normalized('builder-items','my-card',{'title':'Native'},{}),cl.normalized('overwind',gid,{'title':'Ack'}, {})]
  self.assertEqual(ci.group(rows)[2]['distinct_identities'],1)
 def test_same_name_and_lineage_do_not_merge(self):
  rows=[cl.normalized('dev-proto','one',{'title':'Same'},{}),cl.normalized('dev-proto','two',{'title':'Same','source_card':'one'},{}),cl.normalized('atlas','one',{'title':'Same'}, {})]
  self.assertEqual(ci.group(rows)[2]['distinct_identities'],3)
 def test_candidate_content_keeps_distinct_identities(self):
  rows=[cl.normalized('turn-cards',str(i),{'title':'Same','_duplicate_key':'exact'}, {}) for i in range(3)]
  stats=ci.group(rows)[2];self.assertEqual(stats['distinct_identities'],3);self.assertEqual(stats['duplicate_candidate_extras'],2)
 def test_search_finds_copy_then_groups_before_paging(self):
  with tempfile.TemporaryDirectory() as path:
   app=SimpleNamespace(store=SimpleNamespace(root=Path(path)));c=cl.catalog(app)
   c.sources['dev-proto'].update(rows=[cl.normalized('dev-proto','one',{'title':'Native','description':'needle'}, {})],count=1)
   c.sources['atlas'].update(rows=[cl.normalized('atlas','index',{'metadata_json':'{"cardId":"one"}','title':'Index','description':'needle extra'}, {})],count=1)
   r=cl.query(app,q='needle');self.assertEqual(r['matching'],1);self.assertEqual(r['matched_records'],2);self.assertEqual(r['items'][0]['source_count'],2)
   c.sources['catalog']['count']=0
   self.assertEqual(cl.query(app)['identity']['source_count'],3)
   self.assertEqual(cl.query(app,view='records')['matching'],2)
   self.assertEqual(cl.query(app,source='atlas')['items'][0]['record_count'],2)
   c.sources['atlas']['rows']=[];c.sources['atlas']['count']=0
   self.assertEqual(cl.query(app)['identity']['multi_source_cards'],0)
   cl._cache.pop(path,None)
if __name__=='__main__':unittest.main()
