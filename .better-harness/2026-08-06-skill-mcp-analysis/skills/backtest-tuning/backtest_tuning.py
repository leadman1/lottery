"""
回测参数调优脚本 - 封装网格搜索流程

使用方法:
    python scripts/backtest_tuning.py --league K1 --strategy value_bet --param confidence_threshold 0.5 0.55 0.6 0.65 0.7

输出:
    - 控制台对比表格
    - CSV格式结果文件
"""
import sys
import os
import argparse
import logging
from datetime import date
from pathlib import Path
from typing import List, Dict, Any

# 添加backend路径
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.services.backtest.core.config import BacktestConfig, FilterConfig
from app.services.backtest.core.engine import BacktestCore

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description='回测参数调优工具')
    parser.add_argument('--league', required=True, help='联赛代码 (K1, K2, SWE, NOR, UCL, UEL)')
    parser.add_argument('--strategy', required=True, help='策略名称 (value_bet, cold_surprise, win_draw_win)')
    parser.add_argument('--param', required=True, help='参数名', dest='param_name')
    parser.add_argument('--values', required=True, nargs='+', type=float, help='参数值列表')
    parser.add_argument('--start-date', default='2026-01-01', help='开始日期 YYYY-MM-DD')
    parser.add_argument('--end-date', default='2026-08-01', help='结束日期 YYYY-MM-DD')
    parser.add_argument('--output', default='csv', choices=['csv', 'json'], help='输出格式')
    parser.add_argument('--output-dir', default='results', help='输出目录')
    return parser.parse_args()


def run_tuning(league: str, strategy: str, param_name: str, values: List[float],
               start_date: str, end_date: str, output_dir: str) -> List[Dict[str, Any]]:
    """执行参数调优"""
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 构建参数网格
    param_grid = {param_name: values}
    
    # 创建基础配置
    config = BacktestConfig(
        league=league,
        strategy=strategy,
        start_date=date.fromisoformat(start_date),
        end_date=date.fromisoformat(end_date),
        data_source="history_db",
        predictor="v3_fusion",
        filters=[
            FilterConfig(name="odds_range", enabled=True, params={"min_odds": 1.5, "max_odds": 3.5}),
        ],
        evaluators=["hit_rate", "roi"],
        stake_amount=100.0,
    )
    
    # 创建回测引擎
    engine = BacktestCore(config)
    
    # 执行网格搜索
    logger.info(f"开始参数调优: {param_name} = {values}")
    results = engine.run_grid_search(param_grid)
    
    return results


def format_results(results: List, output_format: str) -> str:
    """格式化结果输出"""
    
    if not results:
        return "无结果"
    
    # 收集所有结果
    rows = []
    for r in results:
        params = r.metrics.get('params', {})
        hit_rate = r.metrics.get('hit_rate', {})
        roi = r.metrics.get('roi', {})
        
        row = {
            'param_value': params.get('confidence_threshold', params.get('value_threshold', 'N/A')),
            'total_matches': r.total_matches,
            'traded': r.traded_matches,
            'won': r.won_trades,
            'lost': r.lost_trades,
            'win_rate': hit_rate.get('win_rate', 0),
            'roi': roi.get('roi', 0),
        }
        rows.append(row)
    
    # 按命中率排序
    rows.sort(key=lambda x: x['win_rate'], reverse=True)
    
    # 格式化输出
    if output_format == 'csv':
        lines = ["param_value,total_matches,traded,won,lost,win_rate,roi"]
        for row in rows:
            lines.append(f"{row['param_value']},{row['total_matches']},{row['traded']},{row['won']},{row['lost']},{row['win_rate']:.4f},{row['roi']:.4f}")
        return '\n'.join(lines)
    else:
        # 表格格式
        header = f"{'参数值':>12} | {'交易数':>6} | {'胜':>4} | {'负':>4} | {'命中率':>8} | {'ROI':>8} | {'推荐':<4}"
        separator = "-" * 70
        lines = ["参数调优结果对比", separator, header, separator]
        
        for i, row in enumerate(rows):
            rec = "★" if i == 0 else ""
            lines.append(
                f"{row['param_value']:>12.2f} | "
                f"{row['traded']:>6} | "
                f"{row['won']:>4} | "
                f"{row['lost']:>4} | "
                f"{row['win_rate']:>7.1%} | "
                f"{row['roi']:>+7.2%} | "
                f"{rec:<4}"
            )
        
        lines.append(separator)
        
        # 最优参数
        best = rows[0]
        lines.append(f"最优参数: {param_name}={best['param_value']:.2f} (命中率{best['win_rate']:.1%}, ROI{best['roi']:+.2%})")
        
        return '\n'.join(lines)


if __name__ == "__main__":
    args = parse_args()
    
    results = run_tuning(
        league=args.league,
        strategy=args.strategy,
        param_name=args.param_name,
        values=args.values,
        start_date=args.start_date,
        end_date=args.end_date,
        output_dir=args.output_dir,
    )
    
    # 输出结果
    output = format_results(results, args.output)
    print(output)
    
    # 保存到文件
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{args.output_dir}/backtest_tuning_{args.league}_{args.strategy}_{timestamp}.csv"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(format_results(results, 'csv'))
    
    logger.info(f"结果已保存到: {filename}")
