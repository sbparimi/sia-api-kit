#!/usr/bin/env python3
"""SIA Library auth training sandbox. Synthetic credentials, loopback only, no dependencies. Port 8767."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import RLock
import json,base64,secrets
LOCK=RLock()
API_KEY='lib-key-5f2a';BASIC=('svc-reader','reader-pass');BEARER='lib-bearer-9c41'
CLIENTS={'client-reader':{'secret':'reader-secret','scopes':['books:read']},'client-admin':{'secret':'admin-secret','scopes':['books:read','books:write']}}
TOKENS={}
BOOKS=[{'bookId':'book-301','title':'Training Book 301'},{'bookId':'book-302','title':'Training Book 302'}]
def err(c,m):return c,{'error':{'code':m}}
def bearer(h):return h[7:] if h and h.startswith('Bearer ') else None
def route(method,path,hd,data):
 path=path.split('?')[0].rstrip('/') or '/'
 if method=='GET' and path=='/health':return 200,{'status':'ok','service':'SIA Library auth sandbox'}
 if method=='POST' and path=='/lab/reset':TOKENS.clear();return 200,{'status':'reset'}
 if method=='POST' and path=='/lab/expire':
  for t in TOKENS.values():t['expired']=True
  return 200,{'status':'all tokens expired'}
 if method=='GET' and path=='/auth/apikey/books':
  k=hd.get('X-API-Key')
  if not k:return err(401,'MISSING_CREDENTIALS')
  return (200,{'books':BOOKS}) if k==API_KEY else err(401,'INVALID_CREDENTIALS')
 if method=='GET' and path=='/auth/basic/books':
  a=hd.get('Authorization','')
  if not a.startswith('Basic '):return err(401,'MISSING_CREDENTIALS')
  try:u,p=base64.b64decode(a[6:]).decode().split(':',1)
  except Exception:return err(401,'INVALID_CREDENTIALS')
  return (200,{'books':BOOKS}) if (u,p)==BASIC else err(401,'INVALID_CREDENTIALS')
 if method=='GET' and path=='/auth/bearer/books':
  t=bearer(hd.get('Authorization'))
  if not t:return err(401,'MISSING_CREDENTIALS')
  return (200,{'books':BOOKS}) if t==BEARER else err(401,'INVALID_CREDENTIALS')
 if method=='POST' and path=='/oauth/token':
  if not isinstance(data,dict) or data.get('grant_type')!='client_credentials':return err(400,'UNSUPPORTED_GRANT_TYPE')
  c=CLIENTS.get(data.get('client_id'))
  if not c or c['secret']!=data.get('client_secret'):return err(401,'INVALID_CLIENT')
  want=(data.get('scope') or ' '.join(c['scopes'])).split()
  if any(s not in c['scopes'] for s in want):return err(400,'INVALID_SCOPE')
  tok='tok-'+secrets.token_hex(6);TOKENS[tok]={'scopes':want,'expired':False}
  return 200,{'access_token':tok,'token_type':'Bearer','expires_in':60,'scope':' '.join(want)}
 if path in('/auth/oauth/books','/auth/oauth/loans'):
  need='books:read' if method=='GET' and path.endswith('books') else 'books:write' if method=='POST' and path.endswith('loans') else None
  if not need:return err(404,'ROUTE_NOT_FOUND')
  t=bearer(hd.get('Authorization'))
  if not t:return err(401,'MISSING_CREDENTIALS')
  info=TOKENS.get(t)
  if not info:return err(401,'INVALID_TOKEN')
  if info['expired']:return err(401,'TOKEN_EXPIRED')
  if need not in info['scopes']:return err(403,'INSUFFICIENT_SCOPE')
  return (200,{'books':BOOKS}) if need=='books:read' else (201,{'loanId':'loan-9001','status':'active'})
 return err(404,'ROUTE_NOT_FOUND')
class H(BaseHTTPRequestHandler):
 def go(self):
  try:
   n=int(self.headers.get('Content-Length','0'));raw=self.rfile.read(n);data=json.loads(raw) if raw else None
  except ValueError:self.reply(400,{'error':{'code':'INVALID_JSON'}});return
  with LOCK:s,b=route(self.command,self.path,dict(self.headers),data)
  self.reply(s,b)
 def reply(self,s,b):
  raw=json.dumps(b,indent=2).encode();self.send_response(s);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 do_GET=go;do_POST=go
if __name__=='__main__':
 print('SIA Library auth sandbox: http://127.0.0.1:8767 (local only; Ctrl+C stops)',flush=True)
 ThreadingHTTPServer(('127.0.0.1',8767),H).serve_forever()
