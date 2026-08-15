import sys
sys.path.insert(0, '.')
from app.database import SessionLocal
from sqlalchemy import inspect

db = SessionLocal()
inspector = inspect(db.get_bind())

print('=' * 60)
print('football_prediction_v2.db Database Schema')
print('=' * 60)

tables = inspector.get_table_names()
for table_name in tables:
    print(f'\n[{table_name}]')
    columns = inspector.get_columns(table_name)
    for col in columns:
        print(f'   - {col["name"]}: {col["type"]}')
    
    # 统计记录数
    from sqlalchemy import text
    try:
        result = db.execute(text(f'SELECT COUNT(*) FROM {table_name}'))
        count = result.fetchone()[0]
        print(f'   Records: {count}')
    except:
        pass

db.close()
