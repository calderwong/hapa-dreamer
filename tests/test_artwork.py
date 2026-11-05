import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from dreamer import artwork,native_cards
from dreamer.store import Refusal,digest
import test_native_cards

class ArtworkTests(unittest.TestCase):
    save_run=test_native_cards.NativeCardTests.save_run
    def setUp(self):
        test_native_cards.NativeCardTests.setUp(self);self.bytes=b'\x89PNG\r\n\x1a\n'+b'fixture'
        sha=hashlib.sha256(self.bytes).hexdigest();self.image={'sha256':sha,'width':1024,'height':1536,'storage':{'kind':'external-object','sha256':sha,'bytes':100,'relativePath':'objects/'+sha+'.png','storeId':'fixture','volumeUUID':'fixture'}}
        self.card['image']=self.image;self.save_run()
    def test_image_receipt_is_separate_from_design_revision(self):
        first=native_cards.selected(self.app.sources,self.run['id'],0)
        self.image['receivedAt']='later';self.save_run();later=native_cards.selected(self.app.sources,self.run['id'],0)
        self.assertEqual(first['revision'],later['revision']);self.assertNotEqual(first['artwork_revision'],later['artwork_revision'])
        page=native_cards.designs(self.app.sources,self.run['id'],limit=6)
        self.assertEqual(page['items'][0]['artwork'],self.image)
    def test_pending_legacy_oversized_and_changed_references_are_explicit(self):
        selected,ref=artwork.descriptor(self.app,self.run['id'],0);self.assertEqual(ref['width'],1024)
        with self.assertRaises(Refusal) as e:artwork.read(self.app,self.run['id'],0,'stale')
        self.assertEqual(e.exception.code,'artwork_changed')
        for mutate in [lambda:self.image.update(width=5000),lambda:self.image['storage'].update(bytes=17*1024*1024),lambda:self.image['storage'].update(kind='local-file')]:
            before=copy.deepcopy(self.image);mutate();self.save_run()
            with self.assertRaises(Refusal):artwork.descriptor(self.app,self.run['id'],0)
            self.image=before;self.card['image']=self.image
    def test_exact_owner_bytes_and_code_recheck(self):
        raw=b'\x89PNG\r\n\x1a\n'+b'x'*40;sha=hashlib.sha256(raw).hexdigest();self.image.update(sha256=sha);self.image['storage'].update(sha256=sha,bytes=len(raw));self.save_run();revision=digest(self.image)
        cfg={'profile':str(self.owner.parent)};self.owner.rename(self.owner.parent/'Hell Week Runs');self.owner=self.owner.parent/'Hell Week Runs';self.folder=self.owner/self.run['id'];self.app.sources.config['builder-cards']['path']=str(self.owner)
        with patch.object(artwork.card_owner,'configuration',return_value=cfg),patch.object(artwork,'invoke',return_value=raw):self.assertEqual(artwork.read(self.app,self.run['id'],0,revision),raw)
        with patch.object(artwork.card_owner,'configuration',return_value=cfg),patch.object(artwork,'invoke',return_value=b'wrong'):
            with self.assertRaises(Refusal):artwork.read(self.app,self.run['id'],0,revision)

    def test_cli_artwork_read_returns_receipt_without_local_media_file(self):
        import contextlib,io
        from dreamer.__main__ import main
        output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'native-card-artwork',self.run['id'],'0','--revision','fixture']),patch.object(artwork,'read',return_value=b'fixture-png'),contextlib.redirect_stdout(output):
            self.assertEqual(main(),0)
        self.assertEqual(json.loads(output.getvalue())['bytes'],11)
        self.assertEqual(json.loads(output.getvalue())['sha256'],hashlib.sha256(b'fixture-png').hexdigest())

class ArtworkProcessTests(unittest.TestCase):
    def test_owned_helper_success_error_overflow_timeout_cleanup(self):
        import subprocess
        fixture=Path(__file__).with_name('artwork_pipe_fixture.py');children=[];real=subprocess.Popen
        with self.assertRaises(Refusal):artwork.pipe([],b'x'*16385,str(fixture.parent),1)
        def start(*a,**k):
            child=real(*a,**k);children.append(child);return child
        with patch.object(artwork.subprocess,'Popen',side_effect=start):
            self.assertEqual(artwork.pipe([sys.executable,'-E','-s','-B',str(fixture),'success'],b'{}',str(fixture.parent),2),b'png-fixture')
            for mode,code in [('fail','owner_artwork_unavailable'),('overflow','artwork_limit'),('timeout','artwork_timeout')]:
                with patch.object(artwork,'MAX_BYTES',1024):
                    with self.assertRaises(Refusal) as e:artwork.pipe([sys.executable,'-E','-s','-B',str(fixture),mode],b'{}',str(fixture.parent),.2 if mode=='timeout' else 2)
                self.assertEqual(e.exception.code,code)
        for child in children:
            self.assertIsNotNone(child.poll());self.assertTrue(child.stdout.closed and child.stderr.closed and child.stdin.closed)
