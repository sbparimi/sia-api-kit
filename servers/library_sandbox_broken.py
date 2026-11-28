#!/usr/bin/env python3
"""SIA Library training sandbox. Synthetic data, loopback only, no dependencies."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import RLock
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import json,re
LOCK=RLock(); NOW=datetime(2026,1,1,tzinfo=timezone.utc)
USERS={f'member-{i}':{'memberId':f'member-{i}','status':'inactive' if i==102 else 'active'} for i in [101,102,103,104,105]}
BOOKS={'book-201':{'bookId':'book-201','title':'API Quality in Practice'},'book-202':{'bookId':'book-202','title':'Reliable Services'}}
for i in range(301,310):BOOKS[f'book-{i}']={'bookId':f'book-{i}','title':f'Training Book {i}'}
LOANS={};COUNTER=0
def reset():
 global LOANS,COUNTER
 LOANS={}; COUNTER=0
 pairs=[('member-105','book-202')]+[('member-103',f'book-{i}') for i in range(302,305)]+[('member-104',f'book-{i}') for i in range(305,310)]
 for n,(m,b) in enumerate(pairs,1):LOANS[f'seed-{n:03d}']={'loanId':f'seed-{n:03d}','memberId':m,'bookId':b,'days':14,'status':'active','borrowedAt':'2026-01-01T00:00:00Z','dueAt':'2026-01-15T00:00:00Z','returnedAt':None}
reset()
def active(m):return sum(l['memberId']==m and l['status']=='active' for l in LOANS.values())
def available(b):return not any(l['bookId']==b and l['status']=='active' for l in LOANS.values())
def book(b):return dict(BOOKS[b],available=available(b))
def user(m):return dict(USERS[m],activeLoans=active(m))
def route(method,path,data):
 global COUNTER
 path=path.split('?')[0].rstrip('/') or '/'
 def err(code,msg):return code,{'error':{'code':msg}}
 if method=='GET' and path=='/health':return 200,{'status':'ok','service':'SIA Library training sandbox','contractVersion':'1.1.0','clock':'2026-01-01T00:00:00Z'}
 if method=='POST' and path=='/lab/reset':
  reset();return 200,{'status':'reset','contractVersion':'1.1.0'}
 if method=='GET' and path=='/users':return 200,{'users':[user(m) for m in USERS]}
 if method=='GET' and path.startswith('/users/'):
  m=path[7:];return (200,user(m)) if m in USERS else err(404,'MEMBER_NOT_FOUND')
 if method=='GET' and path=='/books':return 200,{'books':[book(b) for b in BOOKS]}
 if method=='GET' and path.startswith('/books/'):
  b=path[7:];return (200,book(b)) if b in BOOKS else err(404,'BOOK_NOT_FOUND')
 if method=='GET' and path=='/loans':return 200,{'loans':list(LOANS.values())}
 if method=='POST' and path=='/loans':
  if not isinstance(data,dict):return err(400,'INVALID_JSON_OBJECT')
  days=data.get('days')
  if type(days) is not int or not 1<=days<=28:return err(400,'INVALID_LOAN_DAYS')
  if not isinstance(data.get('memberId'),str) or not isinstance(data.get('bookId'),str):return err(400,'INVALID_IDENTIFIER')
  m,b=data['memberId'],data['bookId']
  if m not in USERS:return err(404,'MEMBER_NOT_FOUND')
  if b not in BOOKS:return err(404,'BOOK_NOT_FOUND')
  if USERS[m]['status']!='active':return err(403,'MEMBER_INACTIVE')
  if not available(b):return err(409,'BOOK_UNAVAILABLE')
  if active(m)>=5:return err(409,'MEMBER_LOAN_LIMIT')
  COUNTER+=1;lid=f'loan-{COUNTER:04d}'
  LOANS[lid]={'loanId':lid,'memberId':m,'bookId':b,'days':days,'status':'active','borrowedAt':'2026-01-01T00:00:00Z','dueAt':(NOW+timedelta(days=days+1)).isoformat().replace('+00:00','Z'),'returnedAt':None}
  return 201,deepcopy(LOANS[lid])
 match=re.fullmatch('/loans/([^/]+)(/return)?',path)
 if match:
  lid,ret=match.groups()
  if lid not in LOANS:return err(404,'LOAN_NOT_FOUND')
  if method=='GET' and not ret:return 200,deepcopy(LOANS[lid])
  if method=='POST' and ret:
   if LOANS[lid]['status']=='returned':return err(409,'LOAN_ALREADY_RETURNED')
   LOANS[lid].update(status='returned',returnedAt='2026-01-01T00:00:00Z');return 200,deepcopy(LOANS[lid])
 return err(404,'ROUTE_NOT_FOUND')
class Handler(BaseHTTPRequestHandler):
 def handle_request(self):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n>65536:self.reply(413,{'error':{'code':'BODY_TOO_LARGE'}});return
   raw=self.rfile.read(n);data=json.loads(raw) if raw else None
  except (ValueError,UnicodeDecodeError):self.reply(400,{'error':{'code':'INVALID_JSON'}});return
  with LOCK:status,body=route(self.command,self.path,data)
  self.reply(status,body)
 def reply(self,status,body):
  raw=json.dumps(body,indent=2).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 do_GET=handle_request;do_POST=handle_request
if __name__=='__main__':
 print('SIA Library training sandbox: http://127.0.0.1:8766 (local only; Ctrl+C stops)',flush=True)
 ThreadingHTTPServer(('127.0.0.1',8766),Handler).serve_forever()
