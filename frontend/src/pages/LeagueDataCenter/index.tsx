/**
 * 联赛数据中心主页面
 */
import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Tabs, Table, Select, Spin, Row, Col, Statistic, Progress } from 'antd';
import {
  TrophyOutlined,
  TeamOutlined,
  BarChartOutlined,
  LineChartOutlined,
  CalendarOutlined,
  PieChartOutlined,
  HistoryOutlined,
} from '@ant-design/icons';
import { getLeagues, getSeasons, getStandings, getEloRanking, League, Season, Standings, EloRanking } from '@/api/leagueData';

import EloRankingTable from './components/EloRankingTable';
import EloTrendChart from './components/EloTrendChart';
import ScheduleView from './components/ScheduleView';
import LeagueStatsView from './components/LeagueStatsView';

const { TabPane } = Tabs;
const { Option } = Select;

const LeagueDataCenter: React.FC = () => {
  const params = useParams();
  const navigate = useNavigate();
  const leagueCode = params.leagueCode || 'K1';
  const seasonParam = params.season || '2026';
  
  const [loading, setLoading] = useState(false);
  const [leagues, setLeagues] = useState<League[]>([]);
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [currentSeason, setCurrentSeason] = useState(seasonParam);
  const [standings, setStandings] = useState<Standings[]>([]);
  const [eloRankings, setEloRankings] = useState<EloRanking[]>([]);
  const [activeTab, setActiveTab] = useState('standings');
  const [currentRound, setCurrentRound] = useState<number | null>(null);
  const [selectedRound, setSelectedRound] = useState<number | null>(null);
  
  // 加载联赛列表
  useEffect(() => {
    loadLeagues();
  }, []);
  
  // 加载选中联赛的赛季和排名数据
  useEffect(() => {
    if (leagueCode) {
      loadSeasonData();
    }
  }, [leagueCode, currentSeason]);
  
  const loadLeagues = async () => {
    try {
      const res = await getLeagues();
      if (res.data?.data?.leagues) {
        setLeagues(res.data.data.leagues);
      }
    } catch (error) {
      console.error('加载联赛列表失败:', error);
    }
  };
  
  const loadSeasonData = async () => {
    setLoading(true);
    try {
      // 加载赛季列表
      const seasonsRes = await getSeasons(leagueCode);
      if (seasonsRes.data?.data?.seasons) {
        setSeasons(seasonsRes.data.data.seasons);
      }
      
      // 并行加载积分榜和Elo排行
      const [standingsRes, eloRes] = await Promise.all([
        getStandings(leagueCode, currentSeason, selectedRound),
        getEloRanking(leagueCode, currentSeason, 20),
      ]);
      
      if (standingsRes.data?.data) {
        setStandings(standingsRes.data.data.standings || []);
        setCurrentRound(standingsRes.data.data.current_round);
      }
      
      if (eloRes.data?.data?.rankings) {
        setEloRankings(eloRes.data.data.rankings);
      }
    } catch (error) {
      console.error('加载数据失败:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const handleLeagueChange = (code: string) => {
    navigate(`/league/${code}`);
  };
  
  const handleSeasonChange = (season: string) => {
    setCurrentSeason(season);
    navigate(`/league/${leagueCode}/${season}`);
  };
  
  const currentLeague = leagues.find(l => l.league_code === leagueCode);
  
  // 积分榜表格列
  const standingsColumns = [
    { title: '排名', dataIndex: 'position', key: 'position', width: 60 },
    { title: '球队', dataIndex: 'team_name', key: 'team_name' },
    { title: '场次', dataIndex: 'played', key: 'played', width: 60 },
    { title: '胜', dataIndex: 'wins', key: 'wins', width: 50 },
    { title: '平', dataIndex: 'draws', key: 'draws', width: 50 },
    { title: '负', dataIndex: 'losses', key: 'losses', width: 50 },
    { title: '积分', dataIndex: 'points', key: 'points', width: 60 },
    { 
      title: 'Elo', 
      dataIndex: 'elo_rating', 
      key: 'elo_rating',
      width: 80,
      render: (val: number) => val?.toFixed(0) || '-'
    },
  ];
  
  return (
    <div className="league-data-center" style={{ padding: '20px' }}>
      {/* 头部 */}
      <Card 
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <span style={{ fontSize: '20px', fontWeight: 'bold' }}>
              {currentLeague?.league_name || leagueCode}
            </span>
            <Select 
              value={leagueCode} 
              onChange={handleLeagueChange}
              style={{ width: 150 }}
              placeholder="选择联赛"
            >
              {leagues.map(league => (
                <Option key={league.league_code} value={league.league_code}>
                  {league.league_name}
                </Option>
              ))}
            </Select>
          </div>
        }
        extra={
          <Select 
            value={currentSeason} 
            onChange={handleSeasonChange}
            style={{ width: 150 }}
            dropdownMatchSelectWidth={false}
          >
            {seasons.map(season => (
              <Option key={season.season} value={season.season}>
                {season.season_name || season.season}
              </Option>
            ))}
          </Select>
        }
      >
        <Row gutter={16}>
          <Col span={6}>
            <Statistic title="参赛球队" value={standings.length} suffix="支" />
          </Col>
          <Col span={6}>
            <Statistic title="当前轮次" value={seasons[0]?.current_round || 1} suffix="轮" />
          </Col>
          <Col span={6}>
            <Statistic title="Elo范围" value={eloRankings[0]?.elo_rating?.toFixed(0) || '-'} suffix="~" />
          </Col>
        </Row>
      </Card>
      
      {/* 标签页 */}
      <Card style={{ marginTop: 16 }}>
        <Tabs 
          activeKey={activeTab} 
          onChange={setActiveTab}
          tabBarStyle={{ marginBottom: 16 }}
        >
          <TabPane 
            tab={<span><TrophyOutlined /> 积分榜</span>} 
            key="standings"
          >
            <Spin spinning={loading}>
              <div style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
                <span>查看轮次:</span>
                <Select
                  value={selectedRound}
                  onChange={(val) => setSelectedRound(val)}
                  style={{ width: 120 }}
                  placeholder="最终积分榜"
                  allowClear
                >
                  {currentRound && Array.from({ length: currentRound }, (_, i) => i + 1).map(r => (
                    <Option key={r} value={r}>第{r}轮</Option>
                  ))}
                </Select>
                {selectedRound && (
                  <a onClick={() => setSelectedRound(null)}>显示最终积分榜</a>
                )}
              </div>
              <Table
                dataSource={standings.map((s, i) => ({ ...s, key: i }))}
                columns={standingsColumns}
                pagination={false}
                size="small"
                rowClassName={(_record: Standings, index: number) => index < 3 ? 'top-three' : ''}
              />
            </Spin>
          </TabPane>
          
          <TabPane 
            tab={<span><LineChartOutlined /> Elo排行</span>} 
            key="elo"
          >
            <EloRankingTable 
              data={eloRankings} 
              loading={loading}
            />
          </TabPane>
          
          <TabPane 
            tab={<span><BarChartOutlined /> Elo趋势</span>} 
            key="trend"
          >
            <EloTrendChart 
              leagueCode={leagueCode}
              season={currentSeason}
              teams={eloRankings.slice(0, 5).map(t => t.team_name)}
            />
          </TabPane>
          
          <TabPane 
            tab={<span><TeamOutlined /> 球队</span>} 
            key="teams"
          >
            <Row gutter={[16, 16]}>
              {eloRankings.slice(0, 10).map((team, i) => (
                <Col span={12} key={team.team_name}>
                  <Card size="small">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 'bold' }}>#{i + 1} {team.team_name}</span>
                      <span style={{ color: '#1890ff', fontWeight: 'bold' }}>{team.elo_rating.toFixed(0)}</span>
                    </div>
                    <Progress 
                      percent={(team.elo_rating / 1800) * 100} 
                      showInfo={false}
                      strokeColor="#1890ff"
                    />
                    <div style={{ fontSize: '12px', color: '#999' }}>
                      胜率: {team.win_rate?.toFixed(1)}% | 场次: {team.match_count}
                    </div>
                  </Card>
                </Col>
              ))}
            </Row>
          </TabPane>
          
          <TabPane 
            tab={<span><CalendarOutlined /> 赛程</span>} 
            key="schedule"
          >
            <ScheduleView 
              leagueCode={leagueCode} 
              season={currentSeason} 
            />
          </TabPane>
          
          <TabPane 
            tab={<span><PieChartOutlined /> 统计</span>} 
            key="stats"
          >
            <LeagueStatsView 
              leagueCode={leagueCode} 
              season={currentSeason} 
            />
          </TabPane>
        </Tabs>
      </Card>
    </div>
  );
};

export default LeagueDataCenter;
