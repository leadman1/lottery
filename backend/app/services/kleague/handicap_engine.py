"""
让球赔率比法引擎
基于扣子K联赛预测系统的让球分析框架重构

核心方法：
- 赔率比法（oh/oa）：让球赔率主胜/客胜比值
- 三条铁律：校准先行/禁让平/禁双选
- 回测数据：3635场全量回测，62.6%准确率

信号规则：
- 让胜：oh/oa ≤ 0.29 → 准确率38.3%（覆盖率10%）
- 让负：oh/oa ≥ 1.91 → 准确率86.8%（覆盖率10%）
- 让负高置信：oh/oa ≥ 2.61 → 准确率89.6%（覆盖率5%）
"""
from typing import Optional, Dict, Any, Tuple
from .league_params import LeagueParams, get_league_params


class HandicapAnalyzer:
    """
    让球赔率比法分析器
    
    使用方式:
        analyzer = HandicapAnalyzer(league_params)
        result = analyzer.analyze(handicap_home_odds, handicap_away_odds)
    """
    
    def __init__(self, params: LeagueParams):
        self.params = params
    
    def analyze(self, handicap_home_odds: float, handicap_away_odds: float, 
                handicap_value: float = 0.0) -> Dict[str, Any]:
        """
        分析让球盘口
        
        Args:
            handicap_home_odds: 让球主胜赔率（oh）
            handicap_away_odds: 让球客胜赔率（oa）
            handicap_value: 让球盘口（如-1, -0.5, +0.5等）
            
        Returns:
            {
                'signal': '让胜' | '让负' | '让负(高置信)' | '无信号',
                'oh_oa_ratio': 赔率比值,
                'confidence': 置信度,
                'accuracy': 回测准确率,
                'coverage': 覆盖率,
                'excess_return': 超额收益,
                'is_value_bet': 是否价值投注,
                'recommendation': 推荐结论,
                'reasoning': 分析推理
            }
        """
        # 铁律1：校准先行 - 有信号才出方向
        if handicap_home_odds <= 0 or handicap_away_odds <= 0:
            return self._no_signal("赔率数据无效")
        
        # 计算赔率比
        oh_oa = handicap_home_odds / handicap_away_odds
        
        # 铁律2：永久禁止让平
        # 我们只分析让胜和让负，不推荐让平
        
        result = {
            'oh_oa_ratio': round(oh_oa, 4),
            'handicap_value': handicap_value,
            'handicap_home_odds': handicap_home_odds,
            'handicap_away_odds': handicap_away_odds,
        }
        
        # 信号判断
        p = self.params
        
        if oh_oa <= p.handicap_oh_oa_win:
            # 让胜信号
            result.update({
                'signal': '让胜',
                'confidence': '标准',
                'accuracy': 38.3,
                'coverage': 10.0,
                'excess_return': 20.7,
                'is_value_bet': True,
                'recommendation': '推荐让胜',
                'reasoning': f'赔率比oh/oa={oh_oa:.3f}≤{p.handicap_oh_oa_win}，触发让胜信号',
            })
        elif oh_oa >= p.handicap_oh_oa_high:
            # 让负高置信信号
            result.update({
                'signal': '让负(高置信)',
                'confidence': '高置信度',
                'accuracy': 89.6,
                'coverage': 5.0,
                'excess_return': 30.0,
                'is_value_bet': True,
                'recommendation': '强推让负',
                'reasoning': f'赔率比oh/oa={oh_oa:.3f}≥{p.handicap_oh_oa_high}，触发让负高置信信号',
            })
        elif oh_oa >= p.handicap_oh_oa_loss:
            # 让负信号
            result.update({
                'signal': '让负',
                'confidence': '标准',
                'accuracy': 86.8,
                'coverage': 10.0,
                'excess_return': 27.3,
                'is_value_bet': True,
                'recommendation': '推荐让负',
                'reasoning': f'赔率比oh/oa={oh_oa:.3f}≥{p.handicap_oh_oa_loss}，触发让负信号',
            })
        else:
            # 无信号
            result.update({
                'signal': '无信号',
                'confidence': '',
                'accuracy': 0,
                'coverage': 0,
                'excess_return': 0,
                'is_value_bet': False,
                'recommendation': '放弃',
                'reasoning': f'赔率比oh/oa={oh_oa:.3f}未触发任何信号',
            })
        
        # 反向让负策略（当主队深让时）
        if oh_oa <= p.handicap_oh_oa_win:
            result['reverse_strategy'] = {
                'name': '反向让负策略',
                'trigger': f'oh/oa≤{p.handicap_oh_oa_win}（主队深让场景）',
                'action': '买让负（客队+1）',
                'net_return': 28.7,
                'reasoning': f'让胜信号准确率38.3%，打不穿概率61.7%（让平28.2%+让负33.7%），扣除走水后让负净回报+28.7%',
            }
        
        return result
    
    def _no_signal(self, reason: str) -> Dict[str, Any]:
        """返回无信号结果"""
        return {
            'signal': '无信号',
            'confidence': '',
            'accuracy': 0,
            'coverage': 0,
            'excess_return': 0,
            'is_value_bet': False,
            'recommendation': '放弃',
            'reasoning': reason,
            'oh_oa_ratio': 0,
        }
    
    def analyze_with_odds_implied(self, home_odds: float, draw_odds: float, 
                                   away_odds: float) -> Dict[str, Any]:
        """
        使用胜平负赔率隐含概率分析让球方向
        
        Args:
            home_odds: 主胜赔率
            draw_odds: 平局赔率
            away_odds: 客胜赔率
        """
        # 计算隐含概率
        total = 1/home_odds + 1/draw_odds + 1/away_odds
        home_prob = (1/home_odds) / total
        draw_prob = (1/draw_odds) / total
        away_prob = (1/away_odds) / total
        
        # 估算让球赔率比（简化版）
        # 假设让-1球时，让胜≈主胜概率×0.6，让负≈客胜概率+平局概率×0.4
        implied_oh = 1 / (home_prob * 0.6) if home_prob > 0 else 0
        implied_oa = 1 / (away_prob + draw_prob * 0.4) if (away_prob + draw_prob) > 0 else 0
        
        return self.analyze(implied_oh, implied_oa, handicap_value=-1.0)
    
    def calculate_value_bet(self, prediction_prob: float, odds: float) -> Dict[str, Any]:
        """
        计算价值投注
        
        Args:
            prediction_prob: 预测概率（0-1）
            odds: 赔率
            
        Returns:
            {
                'is_value': 是否价值投注,
                'expected_value': 期望值,
                'edge': 优势百分比,
                'recommendation': 推荐
            }
        """
        if odds <= 1:
            return {'is_value': False, 'expected_value': 0, 'edge': 0, 'recommendation': '赔率无效'}
        
        # 计算期望值
        ev = prediction_prob * odds - 1
        
        # 计算优势
        implied_prob = 1 / odds
        edge = prediction_prob - implied_prob
        
        is_value = ev > 0 and edge > 0.05  # 至少5%优势才算价值
        
        return {
            'is_value': is_value,
            'expected_value': round(ev, 4),
            'edge': round(edge * 100, 2),  # 转换为百分比
            'recommendation': '价值投注' if is_value else '非价值投注',
        }
    
    def self_check(self, direction: str, handicap_signal: str, 
                   over_under_signal: str) -> Dict[str, Any]:
        """
        三步自检流程
        
        Args:
            direction: 胜平负方向（主胜/平局/客胜）
            handicap_signal: 让球信号（让胜/让负/无信号）
            over_under_signal: 大小球信号（大球/小球）
        """
        checks = []
        passed = True
        
        # 检查1：校准检查
        if handicap_signal == '无信号':
            checks.append({'name': '校准检查', 'status': '警告', 'detail': '让球无信号，建议放弃让球方向'})
        
        # 检查2：方向一致性
        if direction == '主胜' and handicap_signal == '让负':
            checks.append({'name': '方向一致性', 'status': '警告', 'detail': '主胜方向与让负信号不一致，需谨慎'})
            passed = False
        elif direction == '客胜' and handicap_signal == '让胜':
            checks.append({'name': '方向一致性', 'status': '警告', 'detail': '客胜方向与让胜信号不一致，需谨慎'})
            passed = False
        
        # 检查3：让平检查（铁律：永久禁止让平）
        if '让平' in str(handicap_signal):
            checks.append({'name': '让平检查', 'status': '失败', 'detail': '违反铁律：永久禁止让平'})
            passed = False
        
        return {
            'passed': passed,
            'checks': checks,
            'summary': '自检通过' if passed else '自检有问题需人工确认',
        }


def quick_handicap_analysis(handicap_home_odds: float, handicap_away_odds: float,
                            league_code: str = 'DEFAULT') -> Dict[str, Any]:
    """
    快速让球分析
    
    Args:
        handicap_home_odds: 让球主胜赔率
        handicap_away_odds: 让球客胜赔率
        league_code: 联赛代码
    """
    params = get_league_params(league_code)
    analyzer = HandicapAnalyzer(params)
    return analyzer.analyze(handicap_home_odds, handicap_away_odds)
