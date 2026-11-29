import importlib.util,os,pathlib,tempfile,unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('batch_build',pathlib.Path(__file__).with_name('build.py'))
build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
@unittest.skipIf(os.name=='nt','Host executable fixtures require Linux')
class HostGoTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.tree=pathlib.Path(self.temp.name)
  self.env=dict(os.environ,PATH=str(self.tree/'empty'))
  self.scope=patch.dict(os.environ,PATH=self.env['PATH']);self.scope.start();self.addCleanup(self.scope.stop)
 def fake(self,rel,version):
  p=self.tree/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('#!/bin/sh\nprintf "%s\\n" "go version '+version+' linux/amd64"\n');p.chmod(0o755);return p
 def test_versioned_openwrt_path(self):
  p=self.fake('staging_dir/hostpkg/lib/go-1.27/bin/go','go1.27.4')
  self.assertEqual(build.find_go(self.tree,None,self.env)[0],str(p))
 def test_skip_old_compiler(self):
  self.fake('staging_dir/hostpkg/lib/go-cross/bin/go','go1.26.1')
  p=self.fake('staging_dir/hostpkg/lib/go-1.27/bin/go','go1.27.4')
  self.assertEqual(build.find_go(self.tree,None,self.env)[0],str(p))
 def test_explicit_override(self):
  self.fake('staging_dir/hostpkg/lib/go-1.27/bin/go','go1.27.4');p=self.fake('custom/go','go1.28.1')
  self.assertEqual(build.find_go(self.tree,str(p),self.env)[0],str(p))
 def test_missing_has_build_instruction(self):
  with self.assertRaisesRegex(SystemExit,'golang1.27/host/compile'):build.find_go(self.tree,None,self.env)
if __name__=='__main__':unittest.main()
