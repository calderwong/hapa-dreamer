import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from dreamer.media_delivery import read_permission, permission
from dreamer.store import digest, Refusal


class HistoricalMediaBindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.config={}
        def source(name):
            p=self.root/name;p.touch();return {'path':str(p),'identity':[p.stat().st_dev,p.stat().st_ino]}
        self.config={'photos-catalog':{'kind':'media_catalog',**source('catalog')},'photos-delivery':{'kind':'media_delivery','journals':{x:source(x) for x in ['stills','video']}}}
        before=copy.deepcopy(self.config)
        for x in [before['photos-catalog'],*before['photos-delivery']['journals'].values()]:x['identity'][0]=1
        self.entries=[{'source':s,'before':before[s],'after':self.config[s]} for s in before]
        self.path=self.root/'source-binding-history.json';self.save()
        self.manifest={'source_config_digest':digest(before['photos-delivery']),'catalog_config_digest':digest(before['photos-catalog'])}
        self.app=SimpleNamespace(store=SimpleNamespace(root=self.root),sources=SimpleNamespace(config=self.config))

    def save(self): self.path.write_text(json.dumps({'entries':self.entries}))

    def test_only_historical_read_accepts_reviewed_device_transition(self):
        read_permission(self.app,self.manifest)
        with self.assertRaises(Refusal):permission(self.app,self.manifest)

    def test_unknown_transition_and_changed_source_refuse(self):
        self.path.unlink()
        with self.assertRaises(Refusal):read_permission(self.app,self.manifest)
        self.save();self.config['photos-catalog']['owner']='different'
        with self.assertRaises(Refusal):read_permission(self.app,self.manifest)

    def test_history_cannot_authorize_inode_or_path_change(self):
        for field,value in [('identity',[1,999]),('path','/elsewhere')]:
            e=self.entries[0];old=copy.deepcopy(e['before']);e['before'][field]=value
            self.manifest['catalog_config_digest']=digest(e['before']);self.save()
            with self.assertRaises(Refusal):read_permission(self.app,self.manifest)
            e['before']=old
