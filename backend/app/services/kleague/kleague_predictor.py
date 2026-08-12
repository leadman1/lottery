"""
K联赛专用预测器 - 六维分析框架 (D-G-H-F-S-X)

整合所有预测引擎，提供完整的比赛分析：
- D (Direction): 胜平负方向
- G (Goals): 大小球/总进球
- H (Handicap): 让球分析
- F (Full/Half): 半全场分析
- S (Score): 比分预测
- X (Cross): 六项一致性校验
"""
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from .league_params import LeagueParams, get_league_params
from .dc_poisson import DixonColesModel, predict_match as dc_predict
from .over_under_engine import OverUnderPredictor
from .handicap_engine import HandicapAnalyzer

logger = logging.getLogger(__name__)


class KLeaguePredictor:
    """
    K联赛专用预测器
    
    整合六维分析框架，提供完整的比赛预测
    """
    
    def __init__(self, league_code: str = "K1"):
        """
        Args:
            league_code: 联赛代码（K1/K2/BRA/UCL等）
        """
        self.league_code = league_code
        self.params = get_league_params(league_code)
        self.dc_model = DixonColesModel(rho=self.params.dc_rho)
        self.handicap_analyzer = HandicapAnalyzer(self.params)
    
    def predict_full_match(self, match_data: Dict[str, Any], 
                           odds_data: Optional[Dict[str, Any]] = None,
                           team_elos: Optional[Dict[str, float]] = None,
                           historical_matches: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        完整比赛预测 - 六维分析
        
        Args:
            match_data: 比赛信息
                {
                    'match_id': int,
                    'home_team': str,
                    'away_team': str,
                    'match_date': str,
                    'league': str (optional)
                }
            odds_data: 赔率数据 (optional)
                {
                    'home_odds': 主胜赔率,
                    'draw_odds': 平局赔率,
                    'away_odds': 客胜赔率,
                    'handicap_home_odds': 让球主胜赔率,
                    'handicap_away_odds': 让球客胜赔率,
                    'handicap_value': 让球盘口,
                    'over_odds': 大球赔率,
                    'under_odds': 小球赔率,
                    'ou_line': 大小球盘口
                }
            team_elos: 球队Elo评分 (optional)
            historical_matches: 历史比赛数据 (optional)
            
        Returns:
            完整预测结果字典
        """
        home_team = match_data['home_team']
        away_team = match_data['away_team']
        match_date = match_data['match_date']
        match_id = match_data.get('match_id', 0)
        
        # 初始化结果
        result = {
            'match_id': match_id,
            'home_team': home_team,
            'away_team': away_team,
            'match_date': match_date,
            'league': self.league_code,
            'league_name': self.params.league_name,
            'predictions': {},
            'analysis': {},
            'value_bets': [],
            'confidence_score': 0,
        }
        
        # 获取球队Elo评分
        home_elo = team_elos.get(home_team, 1500) if team_elos else 1500
        away_elo = team_elos.get(away_team, 1500) if team_elos else 1500
        
        # 调整主场优势（K联赛特殊：主场劣势）
        adjusted_home_elo = home_elo + self.params.elo_home_bias
        
        # 计算预期进球（基于Elo差异）
        elo_diff = adjusted_home_elo - away_elo
        lambda_home, lambda_away = self._calculate_lambda(elo_diff)
        
        # ============================================
        # D系列 - 方向预测（胜平负）
        # ============================================
        outcome = self.dc_model.predict_match_outcome(lambda_home, lambda_away)
        
        # 如果有赔率，计算价值偏差
        value_analysis = {}
        if odds_data and odds_data.get('home_odds'):
            value_analysis = self._analyze_value(
                outcome, odds_data['home_odds'], 
                odds_data['draw_odds'], odds_data['away_odds']
            )
        
        result['predictions']['direction'] = {
            'home_win_prob': outcome['home_win'],
            'draw_prob': outcome['draw'],
            'away_win_prob': outcome['away_win'],
            'recommended': self._get_direction_recommendation(outcome),
            'value_analysis': value_analysis,
        }
        
        # ============================================
        # G系列 - 大小球/总进球预测
        # ============================================
        ou_result = self.dc_model.predict_over_under(lambda_home, lambda_away)
        total_ranges = self.dc_model.predict_total_goals_range(lambda_home, lambda_away)
        
        # 如果有大小球赔率，计算VR
        vr_ou = None
        if odds_data and odds_data.get('over_odds') and odds_data.get('under_odds'):
            vr_ou = self._calculate_vr(
                odds_data['over_odds'], odds_data['under_odds'],
                ou_result['over'], ou_result['under']
            )
        
        result['predictions']['over_under'] = {
            'over_prob': ou_result['over'],
            'under_prob': ou_result['under'],
            'expected_total_goals': ou_result['expected_total_goals'],
            'line': ou_result['line'],
            'vr_ou': vr_ou,
            'recommended': '大球' if ou_result['over'] > 0.5 else '小球',
            'total_ranges': total_ranges,
        }
        
        # 如果有历史比赛数据，运行4模型集成预测
        if historical_matches and len(historical_matches) >= 5:
            ou_predictor = OverUnderPredictor(
                self.params, historical_matches, team_elos
            )
            ou_vote_result = ou_predictor.predict_match(
                home_team, away_team, match_date, match_id
            )
            result['predictions']['over_under_4model'] = ou_vote_result
        
        # ============================================
        # H系列 - 让球分析
        # ============================================
        handicap_result = None
        if odds_data and odds_data.get('handicap_home_odds') and odds_data.get('handicap_away_odds'):
            handicap_result = self.handicap_analyzer.analyze(
                odds_data['handicap_home_odds'],
                odds_data['handicap_away_odds'],
                odds_data.get('handicap_value', -1.0)
            )
        
        result['predictions']['handicap'] = handicap_result or {
            'signal': '无数据',
            'recommendation': '缺少让球赔率数据',
        }
        
        # ============================================
        # F系列 - 半全场分析
        # ============================================
        ht_outcome = self.dc_model.predict_half_time(lambda_home, lambda_away)
        htft = self.dc_model.predict_half_full_time(lambda_home, lambda_away)
        
        # 获取最可能的半全场组合
        htft_sorted = sorted(htft.items(), key=lambda x: x[1], reverse=True)
        
        result['predictions']['half_full_time'] = {
            'half_time': ht_outcome,
            'half_full_time_probs': htft,
            'top_3_htft': htft_sorted[:3],
            'recommended': htft_sorted[0][0] if htft_sorted else 'N/A',
        }
        
        # ============================================
        # S系列 - 比分预测
        # ============================================
        btts = self.dc_model.predict_btts(lambda_home, lambda_away)
        top_scores = self.dc_model.predict_correct_score_top_n(lambda_home, lambda_away, 5)
        
        result['predictions']['score'] = {
            'top_5_scores': top_scores,
            'recommended_score': top_scores[0][0] if top_scores else 'N/A',
            'btts': btts,
            'expected_home_goals': outcome['expected_home_goals'],
            'expected_away_goals': outcome['expected_away_goals'],
        }
        
        # ============================================
        # X系列 - 一致性校验与综合评估
        # ============================================
        consistency = self._check_consistency(result['predictions'])
        result['analysis']['consistency'] = consistency
        
        # 计算综合置信度
        confidence = self._calculate_confidence(result['predictions'])
        result['confidence_score'] = confidence
        
        # 检测价值投注
        value_bets = self._detect_value_bets(result['predictions'], odds_data)
        result['value_bets'] = value_bets
        
        # 生成最终推荐
        result['final_recommendation'] = self._generate_recommendation(result)
        
        return result
    
    def _calculate_lambda(self, elo_diff: float) -> tuple:
        """基于Elo差异计算预期进球"""
        # 基础场均进球
        base = self.params.avg_goals_league / 2
        
        # Elo差异调整
        # 每100分Elo差异约增加/减少0.15个进球
        diff_factor = elo_diff / 100 * 0.15
        
        lambda_home = max(0.3, min(3.0, base + diff_factor + 0.15))  # 主场加成
        lambda_away = max(0.3, min(2.5, base - diff_factor))
        
        return lambda_home, lambda_away
    
    def _get_direction_recommendation(self, outcome: dict) -> str:
        """获取方向推荐"""
        probs = [
            ('主胜', outcome['home_win']),
            ('平局', outcome['draw']),
            ('客胜', outcome['away_win']),
        ]
        return max(probs, key=lambda x: x[1])[0]
    
    def _analyze_value(self, outcome: dict, home_odds: float, 
                       draw_odds: float, away_odds: float) -> dict:
        """分析价值偏差"""
        # 隐含概率
        total = 1/home_odds + 1/draw_odds + 1/away_odds
        implied_home = (1/home_odds) / total
        implied_draw = (1/draw_odds) / total
        implied_away = (1/away_odds) / total
        
        # 价值偏差
        home_value = outcome['home_win'] - implied_home
        draw_value = outcome['draw'] - implied_draw
        away_value = outcome['away_win'] - implied_away
        
        return {
            'home_value': round(home_value * 100, 2),
            'draw_value': round(draw_value * 100, 2),
            'away_value': round(away_value * 100, 2),
            'best_value': '主胜' if home_value > max(draw_value, away_value) else 
                         '平局' if draw_value > away_value else '客胜',
        }
    
    def _calculate_vr(self, market_over: float, market_under: float,
                      model_over: float, model_under: float) -> float:
        """计算价值比（VR）"""
        if model_over <= 0 or model_under <= 0:
            return 0
        
        # 市场隐含概率
        total = 1/market_over + 1/market_under
        implied_over = (1/market_over) / total
        
        # VR = 模型概率 / 市场隐含概率
        return round(model_over / implied_over, 4) if implied_over > 0 else 0
    
    def _check_consistency(self, predictions: dict) -> dict:
        """六项一致性校验"""
        checks = []
        issues = []
        
        direction = predictions.get('direction', {}).get('recommended', '')
        over_under = predictions.get('over_under', {}).get('recommended', '')
        handicap = predictions.get('handicap', {}).get('signal', '')
        htft = predictions.get('half_full_time', {}).get('recommended', '')
        
        # 检查1：方向 vs 让球
        if direction == '主胜' and handicap == '让负':
            issues.append('主胜方向与让负信号不一致')
        elif direction == '客胜' and handicap == '让胜':
            issues.append('客胜方向与让胜信号不一致')
        
        # 检查2：大小球 vs 比分
        score_home = predictions.get('score', {}).get('expected_home_goals', 0)
        score_away = predictions.get('score', {}).get('expected_away_goals', 0)
        expected_total = score_home + score_away
        
        if over_under == '大球' and expected_total < 2.5:
            issues.append('大球推荐但预期总进球<2.5')
        elif over_under == '小球' and expected_total > 2.5:
            issues.append('小球推荐但预期总进球>2.5')
        
        # 检查3：半全场 vs 方向
        if htft and len(htft) >= 2:
            ht_result = htft[0]  # 首字母
            if direction == '主胜' and ht_result == 'A':
                issues.append('主胜方向但半场客队领先')
            elif direction == '客胜' and ht_result == 'H':
                issues.append('客胜方向但半场主队领先')
        
        return {
            'consistent': len(issues) == 0,
            'issues': issues,
            'checks_passed': 3 - len(issues),
            'total_checks': 3,
        }
    
    def _calculate_confidence(self, predictions: dict) -> float:
        """计算综合置信度（0-100）"""
        score = 0
        count = 0
        
        # 方向置信度
        direction = predictions.get('direction', {})
        if direction:
            max_prob = max(direction.get('home_win_prob', 0), 
                          direction.get('draw_prob', 0),
                          direction.get('away_win_prob', 0))
            score += max_prob * 100
            count += 1
        
        # 大小球置信度
        ou = predictions.get('over_under', {})
        if ou:
            max_ou = max(ou.get('over_prob', 0), ou.get('under_prob', 0))
            score += max_ou * 100
            count += 1
        
        # 让球置信度
        handicap = predictions.get('handicap', {})
        if handicap and handicap.get('signal') != '无信号':
            accuracy = handicap.get('accuracy', 0)
            score += accuracy
            count += 1
        
        return round(score / count if count > 0 else 0, 1)
    
    def _detect_value_bets(self, predictions: dict, odds_data: Optional[dict]) -> list:
        """检测价值投注"""
        value_bets = []
        
        if not odds_data:
            return value_bets
        
        # 检查胜负平价值
        direction = predictions.get('direction', {})
        if odds_data.get('home_odds') and direction.get('home_win_prob'):
            ev = direction['home_win_prob'] * odds_data['home_odds'] - 1
            if ev > 0.05:  # 5%以上优势
                value_bets.append({
                    'type': '主胜',
                    'probability': round(direction['home_win_prob'] * 100, 1),
                    'odds': odds_data['home_odds'],
                    'expected_value': round(ev * 100, 2),
                })
        
        if odds_data.get('away_odds') and direction.get('away_win_prob'):
            ev = direction['away_win_prob'] * odds_data['away_odds'] - 1
            if ev > 0.05:
                value_bets.append({
                    'type': '客胜',
                    'probability': round(direction['away_win_prob'] * 100, 1),
                    'odds': odds_data['away_odds'],
                    'expected_value': round(ev * 100, 2),
                })
        
        # 检查大小球价值
        ou = predictions.get('over_under', {})
        if odds_data.get('over_odds') and ou.get('over_prob'):
            ev = ou['over_prob'] * odds_data['over_odds'] - 1
            if ev > 0.05:
                value_bets.append({
                    'type': '大球',
                    'probability': round(ou['over_prob'] * 100, 1),
                    'odds': odds_data['over_odds'],
                    'expected_value': round(ev * 100, 2),
                })
        
        if odds_data.get('under_odds') and ou.get('under_prob'):
            ev = ou['under_prob'] * odds_data['under_odds'] - 1
            if ev > 0.05:
                value_bets.append({
                    'type': '小球',
                    'probability': round(ou['under_prob'] * 100, 1),
                    'odds': odds_data['under_odds'],
                    'expected_value': round(ev * 100, 2),
                })
        
        return value_bets
    
    def _generate_recommendation(self, result: dict) -> dict:
        """生成最终推荐"""
        predictions = result['predictions']
        
        # 方向推荐
        direction = predictions.get('direction', {}).get('recommended', '')
        
        # 大小球推荐
        ou = predictions.get('over_under', {}).get('recommended', '')
        
        # 让球推荐
        handicap = predictions.get('handicap', {})
        handicap_rec = handicap.get('recommendation', '无')
        
        # 比分推荐
        score_rec = predictions.get('score', {}).get('recommended_score', '')
        
        # 半全场推荐
        htft_rec = predictions.get('half_full_time', {}).get('recommended', '')
        
        # 置信度
        confidence = result.get('confidence_score', 0)
        
        # 生成推荐文本
        recommendations = []
        
        if confidence >= 70:
            recommendations.append(f"高置信度推荐：{direction}")
        elif confidence >= 55:
            recommendations.append(f"推荐：{direction}")
        
        if ou == '大球' and predictions.get('over_under', {}).get('over_prob', 0) > 0.6:
            recommendations.append(f"大球（{predictions['over_under']['over_prob']*100:.0f}%）")
        elif ou == '小球' and predictions.get('over_under', {}).get('under_prob', 0) > 0.6:
            recommendations.append(f"小球（{predictions['over_under']['under_prob']*100:.0f}%）")
        
        if handicap_rec and handicap_rec not in ['无', '放弃', '无信号', '缺少让球赔率数据']:
            recommendations.append(handicap_rec)
        
        return {
            'direction': direction,
            'over_under': ou,
            'handicap': handicap_rec,
            'score': score_rec,
            'half_full_time': htft_rec,
            'confidence': confidence,
            'summary': ' | '.join(recommendations) if recommendations else '无明确推荐',
            'is_strong_recommendation': confidence >= 70,
        }
