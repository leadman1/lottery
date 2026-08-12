/**
 * 球队详情页
 */
import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Row, Col, Statistic, Table, Tag, Progress, Descriptions, Empty, Spin, Button } from 'antd';
import ReactECharts from 'echarts-for-react';
import { 
  ArrowLeftOutlined, 
  TrophyOutlined, 
  TeamOutlined, 
  LineChartOutlined,
  HomeOutlined,
  CarOutlined,
} from '@ant-design/icons';

interface EloHistoryItem {
  match_date: string;
  elo_before: number;
  elo_after: number;
  elo_change: number;
  opponent: string;
  is_home: boolean;
  home_score: number | null;
  away_score: number | null;
  actual_result: number;
}

interface TeamDetail {
  team: {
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
    home_record: {
      played: number;
      wins: number;
      draws: number;
      losses: number;
      goals_for: number;
      goals_against: number;
    };
    away_record: {
      played: number;
      wins: number;
      draws: number;
      losses: number;
      goals_for: number;
      goals_against: number;
    };
    elo_rating: number;
    elo_initial: number;
  };
  elo_history?: EloHistoryItem[];
}

const TeamDetailPage: React.FC = () => {
  const params = useParams();
  const navigate = useNavigate();
  const leagueCode = params.leagueCode || 'K1';
  const season = params.season || '2026';
  const teamName = decodeURIComponent(params.teamName || '');

  const [loading, setLoading] = useState(true);
  const [teamDetail, setTeamDetail] = useState<TeamDetail | null>(null);
  const [eloHistory, setEloHistory] = useState<EloHistoryItem[]>([]);

  useEffect(() => {
    if (teamName) {
      loadTeamDetail();
    }
  }, [leagueCode, season, teamName]);

  const loadTeamDetail = async () => {
    setLoading(true);
    try {
      // 并行加载球队详情和Elo历史
      const [detailRes, historyRes] = await Promise.all([
        fetch(`/api/league/${leagueCode}/${season}/team/${encodeURIComponent(teamName)}`),
        fetch(`/api/league/team/${leagueCode}/${encodeURIComponent(teamName)}/history?limit=20`),
      ]);
      
      const detailData = await detailRes.json();
      const historyData = await historyRes.json();
      
      if (detailData.code === 0 && detailData.data) {
        setTeamDetail(detailData.data);
      }
      
      if (historyData.code === 0 && historyData.data?.history) {
        setEloHistory(historyData.data.history);
      }
    } catch (error) {
      console.error('加载球队详情失败:', error);
    } finally {
      setLoading(false);
    }
  };

  // Elo历史图表配置
  const getEloChartOption = () => {
    if (!eloHistory?.length) return {};
    
    const history = eloHistory.slice(-20); // 最近20场
    const xAxisData = history.map((_, i) => `第${i + 1}场`);
    const eloData = history.map(h => h.elo_after);
    const changeData = history.map(h => h.elo_change);

    return {
      title: {
        text: 'Elo变化趋势（近20场）',
        left: 'center',
      },
      tooltip: {
        trigger: 'axis',
        formatter: (params: any[]) => {
          const h = history[params[0].dataIndex];
          return `
            <div>
              <div><strong>vs ${h.opponent} (${h.is_home ? '主' : '客'})</strong></div>
              <div>比分: ${h.home_score ?? '-'} - ${h.away_score ?? '-'}</div>
              <div>Elo: ${h.elo_before.toFixed(1)} → ${h.elo_after.toFixed(1)}</div>
              <div style="color: ${h.elo_change >= 0 ? '#52c41a' : '#ff4d4f'}">
                变化: ${h.elo_change >= 0 ? '+' : ''}${h.elo_change.toFixed(1)}
              </div>
            </div>
          `;
        },
      },
      legend: {
        data: ['Elo评分', 'Elo变化'],
        top: 30,
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '10%',
        top: 80,
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: xAxisData,
        boundaryGap: false,
      },
      yAxis: [
        {
          type: 'value',
          name: 'Elo评分',
          min: (value: any) => Math.floor(value.min / 50) * 50 - 50,
        },
        {
          type: 'value',
          name: '变化',
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: 'Elo评分',
          type: 'line',
          smooth: true,
          data: eloData,
          lineStyle: { width: 2 },
          itemStyle: { color: '#1890ff' },
          areaStyle: { color: 'rgba(24, 144, 255, 0.1)' },
        },
        {
          name: 'Elo变化',
          type: 'bar',
          yAxisIndex: 1,
          data: changeData.map(c => ({
            value: c,
            itemStyle: { color: c >= 0 ? '#52c41a' : '#ff4d4f' },
          })),
        },
      ],
    };
  };

  // 近期战绩表格
  const recentMatchColumns = [
    {
      title: '日期',
      dataIndex: 'match_date',
      key: 'match_date',
      width: 100,
    },
    {
      title: '赛事',
      key: 'match',
      render: (_: any, record: EloHistoryItem) => (
        <span>
          {record.is_home ? <HomeOutlined /> : <CarOutlined />}
          {' vs '}
          {record.opponent}
        </span>
      ),
    },
    {
      title: '比分',
      key: 'score',
      width: 100,
      render: (_: any, record: EloHistoryItem) => {
        if (record.home_score === null) return <Tag>待赛</Tag>;
        return (
          <span style={{ fontWeight: 'bold' }}>
            {record.home_score} - {record.away_score}
          </span>
        );
      },
    },
    {
      title: '结果',
      dataIndex: 'actual_result',
      key: 'actual_result',
      width: 80,
      render: (result: number) => {
        // actual_result: 1.0=胜, 0.5=平, 0.0=负
        const map: Record<number, { color: string; text: string }> = {
          1: { color: 'success', text: '胜' },
          0.5: { color: 'warning', text: '平' },
          0: { color: 'error', text: '负' },
        };
        const r = map[result] || { color: 'default', text: String(result) };
        return <Tag color={r.color}>{r.text}</Tag>;
      },
    },
    {
      title: 'Elo变化',
      key: 'elo_change',
      width: 100,
      render: (_: any, record: EloHistoryItem) => (
        <span style={{ 
          color: record.elo_change >= 0 ? '#52c41a' : '#ff4d4f',
          fontWeight: 'bold',
        }}>
          {record.elo_change >= 0 ? '+' : ''}{record.elo_change.toFixed(1)}
        </span>
      ),
    },
  ];

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
        <div style={{ marginTop: 16 }}>加载中...</div>
      </div>
    );
  }

  if (!teamDetail?.team) {
    return (
      <Card>
        <Empty description="未找到球队数据" />
        <Button type="primary" onClick={() => navigate(-1)} style={{ marginTop: 16 }}>
          返回上一页
        </Button>
      </Card>
    );
  }

  const { team, elo_history } = teamDetail;

  return (
    <div style={{ padding: 16 }}>
      {/* 头部 */}
      <Card 
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <Button 
              type="text" 
              icon={<ArrowLeftOutlined />} 
              onClick={() => navigate(-1)}
            />
            <TeamOutlined />
            <span style={{ fontSize: 20, fontWeight: 'bold' }}>{team.team_name}</span>
            <Tag color="blue">{leagueCode} {season}</Tag>
          </div>
        }
      >
        <Row gutter={24}>
          <Col span={6}>
            <Statistic
              title="联赛排名"
              value={team.position}
              prefix={<TrophyOutlined />}
              valueStyle={{ color: team.position <= 3 ? '#faad14' : '#1890ff' }}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="积分"
              value={team.points}
              suffix="分"
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="Elo评分"
              value={team.elo_rating}
              precision={1}
              suffix="分"
              valueStyle={{ color: team.elo_rating >= 1600 ? '#52c41a' : team.elo_rating >= 1500 ? '#1890ff' : '#ff4d4f' }}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="胜率"
              value={((team.wins / team.played) * 100).toFixed(1)}
              precision={1}
              suffix="%"
              valueStyle={{ color: (team.wins / team.played) >= 0.5 ? '#52c41a' : '#faad14' }}
            />
          </Col>
        </Row>
      </Card>

      {/* 战绩统计 */}
      <Card title="赛季战绩" style={{ marginTop: 16 }}>
        <Row gutter={16}>
          <Col span={4}>
            <Statistic title="比赛场次" value={team.played} suffix="场" />
          </Col>
          <Col span={4}>
            <Statistic 
              title="胜" 
              value={team.wins} 
              valueStyle={{ color: '#52c41a' }}
            />
          </Col>
          <Col span={4}>
            <Statistic 
              title="平" 
              value={team.draws} 
              valueStyle={{ color: '#faad14' }}
            />
          </Col>
          <Col span={4}>
            <Statistic 
              title="负" 
              value={team.losses} 
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Col>
          <Col span={4}>
            <Statistic 
              title="进球" 
              value={team.goals_for} 
              suffix={`失球: ${team.goals_against}`}
            />
          </Col>
          <Col span={4}>
            <Statistic 
              title="净胜球" 
              value={`${team.goal_diff >= 0 ? '+' : ''}${team.goal_diff}`}
              valueStyle={{ color: team.goal_diff >= 0 ? '#52c41a' : '#ff4d4f' }}
            />
          </Col>
        </Row>
      </Card>

      {/* 主客场战绩 */}
      <Card title="主客场战绩" style={{ marginTop: 16 }}>
        <Row gutter={16}>
          <Col span={12}>
            <Card size="small" title={<><HomeOutlined /> 主场</>}>
              <Row gutter={16}>
                <Col span={8}>
                  <Statistic title="场次" value={team.home_record.played} />
                </Col>
                <Col span={8}>
                  <Statistic title="胜/平/负" value={`${team.home_record.wins}/${team.home_record.draws}/${team.home_record.losses}`} />
                </Col>
                <Col span={8}>
                  <Statistic title="进球/失球" value={`${team.home_record.goals_for}/${team.home_record.goals_against}`} />
                </Col>
              </Row>
              <div style={{ marginTop: 8 }}>
                <span>胜率: </span>
                <Progress 
                  percent={team.home_record.played > 0 ? (team.home_record.wins / team.home_record.played * 100) : 0}
                  format={(p) => `${p?.toFixed(1)}%`}
                  strokeColor="#f5222d"
                />
              </div>
            </Card>
          </Col>
          <Col span={12}>
            <Card size="small" title={<><CarOutlined /> 客场</>}>
              <Row gutter={16}>
                <Col span={8}>
                  <Statistic title="场次" value={team.away_record.played} />
                </Col>
                <Col span={8}>
                  <Statistic title="胜/平/负" value={`${team.away_record.wins}/${team.away_record.draws}/${team.away_record.losses}`} />
                </Col>
                <Col span={8}>
                  <Statistic title="进球/失球" value={`${team.away_record.goals_for}/${team.away_record.goals_against}`} />
                </Col>
              </Row>
              <div style={{ marginTop: 8 }}>
                <span>胜率: </span>
                <Progress 
                  percent={team.away_record.played > 0 ? (team.away_record.wins / team.away_record.played * 100) : 0}
                  format={(p) => `${p?.toFixed(1)}%`}
                  strokeColor="#1890ff"
                />
              </div>
            </Card>
          </Col>
        </Row>
      </Card>

      {/* Elo变化趋势图 */}
      {eloHistory?.length > 0 && (
        <Card title={<><LineChartOutlined /> Elo变化趋势</>} style={{ marginTop: 16 }}>
          <ReactECharts
            option={getEloChartOption()}
            style={{ height: 350 }}
            opts={{ renderer: 'canvas' }}
          />
        </Card>
      )}

      {/* 近期战绩 */}
      {eloHistory?.length > 0 && (
        <Card title="近期战绩（最近20场）" style={{ marginTop: 16 }}>
          <Table
            dataSource={eloHistory.slice(-20).reverse().map((h, i) => ({ ...h, key: i }))}
            columns={recentMatchColumns}
            pagination={false}
            size="small"
          />
        </Card>
      )}
    </div>
  );
};

export default TeamDetailPage;
