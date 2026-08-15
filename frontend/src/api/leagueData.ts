/**
 * 联赛数据中心 API
 */
import axios from 'axios';

const API_BASE = '/api';

const request = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

export interface League {
  league_code: string;
  league_name: string;
  is_current: boolean;
}

export interface Season {
  id: number;
  league_code: string;
  league_name: string;
  season: string;
  season_name: string;
  start_date?: string;
  end_date?: string;
  team_count: number;
  round_count: number;
  current_round: number;
  is_current: boolean;
}

export interface Standings {
  team_name: string;
  position: number;
  points: number;
  played: number;
  wins: number;
  draws: number;
  losses: number;
  goals_for: number;
  goals_against: number;
  goal_diff: number;
  elo_rating: number;
  elo_initial: number;
}

export interface EloRanking {
  rank: number;
  team_name: string;
  elo_rating: number;
  match_count: number;
  win_rate: number;
}

export interface LeagueStats {
  total_matches: number;
  total_goals: number;
  avg_goals: number;
  result_stats: {
    home_wins: number;
    draws: number;
    away_wins: number;
    home_win_rate: number;
    draw_rate: number;
    away_win_rate: number;
  };
  over_under_stats: {
    over_25_rate: number;
    under_25_rate: number;
  };
}

// 获取所有联赛列表
export function getLeagues() {
  return request.get<{ code: number; data: { leagues: League[] } }>('/league/leagues');
}

// 获取联赛赛季列表
export function getSeasons(code: string) {
  return request.get<{ code: number; data: { seasons: Season[] } }>(`/league/${code}/seasons`);
}

// 获取积分榜（支持指定轮次）
export function getStandings(code: string, season: string, round?: number | null) {
  let url = `/league/${code}/${season}/standings`;
  if (round) {
    url += `?round_num=${round}`;
  }
  return request.get<{ code: number; data: { standings: Standings[]; current_round: number; requested_round: number | null } }>(url);
}

// 获取Elo排行榜
export function getEloRanking(code: string, season?: string, limit = 20) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (season) {
    params.append('season', season);
  }
  return request.get<{ code: number; data: { rankings: EloRanking[] } }>(`/league/${code}/elo/ranking?${params}`);
}

// 获取球队Elo历史
export function getTeamEloHistory(code: string, teamName: string, limit = 30) {
  return request.get(`/league/${code}/elo/history/${encodeURIComponent(teamName)}?limit=${limit}`);
}

// 获取联赛统计
export function getLeagueStats(code: string, season: string) {
  return request.get<{ code: number; data: LeagueStats }>(`/league/${code}/${season}/stats`);
}

// 获取轮次列表
export function getRounds(code: string, season: string) {
  return request.get(`/league/${code}/${season}/rounds`);
}

// 获取赛程赛果
export function getSchedule(code: string, season: string, round?: number) {
  const url = round 
    ? `/league/${code}/${season}/schedule?round=${round}` 
    : `/league/${code}/${season}/schedule`;
  return request.get(url);
}

// 获取球队列表
export function getTeams(code: string, season: string) {
  return request.get(`/league/${code}/${season}/teams`);
}

// 获取Elo变化趋势
export function getEloTrend(code: string, teams?: string[]) {
  const teamsParam = teams ? `&teams=${teams.join(',')}` : '';
  return request.get(`/league/${code}/elo/trend?${teamsParam}`);
}

// 赛季轮次Elo数据接口
export interface SeasonEloRound {
  round_number: number;
  round_name: string;
  match_date: string;
  teams: { team_name: string; elo: number }[];
}

export interface SeasonEloData {
  league_code: string;
  season: string;
  total_rounds: number;
  rounds: SeasonEloRound[];
}

// 获取赛季轮次Elo数据
export function getSeasonEloRounds(code: string, season: string) {
  return request.get<{ code: number; data: SeasonEloData }>(`/league/${code}/elo/season/${season}`);
}

// ========== 历史规律 ==========
export interface HistoryPattern {
  total_matches: number;
  home_win_rate: number;
  draw_rate: number;
  away_win_rate: number;
  avg_home_goals: number;
  avg_away_goals: number;
  seasons: string[];
  teams: string[];
}

export interface HistoryMatch {
  id: number;
  season: string;
  round: number;
  match_date: string;
  home_team: string;
  away_team: string;
  home_score: number;
  away_score: number;
  result: string;
  half_score?: string;
  home_elo_before: number;
  away_elo_before: number;
  elo_diff: number;
  // 亚盘数据
  ah_initial_handicap?: number;
  ah_initial_home_odds?: number;
  ah_initial_away_odds?: number;
  ah_final_handicap?: number;
  ah_final_home_odds?: number;
  ah_final_away_odds?: number;
  // 欧赔数据
  euro_company?: string;
  euro_initial_home?: number;
  euro_initial_draw?: number;
  euro_initial_away?: number;
  euro_final_home?: number;
  euro_final_draw?: number;
  euro_final_away?: number;
}

export interface HistoryFilters {
  seasons: string[];
  teams: string[];
}

// 获取历史规律统计
export function getHistoryStats(code: string, seasons?: string) {
  const url = seasons ? `/history/stats?league=${code}&seasons=${seasons}` : `/history/stats?league=${code}`;
  return request.get<{ code: number; data: any }>(url);
}

// 获取历史规律筛选条件
export function getHistoryFilters(code: string) {
  return request.get<{ code: number; data: HistoryFilters }>(`/history/filters?league=${code}`);
}

// 获取历史比赛列表
export function getHistoryMatches(
  code: string, 
  page = 1, 
  size = 50, 
  seasons?: string,
  homeTeam?: string
) {
  let url = `/history/matches?league=${code}&page=${page}&size=${size}`;
  if (seasons) url += `&seasons=${seasons}`;
  if (homeTeam) url += `&home_team=${encodeURIComponent(homeTeam)}`;
  return request.get<{ code: number; data: { matches: HistoryMatch[]; total: number; page: number; size: number } }>(url);
}
