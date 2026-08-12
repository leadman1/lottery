


"""
获取预测计算规则列表
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db

router = APIRouter(prefix="/predictions", tags=["预测分析"])

@router.get("/rules")
def get_prediction_rules(db: Session = Depends(get_db)):
    """获取所有预测计算规则"""
    import sqlite3
    
    conn = sqlite3.connect('football_prediction_v2.db')
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT category, rule_key, rule_name, formula, description, config_value, is_active
        FROM prediction_rules
        WHERE is_active = 1
        ORDER BY category, id
    """)
    
    rules = cursor.fetchall()
    conn.close()
    
    # 按分类组织
    categories = {}
    for r in rules:
        cat, key, name, formula, desc, config, active = r
        if cat not in categories:
            categories[cat] = []
        categories[cat].append({
            "key": key,
            "name": name,
            "formula": formula,
            "description": desc,
            "config_value": config,
        })
    
    return {
        "success": True,
        "categories": categories,
        "total": len(rules),
    }
