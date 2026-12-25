import importlib.util
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('deployer',Path(__file__).parents[1]/'ops/deploy.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)

def archive_files(extra=None):
    output=io.BytesIO()
    with tarfile.open(fileobj=output,mode='w:gz') as tar:
        for name in d.REQUIRED:
            content=('new '+name).encode();info=tarfile.TarInfo('./'+name);info.size=len(content)
            tar.addfile(info,io.BytesIO(content))
        if extra is not None:
            tar.addfile(extra,io.BytesIO(b'bad') if extra.isfile() else None)
    output.seek(0);return output

class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name)
        for name in ('releases','incoming','original'): (self.base/name).mkdir()
        (self.base/'original/index.html').write_text('old')
        (self.base/'current').symlink_to(self.base/'original')
        self.base_patch=patch.object(d,'BASE',self.base);self.base_patch.start()
    def tearDown(self):self.base_patch.stop();self.temp.cleanup()
    def test_valid_release_switches_and_retains_previous(self):
        with patch.object(d,'check_site'):
            d.deploy('a'*40,archive_files())
        self.assertEqual((self.base/'current/index.html').read_text(),'new index.html')
        self.assertEqual((self.base/'previous/index.html').read_text(),'old')
    def test_failed_health_check_restores_original(self):
        with patch.object(d,'check_site',side_effect=RuntimeError('test failure')):
            with self.assertRaises(RuntimeError):d.deploy('b'*40,archive_files())
        self.assertEqual((self.base/'current/index.html').read_text(),'old')
        self.assertEqual(list((self.base/'releases').iterdir()),[])
    def test_parent_traversal_is_rejected(self):
        entry=tarfile.TarInfo('../outside');entry.size=3
        with self.assertRaises(ValueError):d.deploy('c'*40,archive_files(entry))
        self.assertFalse((self.base/'outside').exists())
        self.assertEqual((self.base/'current/index.html').read_text(),'old')
    def test_symlink_is_rejected(self):
        entry=tarfile.TarInfo('badlink');entry.type=tarfile.SYMTYPE;entry.linkname='/etc/passwd'
        with self.assertRaises(ValueError):d.deploy('d'*40,archive_files(entry))
    def test_missing_site_files_are_rejected(self):
        output=io.BytesIO()
        with tarfile.open(fileobj=output,mode='w:gz'):pass
        output.seek(0)
        with self.assertRaises(ValueError):d.deploy('e'*40,output)
        self.assertEqual((self.base/'current/index.html').read_text(),'old')

if __name__=='__main__':unittest.main()
