#!/usr/bin/env python3
"""Build the opt-in Xray/uTLS batching experiment for an OpenWrt files overlay."""
import argparse,hashlib,json,os,pathlib,re,shutil,subprocess,tarfile,urllib.request,zipfile
P=pathlib.Path(__file__).resolve().parent
VERSION='26.11.9'
UTLS='v1.8.3-0.20261108164504-a13c59ffe98b'
INPUTS={
 'xray.tar.gz':('https://codeload.github.com/XTLS/Xray-core/tar.gz/refs/tags/v'+VERSION,'d5a47bed1b85e1cdfe3cb2f88a02e2db7144f0f8bee541d20b84fafa8fdf6c8d'),
 'utls.zip':('https://proxy.golang.org/github.com/refraction-networking/utls/@v/'+UTLS+'.zip','d0c332eec14903d8f9b13a4371a61e35e93ea121fa5a48878483eedc00be9c51'),
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def find_go(tree,explicit,env):
 choices=[explicit] if explicit else [str(p/'bin/go') for p in sorted((tree/'staging_dir/hostpkg/lib').glob('go-*'),reverse=True)]+[str(tree/'staging_dir/hostpkg/bin/go'),'go']
 failures=[]
 for item in choices:
  executable=shutil.which(item)
  if not executable:continue
  try:
   version=subprocess.check_output([executable,'version'],text=True,env=env,stderr=subprocess.STDOUT,timeout=15).strip()
  except (OSError,subprocess.SubprocessError) as error:
   failures.append(str(executable)+': '+str(error));continue
  match=re.search(r'\bgo(\d+)\.(\d+)(?:\.|\s|$)',version)
  if match and tuple(map(int,match.groups()))>=(1,27):return executable,version
  failures.append(version)
 detail='; '.join(failures) or 'No host Go executable found'
 raise SystemExit('Go 1.27+ is required. '+detail+'. Run make package/feeds/packages/golang1.27/host/compile in the build tree, or set GO_BINARY explicitly.')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=pathlib.Path,required=True);p.add_argument('--go',default=os.environ.get('GO_BINARY'));p.add_argument('--race',action='store_true');a=p.parse_args()
 tree=a.tree.resolve();work=tree/'mf297d/xray-tls-batch';cache=work/'downloads';cache.mkdir(parents=True,exist_ok=True)
 env=dict(os.environ,GOTOOLCHAIN='local',CGO_ENABLED='0')
 for key in ('GOOS','GOARCH','GOARM','GOARM64'):env.pop(key,None)
 go,version=find_go(tree,a.go,env)
 for name,(url,expected) in INPUTS.items():
  target=cache/name
  if not target.exists():
   temp=target.with_suffix('.download');urllib.request.urlretrieve(url,temp)
   if sha(temp)!=expected:temp.unlink();raise SystemExit('Source checksum mismatch: '+name)
   temp.replace(target)
  if sha(target)!=expected:raise SystemExit('Cached source checksum mismatch: '+str(target))
 source=work/'source';identity=hashlib.sha256(b''.join((P/n).read_bytes() for n in ['xray.patch','utls.patch'])).hexdigest()
 stamp=source/'PATCH-ID'
 if not stamp.exists() or stamp.read_text()!=identity:
  # Only this builder's resolved private source directory may be replaced.
  if source.exists():shutil.rmtree(source)
  source.mkdir()
  with tarfile.open(cache/'xray.tar.gz') as t:
   if hasattr(tarfile,'data_filter'):t.extractall(source,filter='data')
   else:
    for member in t.getmembers():
     rel=pathlib.PurePosixPath(member.name)
     if rel.is_absolute() or '..' in rel.parts or not (member.isfile() or member.isdir()):raise SystemExit('Invalid source archive entry')
    t.extractall(source)
  utls=source/'utls';utls.mkdir()
  prefix='github.com/refraction-networking/utls@'+UTLS+'/'
  with zipfile.ZipFile(cache/'utls.zip') as z:
   for item in z.infolist():
    if not item.filename.startswith(prefix) or item.is_dir():continue
    rel=pathlib.PurePosixPath(item.filename[len(prefix):])
    if '..' in rel.parts or rel.is_absolute():raise SystemExit('Invalid module archive path')
    dest=utls/str(rel);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(item))
  xray=source/('Xray-core-'+VERSION)
  for directory,name in [(xray,'xray.patch'),(utls,'utls.patch')]:
   with (P/name).open('rb') as f:subprocess.run(['patch','-p1','--batch','--forward'],cwd=directory,stdin=f,check=True)
  subprocess.run([go,'mod','edit','-replace=github.com/refraction-networking/utls='+str(utls)],cwd=xray,env=env,check=True)
  stamp.write_text(identity)
 xray=source/('Xray-core-'+VERSION);utls=source/'utls'
 test_env=dict(env)
 extra=[]
 if a.race:test_env['CGO_ENABLED']='1';extra=['-race']
 subprocess.run([go,'test',*extra,'-run','TestMF|TestKeyUpdateSpamPostHandshakeTLS13','-count=1','-timeout=90s'],cwd=utls,env=test_env,check=True)
 subprocess.run([go,'test',*extra,'./common/buf','./proxy','./proxy/vless/encoding','-count=1'],cwd=xray,env=test_env,check=True)
 binary=work/'xray';build_env=dict(env,GOOS='linux',GOARCH='arm64',GOARM64='v8.0')
 subprocess.run([go,'build','-trimpath','-ldflags=-s -w -X github.com/xtls/xray-core/core.version='+VERSION+' -X github.com/xtls/xray-core/core.build=MF297D-tls-writer-batch-20261129','-o',str(binary),'./main'],cwd=xray,env=build_env,check=True)
 dest=tree/'files/usr/bin/xray';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(binary,dest);dest.chmod(0o755)
 info={'version':VERSION,'go':version,'patch_sha256':identity,'binary_sha256':sha(dest),'experimental':True}
 (work/'build-info.json').write_text(json.dumps(info,indent=2)+'\n')
 print('Experimental core staged at '+str(dest));print(json.dumps(info))
if __name__=='__main__':main()
