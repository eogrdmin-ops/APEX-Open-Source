"""Local, human-controlled handoff receipt demonstration. No network or agent execution."""
import sqlite3, hashlib, json

class Ledger:
    def __init__(self, path=':memory:'):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, digest TEXT NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL)')
    def submit(self, task_id, description):
        if not task_id or not description: raise ValueError('Required fields')
        payload=json.dumps({'id':task_id,'description':description},sort_keys=True,ensure_ascii=False)
        digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.db:
            result=self.db.execute('INSERT INTO tasks VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING',(task_id,digest,payload,'pending'))
            if result.rowcount == 0:
                row=self.db.execute('SELECT digest FROM tasks WHERE id=?',(task_id,)).fetchone()
                if row[0]!=digest: raise ValueError('Conflicting task ID')
                return 'duplicate'
        return 'pending'
    def decision(self, task_id, approve):
        if type(approve) is not bool: raise ValueError('Explicit human decision required')
        with self.db:
            res=self.db.execute('UPDATE tasks SET state=? WHERE id=? AND state=?',('approved' if approve else 'rejected',task_id,'pending'))
            if res.rowcount!=1: raise ValueError('No pending task')
    def receipt(self, task_id):
        row=self.db.execute('SELECT digest,payload,state FROM tasks WHERE id=?',(task_id,)).fetchone()
        if row is None: raise KeyError(task_id)
        return {'sha256':row[0], 'task':json.loads(row[1]), 'state':row[2]}
    def close(self): self.db.close()
