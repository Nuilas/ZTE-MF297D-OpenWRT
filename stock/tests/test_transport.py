"""Transport-only tests. Never accesses a modem or executes a boot module."""
import importlib.util,json,os,socket,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import sys
STOCK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(STOCK))
spec=importlib.util.spec_from_file_location('stock_boot',STOCK/'boot.py')
boot=importlib.util.module_from_spec(spec);spec.loader.exec_module(boot)

class TransportTests(unittest.TestCase):
 def test_os_selected_port_opens_without_fixed_18869(self):
  with boot.open_listener(host='127.0.0.1') as listener:
   self.assertGreater(listener.getsockname()[1],0)
   with socket.create_connection(listener.getsockname(),timeout=2) as client:
    accepted,_=listener.accept();accepted.close()

 def test_failed_bind_closes_socket_and_identifies_address(self):
  with patch.object(boot.socket,'socket') as factory:
   factory.return_value.bind.side_effect=PermissionError('WinError 10013')
   with self.assertRaisesRegex(RuntimeError,'192.168.1.2.*10013'):boot.open_listener(18869)
   factory.return_value.close.assert_called_once()

 def test_actual_port_is_passed_to_modem_helper(self):
  token='a'*32
  header=bytearray((json.dumps({'token':token,'name':'Image'})+'\n').encode())
  conn=MagicMock();conn.__enter__.return_value=conn
  conn.recv.side_effect=lambda n:bytes([header.pop(0)]) if header else b''
  listener=MagicMock();listener.accept.return_value=(conn,('192.168.1.1',1234));listener.getsockname.return_value=('192.168.1.2',54321)
  client=MagicMock();client.command.side_effect=[('',1),('',0)]
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'Image';p.write_bytes(b'synthetic transport payload')
   with patch.object(boot.secrets,'token_hex',return_value=token),patch.object(boot,'run',return_value=boot.digest(p)+'  /tmp/mf297d-Image'):
    boot.transfer(client,listener,'Image',p,'/tmp/mf297d-Image')
  self.assertIn('/tmp/mf297d-ramfetch Image '+token+' 54321',[c.args[0] for c in client.command.call_args_list])
  conn.shutdown.assert_called_once()

 def test_firewall_has_exact_peer_ip_and_port_scope(self):
  with patch.object(boot.os,'name','nt'),patch.object(boot.ctypes,'windll',create=True) as win,patch.object(boot.subprocess,'run') as run:
   win.shell32.IsUserAnAdmin.return_value=True;run.return_value.returncode=0
   name=boot.add_firewall(54321)
   command=run.call_args.args[0][-1]
   self.assertIn('-LocalPort 54321',command)
   self.assertIn('-LocalAddress 192.168.1.2 -RemoteAddress 192.168.1.1',command)
   boot.remove_firewall(name)
   self.assertIn("Remove-NetFirewallRule -Name '"+name+"'",run.call_args.args[0][-1])

 def test_non_admin_fails_before_any_firewall_change(self):
  with patch.object(boot.os,'name','nt'),patch.object(boot.ctypes,'windll',create=True) as win,patch.object(boot.subprocess,'run') as run:
   win.shell32.IsUserAnAdmin.return_value=False
   with self.assertRaisesRegex(RuntimeError,'Yonetici'):boot.add_firewall(54321)
   run.assert_not_called()

if __name__=='__main__':unittest.main()
