import json, unittest
from http.client import HTTPConnection
from annotation_listener import AnnotationListener

class ListenerTest(unittest.TestCase):
    def test_valid_batch_is_forwarded_and_accepted(self):
        received=[]; listener=AnnotationListener(lambda dataset, items: received.append((dataset,items)),port=0).start(); port=listener.server.server_address[1]
        try:
            c=HTTPConnection('127.0.0.1',port,timeout=3); payload=json.dumps({'dataset_id':'123','items':[{'image_path':'C:/image.png'}]}).encode(); c.request('POST','/api/annotation/batch',payload,{'Content-Type':'application/json','Content-Length':str(len(payload))}); r=c.getresponse(); body=json.loads(r.read()); self.assertEqual(r.status,202); self.assertTrue(body['success']); self.assertEqual(received[0][0],'123')
        finally: listener.stop()
    def test_invalid_payload_is_rejected(self):
        listener=AnnotationListener(lambda *_: None,port=0).start(); port=listener.server.server_address[1]
        try:
            c=HTTPConnection('127.0.0.1',port,timeout=3); payload=b'{}'; c.request('POST','/api/annotation/batch',payload,{'Content-Length':'2'}); self.assertEqual(c.getresponse().status,400)
        finally: listener.stop()
if __name__=='__main__': unittest.main()
