"""Verify immutable baseline assets without modifying the encoder."""
import hashlib
import json
import unittest
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import engine as en

HERE = Path(__file__).resolve().parent

def sha(data):
    return hashlib.sha256(data).hexdigest()

class FrozenTests(unittest.TestCase):
    def test_frozen_files(self):
        manifest = json.loads((HERE / 'FROZEN_SHA256.json').read_text())
        self.assertEqual(len(manifest), 8)
        for path, expected in manifest.items():
            with self.subTest(path=path):
                self.assertEqual(sha((HERE / path).read_bytes()), expected)

    def test_v11_fixture(self):
        d = HERE / 'regression_assets'
        m = json.loads((d / 'v11_payloads.json').read_text())
        p = d / m['source']
        self.assertEqual(sha(p.read_bytes()), m['source_sha256'])
        self.assertTrue(en.validate_docx(p, 100))
        with ZipFile(p) as z:
            root = E.fromstring(z.read('word/document.xml'))
            rels = {x.get('Id'): x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels'))}
            objs = root.xpath('//*[local-name()="OLEObject"]')
            self.assertEqual(len(objs), len(m['objects']))
            self.assertEqual(len(objs), 100)
            for i, (o, expected) in enumerate(zip(objs, m['objects']), 1):
                with self.subTest(id=i):
                    self.assertEqual(expected['id'], f'{i:03d}')
                    b = z.read('word/' + rels[o.get(en.q(en.R, 'id'))])
                    self.assertEqual(sha(b), expected['ole_sha256'])
                    self.assertEqual(sha(en.cfb(b)[0]), expected['native_sha256'])

if __name__ == '__main__':
    unittest.main()
