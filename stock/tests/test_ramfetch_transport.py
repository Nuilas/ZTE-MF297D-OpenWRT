"""Native Linux transport fixture: synthetic bytes in /dev/shm, never a modem."""
from pathlib import Path
import json,socket,struct,subprocess,tempfile,threading,unittest
SOURCE=Path(__file__).resolve().parents[1]/'loader/ramfetch.c'
TOKEN='a'*32
class FetchTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.workspace=tempfile.TemporaryDirectory();cls.target=tempfile.TemporaryDirectory(prefix='mf297d-fetch-',dir='/dev/shm')
  cls.binary=Path(cls.workspace.name)/'ramfetch'
  # Test-only substitutions keep all production no-overwrite/tmpfs checks.
  source=SOURCE.read_text().replace('/tmp',cls.target.name).replace('192.168.1.2','127.0.0.1')
  file=Path(cls.workspace.name)/'ramfetch.c';file.write_text(source)
  subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-O2','-o',str(cls.binary),str(file)],check=True)
 @classmethod
 def tearDownClass(cls):cls.target.cleanup();cls.workspace.cleanup()
 def test_invalid_ports_rejected_before_file_creation(self):
  for port in ['0','65536','-1','1;id','','99999999999999999999999999']:
   self.assertEqual(subprocess.run([str(self.binary),'Image',TOKEN,port]).returncode,2,port)
 def test_dynamic_port_exact_payload_and_no_overwrite(self):
  payload=b'synthetic RAM transport bytes\x00'*4096
  headers=[]
  with socket.socket() as listener:
   listener.bind(('127.0.0.1',0));listener.listen(1);listener.settimeout(5)
   def serve():
    conn,_=listener.accept()
    with conn:
     line=bytearray()
     while not line.endswith(b'\n'):line.extend(conn.recv(1))
     headers.append(json.loads(line));conn.sendall(struct.pack('>Q',len(payload))+payload)
   thread=threading.Thread(target=serve);thread.start()
   result=subprocess.run([str(self.binary),'Image',TOKEN,str(listener.getsockname()[1])],capture_output=True,timeout=10)
   thread.join(5)
  self.assertEqual(result.returncode,0,result.stderr)
  self.assertEqual(headers,[{'token':TOKEN,'name':'Image'}])
  target=Path(self.target.name)/'mf297d-Image';self.assertEqual(target.read_bytes(),payload)
  self.assertEqual(subprocess.run([str(self.binary),'Image',TOKEN,'12345'],capture_output=True).returncode,4)
  self.assertEqual(target.read_bytes(),payload)
 def test_unknown_target_rejected(self):
  self.assertEqual(subprocess.run([str(self.binary),'/dev/mtd0',TOKEN,'12345']).returncode,2)
if __name__=='__main__':unittest.main()
