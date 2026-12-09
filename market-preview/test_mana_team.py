import os, tempfile, unittest, threading, json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

TEMP=tempfile.TemporaryDirectory()
os.environ['DATA_DIR']=TEMP.name
os.environ['ADMIN_PASSWORD']='test-only-owner-password'
import server
import mana_team as team

class TeamTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  server.init()
  cls.http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
  cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start()
  cls.base='http://127.0.0.1:'+str(cls.http.server_port)
 @classmethod
 def tearDownClass(cls):
  cls.http.shutdown();cls.http.server_close();cls.thread.join();TEMP.cleanup()
 def req(self,path,data=None,cookie=None,expected=200):
  headers={}
  if cookie:headers['Cookie']=cookie
  if data is not None:headers.update({'Content-Type':'application/json','X-GID-Request':'1'})
  req=Request(self.base+path,data=None if data is None else json.dumps(data).encode(),headers=headers)
  try:r=urlopen(req,timeout=15)
  except HTTPError as ex:r=ex
  with r:
   self.assertEqual(r.code,expected,path)
   return json.load(r), (r.headers.get('Set-Cookie') or '').split(';')[0]
 def test_roles_invites_and_audit(self):
  _,owner=self.req('/api/login',{'login':'admin','password':'test-only-owner-password'})
  _,user=self.req('/api/register',{'login':'buyer','name':'Покупатель','password':'test-only-user-password'})
  self.req('/api/admin/team',cookie=user,expected=403)
  self.req('/api/admin/team/invite',{},user,403)
  inv,_=self.req('/api/admin/team/invite',{},owner)
  d={'token':inv['token'],'login':'mod1','name':'Модератор','password':'test-only-mod-password'}
  result,mod=self.req('/api/team/accept',d,expected=201)
  uid=result['user']['id']
  self.assertEqual(result['user']['role'],'moderator')
  self.req('/api/team/accept',{**d,'login':'mod2'},expected=400)
  page,_=self.req('/api/admin',cookie=mod)
  self.assertEqual(set(page['permissions']),set(team.DEFAULT))
  self.assertEqual(page['users'],[])
  self.req('/api/admin/team',cookie=mod,expected=403)
  self.req('/api/admin/team/rights',{'id':uid,'permissions':['delete']},mod,403)
  self.req('/api/admin/storage/backup',cookie=mod,expected=403)
  listing,_=self.req('/api/listings',{'title':'Тестовое объявление','category':server.CATS[0],'district':server.DISTRICTS[0],'locality':'Элиста','price':100,'description':'Тестовое описание','contact':'test','consent':True},user,201)
  lid=listing['id']
  self.req('/api/admin/delete',{'id':lid},mod,403)
  self.req('/api/admin/block',{'id':1,'blocked':True},mod,403)
  self.req('/api/admin/moderate',{'id':lid,'status':'archived','reason':''},mod,403)
  self.req('/api/admin/edit',{'id':lid,'title':'Новое название','category':server.CATS[0],'district':server.DISTRICTS[0],'locality':'Элиста','price':150,'description':'Новое описание товара'},mod)
  self.req('/api/admin/moderate',{'id':lid,'status':'active','reason':''},mod)
  data,_=self.req('/api/listing/'+str(lid))
  self.assertEqual(data['price'],150)
  self.req('/api/report',{'id':lid,'reason':'Тест жалобы'},user)
  page,_=self.req('/api/admin',cookie=mod)
  self.req('/api/admin/report',{'id':page['reports'][0]['id']},mod)
  self.req('/api/admin/team/rights',{'id':uid,'permissions':['reject']},owner)
  self.req('/api/admin/moderate',{'id':lid,'status':'active','reason':''},mod,403)
  self.req('/api/admin/moderate',{'id':lid,'status':'rejected','reason':'Тест'},mod)
  self.req('/api/admin/team/revoke',{'id':uid},owner)
  self.req('/api/admin',cookie=mod,expected=403)
  self.req('/api/login',{'login':'mod1','password':'test-only-mod-password'},expected=401)
  j,_=self.req('/api/admin/team',cookie=owner)
  actions={x['action'] for x in j['audit']}
  self.assertTrue({'invite.create','invite.accept','listing.edit','listing.active','listing.rejected','report.close','team.rights','team.revoke'}<=actions)
  self.assertFalse(j['members'])

if __name__=='__main__':unittest.main()
