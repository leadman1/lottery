import sys
sys.path.insert(0, '.')
from app.database import SessionLocal
from sqlalchemy import inspect

db = SessionLocal()
inspector = inspect(db.get_bind())
print('=== predictions 表的列 ===')
for col in inspector.get_columns('predictions'):
    print(col['name'])
db.close()
