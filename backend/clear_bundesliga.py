# -*- coding: utf-8 -*-
import sqlite3
conn = sqlite3.connect('football_prediction_v2.db')
c = conn.cursor()

# 先清空德甲数据
c.execute("DELETE FROM league_match WHERE league_code='BUNDESLIGA'")
print('已清空德甲旧数据: {} 条'.format(c.rowcount))
conn.commit()
conn.close()
print('准备重新导入')
