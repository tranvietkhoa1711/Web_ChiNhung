import json, sqlite3, uuid
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
ROOT=Path(__file__).resolve().parent; STATIC=ROOT/'static'; DB=ROOT/'app.db'
def connect():
 d=sqlite3.connect(DB); d.row_factory=sqlite3.Row; return d
def seed():
 with connect() as d:
  d.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,role TEXT,level TEXT,password TEXT);CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY,name TEXT,level TEXT,schedule TEXT,code TEXT UNIQUE,teacher_id INTEGER,meet_url TEXT DEFAULT '');CREATE TABLE IF NOT EXISTS enrollments(user_id INTEGER,class_id INTEGER,UNIQUE(user_id,class_id));CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY,level TEXT,session_order INTEGER DEFAULT 1,title TEXT,content TEXT,media_url TEXT,created_at TEXT);CREATE TABLE IF NOT EXISTS lesson_releases(lesson_id INTEGER,class_id INTEGER,UNIQUE(lesson_id,class_id));CREATE TABLE IF NOT EXISTS assignments(id INTEGER PRIMARY KEY,title TEXT,description TEXT,due_at TEXT,duration INTEGER,anti_cheat INTEGER,questions TEXT,created_at TEXT);CREATE TABLE IF NOT EXISTS assignment_classes(assignment_id INTEGER,class_id INTEGER,UNIQUE(assignment_id,class_id));CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY,assignment_id INTEGER,user_id INTEGER,answers TEXT,score REAL,status TEXT,feedback TEXT,tab_switches INTEGER DEFAULT 0,submitted_at TEXT,UNIQUE(assignment_id,user_id));CREATE TABLE IF NOT EXISTS review_decks(id INTEGER PRIMARY KEY,title TEXT,level TEXT,mode TEXT,items TEXT,created_at TEXT);CREATE TABLE IF NOT EXISTS session_summaries(id INTEGER PRIMARY KEY,class_id INTEGER,session_date TEXT,title TEXT,vocab TEXT,grammar TEXT,notes TEXT,created_at TEXT);CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY,class_id INTEGER,session_date TEXT,user_id INTEGER,status TEXT,note TEXT,UNIQUE(class_id,session_date,user_id));''')
  cols=[r['name'] for r in d.execute('PRAGMA table_info(lessons)')]
  if 'class_id' in cols:
   old=[dict(r) for r in d.execute('SELECT l.*,c.level FROM lessons l JOIN classes c ON c.id=l.class_id')]
   d.execute('ALTER TABLE lessons RENAME TO lessons_legacy')
   d.execute('CREATE TABLE lessons(id INTEGER PRIMARY KEY,level TEXT,session_order INTEGER DEFAULT 1,title TEXT,content TEXT,media_url TEXT,created_at TEXT)')
   d.execute('CREATE TABLE IF NOT EXISTS lesson_releases(lesson_id INTEGER,class_id INTEGER,UNIQUE(lesson_id,class_id))')
   for l in old:
    d.execute('INSERT INTO lessons(id,level,session_order,title,content,media_url,created_at) VALUES(?,?,?,?,?,?,?)',(l['id'],l['level'],l['session_order'],l['title'],l['content'],l['media_url'],l['created_at']))
    if l['is_published']:d.execute('INSERT OR IGNORE INTO lesson_releases VALUES(?,?)',(l['id'],l['class_id']))
   d.execute('DROP TABLE lessons_legacy')
  if d.execute('SELECT COUNT(*) FROM users').fetchone()[0]:
   if not d.execute("SELECT 1 FROM lessons WHERE level='Mẫu giáo'").fetchone():d.execute("INSERT INTO lessons(level,session_order,title,content,media_url,created_at) VALUES('Mẫu giáo',1,'Colors & Songs','Red, blue, yellow · vừa hát vừa học.','',?)",(datetime.now().isoformat(timespec='minutes'),))
   if not d.execute("SELECT 1 FROM lessons WHERE level='Cấp 3'").fetchone():d.execute("INSERT INTO lessons(level,session_order,title,content,media_url,created_at) VALUES('Cấp 3',1,'Reading & Writing Skills','Luyện đọc hiểu và viết câu.','',?)",(datetime.now().isoformat(timespec='minutes'),))
   if not d.execute('SELECT COUNT(*) FROM review_decks').fetchone()[0]: seed_decks(d)
   return
  d.executemany('INSERT INTO users VALUES(?,?,?,?,?,?)',[(1,'Cô Nhung','co.nhung@web.vn','teacher','Giáo viên','demo'),(2,'Bé An','be.an@web.vn','student','Cấp 1','demo'),(3,'Minh Khôi','minh.khoi@web.vn','student','Cấp 2','demo'),(4,'Gia Hân','gia.han@web.vn','student','Cấp 3','demo'),(5,'Bảo Ngọc','bao.ngoc@web.vn','student','Cấp 1','demo'),(6,'Tuấn Minh','tuan.minh@web.vn','student','Cấp 1','demo'),(7,'Khánh Linh','khanh.linh@web.vn','student','Cấp 2','demo')])
  cs=[(1,'MG - Vui học','Mẫu giáo','T7 09:00','ENG-MG1',1,'https://meet.google.com/nhung-maugiao'),(2,'Lớp 1A - Nhóm T2/4/6','Cấp 1','T2, T4, T6 · 17:00','ENG-C1A',1,'https://meet.google.com/nhung-lop1a'),(3,'Lớp 1B - Nhóm T3/5/7','Cấp 1','T3, T5, T7 · 18:00','ENG-C1B',1,'https://meet.google.com/nhung-lop1b'),(4,'Lớp 2A - Cơ bản','Cấp 2','T2, T5 · 18:30','ENG-C2A',1,'https://meet.google.com/nhung-lop2a'),(5,'Lớp 2B - Nâng cao','Cấp 2','T4, T7 · 19:00','ENG-C2B',1,'https://meet.google.com/nhung-lop2b'),(6,'Cấp 3 - Ôn thi','Cấp 3','CN 09:00','ENG-C3A',1,'https://meet.google.com/nhung-cap3')]
  d.executemany('INSERT INTO classes VALUES(?,?,?,?,?,?,?)',cs)
  for uid,cid in [(2,2),(5,2),(6,3),(2,3),(3,4),(7,5),(4,6)]: d.execute('INSERT INTO enrollments VALUES(?,?)',(uid,cid))
  now=datetime.now().isoformat(timespec='minutes'); due=(datetime.now()+timedelta(days=5)).isoformat(timespec='minutes')
  lessons=[('Cấp 1',1,'Chào hỏi & giới thiệu','Hello, goodbye, name, friend.','https://www.youtube.com/results?search_query=english+greetings+kids'),('Cấp 1',2,'My classroom','Book, pencil, ruler, desk.',''),('Cấp 1',3,'Từ vựng màu sắc','Red, blue, yellow, green.',''),('Cấp 2',1,'Grammar: To be','Ôn am/is/are và viết câu đơn giản.',''),('Cấp 2',2,'Daily vocabulary','Homework, classmate, ready, practice.',''),('Mẫu giáo',1,'Colors & Songs','Red, blue, yellow · vừa hát vừa học.',''),('Mẫu giáo',2,'Animals','Cat, dog, bird · nhận biết con vật.',''),('Cấp 3',1,'Reading & Writing Skills','Luyện đọc hiểu và viết câu.','')]
  d.executemany('INSERT INTO lessons(level,session_order,title,content,media_url,created_at) VALUES(?,?,?,?,?,?)',[(level,n,title,content,url,now) for level,n,title,content,url in lessons])
  for lid,cid in [(1,2),(1,3),(2,2),(4,4)]:d.execute('INSERT INTO lesson_releases VALUES(?,?)',(lid,cid))
  defs=[('Warm-up: Greetings','Chọn đáp án đúng.',2,[{'type':'choice','text':'Choose the correct greeting:','options':['Good morning','Good night','Goodbye'],'answer':'Good morning'},{'type':'choice','text':"What is the plural of 'cat'?",'options':['cates','cats','cat'],'answer':'cats'}]),('Grammar check: To be','Điền từ phù hợp.',4,[{'type':'fill','text':'Complete: She ___ a student.','answer':'is'},{'type':'choice','text':"Choose the opposite of 'big'.",'options':['small','tall','long'],'answer':'small'}]),('Writing: About me','Viết vài câu giới thiệu bản thân.',6,[{'type':'essay','text':'Write 2–3 sentences introducing yourself in English.'}])]
  for title,desc,cid,qs in defs:
   cur=d.execute('INSERT INTO assignments(title,description,due_at,duration,anti_cheat,questions,created_at) VALUES(?,?,?,?,?,?,?)',(title,desc,due,10,1,json.dumps(qs,ensure_ascii=False),now)); d.execute('INSERT INTO assignment_classes VALUES(?,?)',(cur.lastrowid,cid))
  d.execute('INSERT INTO assignment_classes VALUES(1,3)')
  d.execute("INSERT INTO submissions(assignment_id,user_id,answers,score,status,feedback,tab_switches,submitted_at) VALUES(1,2,?,10,'submitted','',0,?)",(json.dumps(['Good morning','cats']),now)); d.execute("INSERT INTO submissions(assignment_id,user_id,answers,score,status,feedback,tab_switches,submitted_at) VALUES(3,4,? ,NULL,'pending','',0,?)",(json.dumps(['My name is Gia Han.']),now)); seed_decks(d)
  d.executemany('INSERT INTO session_summaries(class_id,session_date,title,vocab,grammar,notes,created_at) VALUES(?,?,?,?,?,?,?)',[(2,datetime.now().date().isoformat(),'Greetings & Introductions','hello, goodbye, name, friend','My name is… / What is your name?','Luyện chào hỏi theo cặp.',now),(3,datetime.now().date().isoformat(),'Classroom words','book, pencil, ruler, desk','This is a… / I have a…','Ôn từ bằng tranh và đồ vật thật.',now),(4,datetime.now().date().isoformat(),'To be: am / is / are','homework, classmate, ready','I am… / She is… / They are…','Nhớ chọn động từ phù hợp với chủ ngữ.',now)])
def seed_decks(d):
 now=datetime.now().isoformat(timespec='minutes')
 decks=[('Mẫu giáo & Cấp 1 — Animals & Colors','Mẫu giáo / Cấp 1','picture_flashcard',[{'emoji':'🍎','word':'Apple','meaning':'Quả táo'},{'emoji':'🐱','word':'Cat','meaning':'Con mèo'},{'emoji':'🐶','word':'Dog','meaning':'Con chó'},{'emoji':'☀️','word':'Sun','meaning':'Mặt trời'},{'emoji':'🚌','word':'Bus','meaning':'Xe buýt'}]),('Cấp 2 — Daily Vocabulary','Cấp 2','vocab_flashcard',[{'word':'homework','phonetic':'/ˈhəʊmwɜːk/','meaning':'bài tập về nhà','example':'I do my homework after school.'},{'word':'library','phonetic':'/ˈlaɪbrəri/','meaning':'thư viện','example':'She reads books in the library.'},{'word':'excited','phonetic':'/ɪkˈsaɪtɪd/','meaning':'hào hứng','example':'We are excited about the trip.'},{'word':'practice','phonetic':'/ˈpræktɪs/','meaning':'luyện tập','example':'Practice English every day.'}]),('Cấp 2/3 — To be & Fill the blank','Cấp 2 / Cấp 3','fill_blank',[{'text':'She ___ my best friend.','answer':'is'},{'text':'They ___ playing football.','answer':'are'},{'text':'I ___ ready for the lesson.','answer':'am'}]),('Cấp 2/3 — Sắp xếp câu','Cấp 2 / Cấp 3','unscramble',[{'words':['usually','I','read','after school'],'answer':'I usually read after school.'},{'words':['English','studies','She','every day'],'answer':'She studies English every day.'},{'words':['to','want','We','learn'],'answer':'We want to learn.'}]),('Cấp 2/3 — Nối từ với nghĩa','Cấp 2 / Cấp 3','matching',[{'word':'careful','meaning':'cẩn thận'},{'word':'improve','meaning':'cải thiện'},{'word':'journey','meaning':'chuyến đi'},{'word':'friendly','meaning':'thân thiện'}])]
 for title,level,mode,items in decks:d.execute('INSERT INTO review_decks(title,level,mode,items,created_at) VALUES(?,?,?,?,?)',(title,level,mode,json.dumps(items,ensure_ascii=False),now))
def obj(r): return dict(r) if r else None
class H(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def sendj(self,x,st=200):
  b=json.dumps(x,ensure_ascii=False).encode(); self.send_response(st); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def body(self): return json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))).decode() or '{}')
 def do_GET(self):
  p=urlparse(self.path); path=p.path
  if path.startswith('/api/'):
   if path=='/api/health': return self.sendj({'ok':True})
   if path=='/api/bootstrap':
    uid=int(parse_qs(p.query).get('user_id',['0'])[0])
    with connect() as d:
     user=obj(d.execute('SELECT id,name,email,role,level FROM users WHERE id=?',(uid,)).fetchone())
     if not user:return self.sendj({'error':'user_not_found'},404)
     classes=[dict(r) for r in d.execute('SELECT c.*,COUNT(e.user_id) students FROM classes c LEFT JOIN enrollments e ON e.class_id=c.id GROUP BY c.id')]
     if user['role']=='student': classes=[c for c in classes if d.execute('SELECT 1 FROM enrollments WHERE user_id=? AND class_id=?',(uid,c['id'])).fetchone()]
     for c in classes:c['student_ids']=[r[0] for r in d.execute('SELECT user_id FROM enrollments WHERE class_id=?',(c['id'],))]
     lessons=[dict(r) for r in d.execute('SELECT * FROM lessons ORDER BY level,session_order,id')]
     for l in lessons:l['released_class_ids']=[r[0] for r in d.execute('SELECT class_id FROM lesson_releases WHERE lesson_id=?',(l['id'],))]
     if user['role']=='student':
      enrolled=[c['id'] for c in classes]; lessons=[dict(l, class_name=next((c['name'] for c in classes if c['id'] in l['released_class_ids']),'Class')) for l in lessons if any(cid in enrolled for cid in l['released_class_ids'])]
      lessons=[dict(l, class_name=', '.join(c['name'] for c in classes if c['id'] in l['released_class_ids'] and c['id'] in enrolled)) for l in lessons]
     assignments=[]
     for r in d.execute('SELECT a.* FROM assignments a ORDER BY a.id DESC'):
      a=dict(r); a['questions']=json.loads(a['questions']); csids=[x[0] for x in d.execute('SELECT class_id FROM assignment_classes WHERE assignment_id=?',(a['id'],))]; a['class_ids']=csids; a['class_names']=[x[0] for x in d.execute('SELECT name FROM classes WHERE id IN (%s)'%','.join('?'*len(csids)),csids)] if csids else []; a['class_name']=', '.join(a['class_names']); members=[dict(x) for x in d.execute('SELECT u.id user_id,u.name student_name,c.name class_name FROM enrollments e JOIN users u ON u.id=e.user_id JOIN classes c ON c.id=e.class_id WHERE e.class_id IN (%s)'%','.join('?'*len(csids)),csids)] if csids else []; a['submissions']=[dict(x) for x in d.execute('SELECT s.*,u.name student_name FROM submissions s JOIN users u ON u.id=s.user_id WHERE s.assignment_id=?',(a['id'],))]; a['missing_students']=[m for m in members if not any(s['user_id']==m['user_id'] for s in a['submissions'])]
      if user['role']=='student' and uid not in [m['user_id'] for m in members]:continue
      a['my_submission']=next((s for s in a['submissions'] if s['user_id']==uid),None); assignments.append(a)
     session_summaries=[dict(r) for r in d.execute('SELECT s.*,c.name class_name FROM session_summaries s JOIN classes c ON c.id=s.class_id ORDER BY s.id DESC')]
     attendance=[dict(r) for r in d.execute('SELECT a.*,u.name student_name FROM attendance a JOIN users u ON u.id=a.user_id ORDER BY a.session_date DESC')]
     review_decks=[dict(r) for r in d.execute('SELECT * FROM review_decks ORDER BY id')]
     for deck in review_decks: deck['items']=json.loads(deck['items'])
     students=[]
     for r in d.execute("SELECT id,name,email,level FROM users WHERE role='student'"):
      st=dict(r); st['class_names']=[x[0] for x in d.execute('SELECT c.name FROM classes c JOIN enrollments e ON e.class_id=c.id WHERE e.user_id=?',(st['id'],))]; subs=d.execute("SELECT score FROM submissions WHERE user_id=? AND score IS NOT NULL",(st['id'],)).fetchall(); st['submitted_count']=len(subs); st['avg_score']=round(sum(x[0] for x in subs)/len(subs),1) if subs else 0; students.append(st)
     return self.sendj({'user':user,'classes':classes,'lessons':lessons,'assignments':assignments,'students':students,'review_decks':review_decks,'session_summaries':session_summaries,'attendance':attendance})
  f=(STATIC/'index.html' if path=='/' else (STATIC/path.lstrip('/')).resolve())
  try:
   if not f.is_relative_to(STATIC.resolve()) or not f.is_file():raise Exception()
   b=f.read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8' if f.suffix=='.html' else 'text/css; charset=utf-8' if f.suffix=='.css' else 'application/javascript; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
  except:self.send_error(404)
 def do_POST(self):
  p=urlparse(self.path).path; x=self.body()
  try:
   with connect() as d:
    if p=='/api/login':
     u=obj(d.execute('SELECT id,name,email,role,level FROM users WHERE email=? AND password=?',(x.get('email'),x.get('password'))).fetchone()); return self.sendj({'user':u} if u else {'error':'Email hoặc mật khẩu chưa đúng'},200 if u else 401)
    if p=='/api/students':
     cur=d.execute("INSERT INTO users(name,email,role,level,password) VALUES(?,?,'student',?,?)",(x['name'],x['email'],x.get('level','Cấp 1'),x.get('password','demo'))); uid=cur.lastrowid
     for cid in x.get('class_ids',[]):d.execute('INSERT OR IGNORE INTO enrollments VALUES(?,?)',(uid,int(cid)))
     return self.sendj({'id':uid},201)
    if p.startswith('/api/students/') and p.endswith('/transfer'):
     uid=int(p.split('/')[-2]); d.execute('DELETE FROM enrollments WHERE user_id=?',(uid,)); d.execute('INSERT OR IGNORE INTO enrollments VALUES(?,?)',(uid,int(x['class_id']))); d.execute('UPDATE users SET level=(SELECT level FROM classes WHERE id=?) WHERE id=?',(int(x['class_id']),uid)); return self.sendj({'ok':True})
    if p.startswith('/api/students/') and p.endswith('/delete'):
     uid=int(p.split('/')[-2]); d.execute('DELETE FROM enrollments WHERE user_id=?',(uid,)); d.execute('DELETE FROM submissions WHERE user_id=?',(uid,)); d.execute("DELETE FROM users WHERE id=? AND role='student'",(uid,)); return self.sendj({'ok':True})
    if p=='/api/classes':
     code='ENG-'+uuid.uuid4().hex[:5].upper(); cur=d.execute('INSERT INTO classes(name,level,schedule,code,teacher_id,meet_url) VALUES(?,?,?,?,?,?)',(x['name'],x['level'],x.get('schedule',''),code,int(x.get('teacher_id',1)),x.get('meet_url',''))); return self.sendj({'id':cur.lastrowid,'code':code},201)
    if p.startswith('/api/classes/') and p.endswith('/meet'):
     cid=int(p.split('/')[-2]); d.execute('UPDATE classes SET meet_url=? WHERE id=?',(x.get('meet_url',''),cid)); return self.sendj({'ok':True})
    if p=='/api/attendance':
     cid=int(x['class_id']); date=x['session_date']; records=x.get('records',[])
     for rec in records:
      if rec.get('status') not in ('present','late','absent'): raise ValueError('Invalid attendance status')
      d.execute('INSERT INTO attendance(class_id,session_date,user_id,status,note) VALUES(?,?,?,?,?) ON CONFLICT(class_id,session_date,user_id) DO UPDATE SET status=excluded.status,note=excluded.note',(cid,date,int(rec['user_id']),rec['status'],rec.get('note','')))
     return self.sendj({'ok':True,'saved':len(records)})
    if p=='/api/session-summaries':
     cur=d.execute('INSERT INTO session_summaries(class_id,session_date,title,vocab,grammar,notes,created_at) VALUES(?,?,?,?,?,?,?)',(int(x['class_id']),x.get('session_date',''),x['title'],x.get('vocab',''),x.get('grammar',''),x.get('notes',''),datetime.now().isoformat(timespec='minutes'))); return self.sendj({'id':cur.lastrowid},201)
    if p=='/api/review-decks':
     cur=d.execute('INSERT INTO review_decks(title,level,mode,items,created_at) VALUES(?,?,?,?,?)',(x['title'],x.get('level','Cấp 1'),x['mode'],json.dumps(x['items'],ensure_ascii=False),datetime.now().isoformat(timespec='minutes'))); return self.sendj({'id':cur.lastrowid},201)
    if p=='/api/lessons':
     level=x.get('level','Cấp 1'); cur=d.execute('INSERT INTO lessons(level,session_order,title,content,media_url,created_at) VALUES(?,?,?,?,?,?)',(level,int(x.get('session_order',1)),x['title'],x.get('content',''),x.get('media_url',''),datetime.now().isoformat(timespec='minutes'))); lid=cur.lastrowid
     for cid in x.get('released_class_ids',[]):
      c=d.execute('SELECT level FROM classes WHERE id=?',(int(cid),)).fetchone()
      if not c or c['level']!=level:raise ValueError('Chọn lớp thuộc cùng cấp học')
      d.execute('INSERT OR IGNORE INTO lesson_releases VALUES(?,?)',(lid,int(cid)))
     return self.sendj({'id':lid},201)
    if p.startswith('/api/lessons/') and p.endswith('/release'):
     actor=d.execute("SELECT role FROM users WHERE id=?",(int(x.get('user_id',0)),)).fetchone()
     if not actor or actor['role']!='teacher': return self.sendj({'error':'Teacher access required'},403)
     lid=int(p.split('/')[-2]); cid=int(x['class_id']); lesson=d.execute('SELECT level FROM lessons WHERE id=?',(lid,)).fetchone(); c=d.execute('SELECT level FROM classes WHERE id=?',(cid,)).fetchone()
     if not lesson or not c:return self.sendj({'error':'Lesson or class not found'},404)
     if lesson['level']!=c['level']:return self.sendj({'error':'Class level mismatch'},400)
     if x.get('enabled'):d.execute('INSERT OR IGNORE INTO lesson_releases VALUES(?,?)',(lid,cid))
     else:d.execute('DELETE FROM lesson_releases WHERE lesson_id=? AND class_id=?',(lid,cid))
     return self.sendj({'ok':True})
    if p=='/api/classes/join':
     c=d.execute('SELECT id FROM classes WHERE code=?',(x['code'].upper(),)).fetchone()
     if not c:return self.sendj({'error':'Không tìm thấy mã lớp'},404)
     d.execute('INSERT OR IGNORE INTO enrollments VALUES(?,?)',(x['user_id'],c['id'])); return self.sendj({'ok':True})
    if p=='/api/assignments':
     cur=d.execute('INSERT INTO assignments(title,description,due_at,duration,anti_cheat,questions,created_at) VALUES(?,?,?,?,?,?,?)',(x['title'],x.get('description',''),x.get('due_at',''),int(x.get('duration',10)),int(bool(x.get('anti_cheat'))),json.dumps(x['questions'],ensure_ascii=False),datetime.now().isoformat(timespec='minutes')))
     for cid in x.get('class_ids',[x.get('class_id')]):d.execute('INSERT INTO assignment_classes VALUES(?,?)',(cur.lastrowid,int(cid)))
     return self.sendj({'id':cur.lastrowid},201)
    if p=='/api/submissions':
     aid=int(x['assignment_id']); qs=json.loads(d.execute('SELECT questions FROM assignments WHERE id=?',(aid,)).fetchone()[0]); answers=x.get('answers',[]); auto=0; needs=False
     for i,q in enumerate(qs):
      if q['type']=='essay':needs=True
      elif i<len(answers) and str(answers[i]).strip().casefold()==str(q['answer']).strip().casefold():auto+=1
     score=None if needs else round(auto/max(1,len(qs))*10,1); d.execute('INSERT INTO submissions(assignment_id,user_id,answers,score,status,feedback,tab_switches,submitted_at) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(assignment_id,user_id) DO UPDATE SET answers=excluded.answers,score=excluded.score,status=excluded.status,tab_switches=excluded.tab_switches,submitted_at=excluded.submitted_at',(aid,int(x['user_id']),json.dumps(answers,ensure_ascii=False),score,'pending' if needs else 'submitted','',int(x.get('tab_switches',0)),datetime.now().isoformat(timespec='minutes'))); return self.sendj({'score':score,'needs_grade':needs})
    if p.startswith('/api/submissions/') and p.endswith('/grade'):
     sid=int(p.split('/')[-2]); d.execute("UPDATE submissions SET score=?,status='graded',feedback=? WHERE id=?",(float(x['score']),x.get('feedback',''),sid)); return self.sendj({'ok':True})
   return self.sendj({'error':'Not found'},404)
  except Exception as e:return self.sendj({'error':str(e)},400)
if __name__=='__main__':seed(); print('Demo: http://localhost:8000',flush=True); ThreadingHTTPServer(('127.0.0.1',8000),H).serve_forever()
