"""
自动组单系统
==============
根据预测分析结果自动筛选符合条件的比赛，组成2串1投注组合

功能：
1. 从预测分析中筛选比赛（置信度、价值投注、冷门发现）
2. 自动组成2串1组合
3. 参数可配置
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class ParlayConfig:
    """组单配置参数"""
    # 筛选条件
    min_confidence: float = 0.50           # 最低置信度
    min_prob_diff: float = 0.08            # 最小概率差
    min_value_deviation: float = 0.03      # 价值投注最小偏差
    min_cold_surprise_rate: float = 0.20   # 冷门发现最小冷门率
    
    # 过滤条件
    leagues: List[str] = field(default_factory=list)  # 指定联赛，为空则全部
    exclude_leagues: List[str] = field(default_factory=list)  # 排除联赛
    odds_min: float = 1.30                 # 最低赔率
    odds_max: float = 15.0                 # 最高赔率
    
    # 组单设置
    min_parlay_count: int = 2              # 最少组单数量
    max_parlay_count: int = 5              # 最大组单数量
    prefer_value_bets: bool = True         # 优先选择价值投注
    prefer_cold_surprises: bool = False    # 优先选择冷门发现
    exclude_same_league: bool = True       # 排除同联赛组合
    exclude_same_time: bool = True         # 排除同时开赛
    
    # 排序方式
    sort_by: str = "confidence"            # confidence / odds / value_deviation

    def to_dict(self) -> Dict[str, Any]:
        return {
            "min_confidence": self.min_confidence,
            "min_prob_diff": self.min_prob_diff,
            "min_value_deviation": self.min_value_deviation,
            "min_cold_surprise_rate": self.min_cold_surprise_rate,
            "leagues": self.leagues,
            "exclude_leagues": self.exclude_leagues,
            "odds_min": self.odds_min,
            "odds_max": self.odds_max,
            "min_parlay_count": self.min_parlay_count,
            "max_parlay_count": self.max_parlay_count,
            "prefer_value_bets": self.prefer_value_bets,
            "prefer_cold_surprises": self.prefer_cold_surprises,
            "exclude_same_league": self.exclude_same_league,
            "exclude_same_time": self.exclude_same_time,
            "sort_by": self.sort_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ParlayConfig":
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


@dataclass
class MatchCandidate:
    """符合条件的比赛候选"""
    match_id: str
    league: str
    league_name: str
    home_team: str
    away_team: str
    match_time: str
    prediction: str                          # 推荐方向
    confidence: float                        # 置信度
    prob_diff: float                         # 概率差
    odds: float                              # 赔率
    value_bet: Optional[str] = None          # 价值投注标识
    cold_surprise: Optional[str] = None      # 冷门发现标识
    trap_alert: Optional[str] = None         # 陷阱预警

    def to_dict(self) -> Dict[str, Any]:
        return {
            "match_id": self.match_id,
            "league": self.league,
            "league_name": self.league_name,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "match_time": self.match_time,
            "prediction": self.prediction,
            "confidence": self.confidence,
            "prob_diff": self.prob_diff,
            "odds": self.odds,
            "value_bet": self.value_bet,
            "cold_surprise": self.cold_surprise,
            "trap_alert": self.trap_alert,
        }


@dataclass
class ParlayCombo:
    """2串1组合"""
    combo_id: str
    matches: List[MatchCandidate]
    total_odds: float
    confidence: float                        # 综合置信度
    combo_type: str                          # normal / value_bet / cold_surprise / mixed
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "combo_id": self.combo_id,
            "matches": [m.to_dict() for m in self.matches],
            "total_odds": self.total_odds,
            "confidence": self.confidence,
            "combo_type": self.combo_type,
        }


class AutoParlayService:
    """自动组单服务"""
    
    def __init__(self):
        self.config = ParlayConfig()
    
    def set_config(self, config: ParlayConfig):
        """设置组单配置"""
        self.config = config
    
    def filter_matches(self, predictions: List[Dict]) -> List[MatchCandidate]:
        """从预测结果中筛选符合条件的比赛"""
        candidates = []
        
        for pred in predictions:
            # 基本条件检查
            if not self._check_basic_conditions(pred):
                continue
            
            candidate = self._create_candidate(pred)
            if candidate:
                candidates.append(candidate)
        
        # 排序
        candidates = self._sort_candidates(candidates)
        
        return candidates
    
    def _check_basic_conditions(self, pred: Dict) -> bool:
        """检查基本条件"""
        # 置信度（确保是数字）
        confidence = pred.get("confidence") or 0
        if confidence < self.config.min_confidence:
            return False
        
        # 检查特殊标记（兼容对象格式和字符串格式）
        value_bet = pred.get("value_bet")
        cold_surprise = pred.get("cold_surprise")
        
        has_value_bet = value_bet is not None and (
            isinstance(value_bet, str) or 
            (isinstance(value_bet, dict) and value_bet.get("has_value"))
        )
        has_cold_surprise = cold_surprise is not None and (
            isinstance(cold_surprise, str) or 
            (isinstance(cold_surprise, dict) and cold_surprise.get("is_cold"))
        )
        
        # 概率差 - 如果有价值投注或冷门标记则跳过检查
        prob_diff = pred.get("prob_diff") or 0
        if not (has_value_bet or has_cold_surprise):
            if prob_diff < self.config.min_prob_diff:
                return False
        
        # 联赛过滤
        league = pred.get("league") or ""
        if self.config.leagues and league not in self.config.leagues:
            return False
        if league in self.config.exclude_leagues:
            return False
        
        # 赔率过滤
        odds = self._get_prediction_odds(pred)
        if odds is None or odds < self.config.odds_min or odds > self.config.odds_max:
            return False
        
        return True
    
    def _get_prediction_odds(self, pred: Dict) -> float:
        """获取预测赔率"""
        pred_type = pred.get("prediction", "")
        odds_data = pred.get("odds", {}) or {}
        
        # 如果有prediction字段
        if pred_type == "home_win":
            return odds_data.get("home_win", 0)
        elif pred_type == "draw":
            return odds_data.get("draw", 0)
        elif pred_type == "away_win":
            return odds_data.get("away_win", 0)
        
        # 如果没有prediction，从recommendation推断
        rec = pred.get("recommendation", "")
        if "主胜" in rec:
            return odds_data.get("home_win", 0)
        elif "平局" in rec or "平" in rec:
            return odds_data.get("draw", 0)
        elif "客胜" in rec:
            return odds_data.get("away_win", 0)
        
        # 如果有value_bet或cold_surprise但无法推断，使用概率最高的
        probs = {
            "home_win": pred.get("home_win_prob", 0),
            "draw": pred.get("draw_prob", 0),
            "away_win": pred.get("away_win_prob", 0),
        }
        best = max(probs, key=probs.get)
        if best == "home_win":
            return odds_data.get("home_win", 0)
        elif best == "draw":
            return odds_data.get("draw", 0)
        else:
            return odds_data.get("away_win", 0)
    
    def _create_candidate(self, pred: Dict) -> Optional[MatchCandidate]:
        """创建比赛候选"""
        pred_type = pred.get("prediction", "")
        
        # 如果没有prediction，从recommendation推断
        if pred_type not in ["home_win", "draw", "away_win"]:
            rec = pred.get("recommendation", "")
            if "主胜" in rec or "推荐主胜" in rec or "推荐主" in rec:
                pred_type = "home_win"
            elif "客胜" in rec or "推荐客胜" in rec or "推荐客" in rec:
                pred_type = "away_win"
            elif "平局" in rec or "推荐平" in rec or "平局" in rec:
                pred_type = "draw"
            else:
                # 无法从recommendation推断，使用概率最高的
                probs = {
                    "home_win": pred.get("home_win_prob", 0),
                    "draw": pred.get("draw_prob", 0),
                    "away_win": pred.get("away_win_prob", 0),
                }
                pred_type = max(probs, key=probs.get)
        
        odds = self._get_prediction_odds(pred)
        if odds <= 0:
            return None
        
        # 方向中文映射
        direction_map = {
            "home_win": "主胜",
            "draw": "平局",
            "away_win": "客胜"
        }
        
        # 价值投注和冷门检查（兼容对象格式和字符串格式）
        value_bet = pred.get("value_bet")
        cold_surprise = pred.get("cold_surprise")
        trap_alert = pred.get("trap_alert")
        
        # 处理 value_bet 对象格式
        value_bet_str = None
        if value_bet:
            if isinstance(value_bet, dict):
                # 新对象格式
                if value_bet.get("has_value"):
                    best_dir = value_bet.get("best_direction", "")
                    dirs = value_bet.get("directions", {}) or {}
                    if best_dir and best_dir in dirs:
                        dev_data = dirs[best_dir]
                        if isinstance(dev_data, dict):
                            deviation = dev_data.get("deviation", 0)
                            is_strong = deviation > 0.05
                            value_bet_str = f"{best_dir}偏差+{deviation*100:.1f}%{'★强' if is_strong else '☆弱'}"
                        else:
                            value_bet_str = best_dir
                    elif dirs:
                        # 找到偏差最大的方向
                        max_dev = -1
                        best_dir_found = None
                        for dir_key, d in dirs.items():
                            if isinstance(d, dict) and d.get("deviation", 0) > max_dev and d.get("deviation", 0) > 0:
                                max_dev = d["deviation"]
                                best_dir_found = dir_key
                        if best_dir_found:
                            value_bet_str = best_dir_found
            elif isinstance(value_bet, str):
                # 旧字符串格式
                value_bet_str = value_bet
        
        # 价值投注偏差检查
        if value_bet_str and self.config.prefer_value_bets:
            # 从value_bet字符串中提取偏差值
            try:
                deviation = float(value_bet_str.split("偏差+")[-1].split("%")[0]) / 100
                if deviation < self.config.min_value_deviation:
                    value_bet_str = None
            except:
                pass
        
        # 处理 cold_surprise（兼容对象格式和字符串格式）
        cold_surprise_str = None
        if cold_surprise:
            if isinstance(cold_surprise, dict):
                # 新对象格式
                if cold_surprise.get("is_cold"):
                    score = cold_surprise.get("cold_score", 0)
                    direction = cold_surprise.get("cold_direction", "")
                    is_strong = cold_surprise.get("is_strong_cold", False)
                    cold_surprise_str = f"冷门{direction}评分{score:.1f}{'★强冷' if is_strong else '☆弱冷'}"
            elif isinstance(cold_surprise, str):
                # 旧字符串格式
                cold_surprise_str = cold_surprise
        
        # 冷门检查
        if cold_surprise_str and self.config.prefer_cold_surprises:
            try:
                rate = float(cold_surprise_str.split("率")[-1].split("%")[0]) / 100
                if rate < self.config.min_cold_surprise_rate:
                    cold_surprise_str = None
            except:
                pass
        
        return MatchCandidate(
            match_id=pred.get("match_id", ""),
            league=pred.get("league", ""),
            league_name=pred.get("league_name", ""),
            home_team=pred.get("home_team", ""),
            away_team=pred.get("away_team", ""),
            match_time=pred.get("match_time", ""),
            prediction=direction_map.get(pred_type, pred_type),
            confidence=pred.get("confidence", 0),
            prob_diff=pred.get("prob_diff", 0),
            odds=odds,
            value_bet=value_bet_str,
            cold_surprise=cold_surprise_str,
            trap_alert=str(trap_alert) if trap_alert else None,
        )
    
    def _sort_candidates(self, candidates: List[MatchCandidate]) -> List[MatchCandidate]:
        """排序候选比赛"""
        if self.config.sort_by == "odds":
            return sorted(candidates, key=lambda x: x.odds, reverse=True)
        elif self.config.sort_by == "value_deviation":
            # 按价值投注优先排序
            return sorted(candidates, key=lambda x: (x.value_bet is None, -x.confidence))
        else:  # confidence
            return sorted(candidates, key=lambda x: -x.confidence)
    
    def generate_parlays(self, candidates: List[MatchCandidate]) -> List[ParlayCombo]:
        """生成2串1组合"""
        combos = []
        
        if len(candidates) < self.config.min_parlay_count:
            return combos
        
        # 优先选择有价值的比赛
        selected = self._select_candidates(candidates)
        
        if len(selected) < 2:
            return combos
        
        # 生成所有2串1组合
        for i in range(len(selected)):
            for j in range(i + 1, len(selected)):
                m1, m2 = selected[i], selected[j]
                
                # 排除同联赛
                if self.config.exclude_same_league and m1.league == m2.league:
                    continue
                
                # 排除同时开赛
                if self.config.exclude_same_time and m1.match_time == m2.match_time:
                    continue
                
                combo = self._create_combo(m1, m2)
                if combo:
                    combos.append(combo)
        
        # 排序逻辑：根据配置优先选择特定类型的组合
        def sort_key(combo: ParlayCombo) -> tuple:
            # 计算组合中冷门和价值投注的数量
            cold_count = sum(1 for m in combo.matches if m.cold_surprise)
            value_count = sum(1 for m in combo.matches if m.value_bet)
            
            # 根据配置决定排序优先级
            if self.config.prefer_cold_surprises:
                # 冷门优先：优先选择包含更多冷门的组合
                # 元组格式：(冷门数越多越靠前, 置信度, 赔率)
                return (-cold_count, -combo.confidence, -combo.total_odds)
            elif self.config.prefer_value_bets:
                # 价值投注优先：优先选择包含更多价值投注的组合
                return (-value_count, -combo.confidence, -combo.total_odds)
            else:
                # 默认按置信度和赔率排序
                return (-combo.confidence, -combo.total_odds)
        
        combos.sort(key=sort_key)
        
        # 限制数量
        return combos[:self.config.max_parlay_count]
    
    def _select_candidates(self, candidates: List[MatchCandidate]) -> List[MatchCandidate]:
        """选择候选比赛"""
        selected = []
        
        # 如果优先选择冷门发现，优先选择冷门
        if self.config.prefer_cold_surprises:
            cold_bets = [c for c in candidates if c.cold_surprise]
            selected.extend(cold_bets[:2])
        
        # 如果优先选择价值投注
        if self.config.prefer_value_bets:
            value_bets = [c for c in candidates if c.value_bet and c not in selected]
            selected.extend(value_bets[:2])
        
        # 如果两个都没开，或者还需要更多比赛，补充普通比赛
        remaining = [c for c in candidates if c not in selected]
        needed = min(self.config.max_parlay_count, len(candidates)) - len(selected)
        selected.extend(remaining[:needed])
        
        return selected[:self.config.max_parlay_count]
    
    def _create_combo(self, m1: MatchCandidate, m2: MatchCandidate) -> Optional[ParlayCombo]:
        """创建2串1组合"""
        total_odds = round(m1.odds * m2.odds, 2)
        confidence = round((m1.confidence + m2.confidence) / 2, 3)
        
        # 判断组合类型
        if m1.value_bet and m2.value_bet:
            combo_type = "value_bet"
        elif m1.cold_surprise and m2.cold_surprise:
            combo_type = "cold_surprise"
        elif m1.value_bet or m2.value_bet:
            combo_type = "mixed"
        else:
            combo_type = "normal"
        
        combo_id = f"parlay_{m1.match_id}_{m2.match_id}"
        
        return ParlayCombo(
            combo_id=combo_id,
            matches=[m1, m2],
            total_odds=total_odds,
            confidence=confidence,
            combo_type=combo_type,
        )
    
    def process_predictions(self, predictions: List[Dict]) -> Dict[str, Any]:
        """处理预测结果，生成组单"""
        # 筛选比赛
        candidates = self.filter_matches(predictions)
        
        # 生成组合
        combos = self.generate_parlays(candidates)
        
        return {
            "config": self.config.to_dict(),
            "candidates_count": len(candidates),
            "combos_count": len(combos),
            "candidates": [c.to_dict() for c in candidates],
            "combos": [c.to_dict() for c in combos],
        }


# 全局服务实例
_auto_parlay_service: Optional[AutoParlayService] = None


def get_auto_parlay_service() -> AutoParlayService:
    """获取自动组单服务实例"""
    global _auto_parlay_service
    if _auto_parlay_service is None:
        _auto_parlay_service = AutoParlayService()
    return _auto_parlay_service
