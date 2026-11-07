import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer import protocol_media as m
from dreamer.store import Refusal

class MediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.image=self.root/'card.png';self.image.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
        self.card=self.root/'Cards/Protocol Cards/Example.md';self.card.parent.mkdir(parents=True);self.card.write_text('# Example\n![Card](../../card.png)\n')
        self.protocol=self.root/'protocol.md';self.protocol.write_text('A method with a differently named teaching Card.')
        self.lib=self.root/'library.json';self.lib.write_text(json.dumps({'cards':[{'id':'card','title':'Example','cardPath':str(self.card),'protocolPath':str(self.protocol)}]}))
        self.deck=self.root/'deck.json';self.deck.write_text(json.dumps({'cards':[]}))
        self.links=self.root/'links.json';self.links.write_text('[]')
        def row(id,path,typ):return {'catalog_id':id,'title':id,'aliases':[],'review':'Reviewed synthesis','record_details':[{'ref':str(path),'source':'Wiki','title':id,'summary':'Native Card meaning','declared_type':typ}]}
        self.doc={'rows':[row('card',self.card,'protocol-card'),row('method',self.protocol,'protocol')],'watermark':'first'}
        self.patches=[patch.object(m,'MEDIA_ROOTS',[self.root]),patch.object(m,'WIKI',self.root),patch.object(m,'LIBRARY',self.lib),patch.object(m,'DECK_MANIFEST',self.deck),patch.object(m,'LINKS',self.links),patch.object(m.inventory,'_load',return_value=self.doc)]
        for p in self.patches:p.start()
        m._cache=None;m._next=0;m._error='';m._last_errors=[]
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        m._cache=None;m._next=0;m._error='';m._last_errors=[];self.tmp.cleanup()
    def test_cross_name_native_link_and_single_file_multiple_occurrences(self):
        d=m.load();g=m.gallery('method');self.assertEqual(g['summary']['available_images'],1);self.assertEqual(g['items'][0]['occurrences'][0]['source_family'],'card')
        self.assertEqual(len(d['assets']),1);self.assertIn('native protocol library',g['items'][0]['occurrences'][0]['relationship'])
        self.assertEqual(g['cards'][0]['source_ref'],str(self.card));a=g['items'][0];self.assertEqual(m.image(a['id'],a['revision'])[0],self.image.read_bytes())
        with self.assertRaises(Refusal):m.image('/etc/passwd','')
    def test_refresh_missing_then_added_and_revision_guard(self):
        a=m.gallery('card')['items'][0];self.image.unlink()
        with self.assertRaises(Refusal):m.image(a['id'],a['revision'])
        self.assertEqual(m.gallery('card',force=True)['items'][0]['state'],'unavailable')
        self.image.write_bytes(b'\x89PNG\r\n\x1a\nnew')
        new=m.gallery('card',force=True)['items'][0];self.assertEqual(new['state'],'available')
        with self.assertRaises(Refusal):m.image(a['id'],a['revision'])
        self.assertEqual(m.image(new['id'],new['revision'])[0],self.image.read_bytes())
    def test_symlink_escape_and_bounded_image(self):
        a=m.gallery('card')['items'][0];self.image.unlink();self.image.symlink_to('/etc/passwd')
        with self.assertRaises(Refusal):m.image(a['id'],a['revision'])
        self.image.unlink();self.image.write_bytes(b'\x89PNG\r\n\x1a\nnew')
        a=m.gallery('card',force=True)['items'][0]
        with patch.object(m,'MAX_IMAGE',4):
            with self.assertRaises(Refusal):m.image(a['id'],a['revision'])
    def test_related_teaching_is_distinct_from_original_art(self):
        self.lib.write_text('{"cards":[]}');self.links.write_text(json.dumps([{'protocol':'method','card':'card','reason':'Teaches this handoff'}]))
        g=m.gallery('method');self.assertEqual(g['summary']['available_images'],1);self.assertEqual(g['summary']['source_images'],0)
        self.assertTrue(g['items'][0]['occurrences'][0]['relationship'].startswith('Related teaching Card'))
    def test_failures_keep_last_good_and_do_not_spin(self):
        d=m.load();before=m.overview()['watermark']
        with patch.object(m,'build',side_effect=ValueError('unreadable')) as build:
            self.assertIs(m.load(force=True),d);self.assertIs(m.load(),d);self.assertEqual(build.call_count,1)
        self.assertIn('unreadable',m.overview()['last_error']);self.assertNotEqual(before,m.overview()['watermark'])
    def test_source_read_failure_retains_previous_coverage(self):
        d=m.load();self.card.unlink()
        self.assertIs(m.load(force=True),d);self.assertEqual(m.brief('card')['available_images'],1)
        self.assertTrue(m.overview()['source_errors']);self.assertIn('last complete',m.overview()['last_error'])

    def test_svg_is_inert_and_does_not_fetch_external_content(self):
        svg=self.root/'card.svg';svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" onload="bad()"><script>bad()</script><image href="https://bad.invalid/a.png"/><rect width="50" height="60"/></svg>')
        self.card.write_text('![Card](../../card.svg)');a=next(a for a in m.gallery('card')['items'] if a['mime']=='image/svg+xml');raw,typ=m.image(a['id'],a['revision'])
        self.assertEqual(typ,'image/svg+xml');self.assertNotIn(b'onload',raw);self.assertNotIn(b'script',raw);self.assertNotIn(b'bad.invalid',raw);self.assertIn(b'rect',raw)

if __name__=='__main__':unittest.main()
