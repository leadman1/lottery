/**
 * 联赛统计组件 - 增强版
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Progress, Empty, Table, Tag, List, Typography } from 'antd';
import ReactECharts from 'echarts-for-react';
import { 
  BarChartOutlined, TrophyOutlined, FireOutlined, 
  AimOutlined, HomeOutlined, BankOutlined, SafetyOutlined 
} from '@ant-design/icons';

const { Title, Text } = Typography;

interface Props {
  leagueCode: string;
  season: string;
}

interface EnhancedStats {
  basic: {
    total_matches: number;
    total_goals: number;
    avg_goals: number;
  };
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
  home_away_stats: {
    home: { wins: number; goals: number; avg_goals: number };
    away: { wins: number; goals: number; avg_goals: number };
  };
  goal_distribution: Record<number, number>;
  round_type_stats: {
    regular: { matches: number; home_wins: number; draws: number; away_wins: number; avg_goals: number };
    playoff: { matches: number; home_wins: number; draws: number; away_wins: number; avg_goals: number };
  };
  elo_stats: {
    avg_elo: number;
    max_elo: number;
    min_elo: number;
    top_teams: { team: string; elo: number }[];
    bottom_teams: { team: string; elo: number }[];
  };
  standings_stats: {
    champion: { team: string; points: number } | null;
    top_scorer: { team: string; goals: number } | null;
    best_defense: { team: string; goals_against: number } | null;
  };
}

const LeagueStatsView: React.FC<Props> = ({ leagueCode, season }) => {
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<EnhancedStats | null>(null);

  useEffect(() => {
    loadStats();
  }, [leagueCode, season]);

  const loadStats = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/league/${leagueCode}/${season}/stats`);
      const data = await res.json();
      if (data.code === 0 && data.data) {
        setStats(data.data);
      }
    } catch (error) {
      console.error('加载联赛统计失败:', error);
    } finally {
      setLoading(false);
    }
  };

  // 胜平负饼图
  const getResultChartOption = () => {
    if (!stats) return {};
    return {
      title: { text: '胜平负分布', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'item', formatter: '{b}: {c}场 ({d}%)' },
      legend: { bottom: 5 },
      series: [{
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['50%', '45%'],
        itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{c}场' },
        data: [
          { value: stats.result_stats.home_wins, name: '主胜', itemStyle: { color: '#f5222d' } },
          { value: stats.result_stats.draws, name: '平局', itemStyle: { color: '#faad14' } },
          { value: stats.result_stats.away_wins, name: '客胜', itemStyle: { color: '#1890ff' } },
        ],
      }],
    };
  };

  // 大小球饼图
  const getOverUnderChartOption = () => {
    if (!stats) return {};
    return {
      title: { text: '大小球分布', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'item', formatter: '{b}: {c}场 ({d}%)' },
      legend: { bottom: 5 },
      series: [{
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['50%', '45%'],
        itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{c}场' },
        data: [
          { value: stats.over_under_stats.over_25_rate, name: '大2.5球', itemStyle: { color: '#52c41a' } },
          { value: stats.over_under_stats.under_25_rate, name: '小2.5球', itemStyle: { color: '#722ed1' } },
        ],
      }],
    };
  };

  // 进球分布柱状图
  const getGoalDistributionChartOption = () => {
    if (!stats || !stats.goal_distribution) return {};
    const entries = Object.entries(stats.goal_distribution).slice(0, 10);
    return {
      title: { text: '进球数分布', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: entries.map(([k]) => `${k}球`) },
      yAxis: { type: 'value', name: '场次' },
      series: [{
        type: 'bar',
        data: entries.map(([_, v]) => v),
        itemStyle: { color: '#1890ff', borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'top' },
      }],
    };
  };

  // Elo统计柱状图
  const getEloChartOption = () => {
    if (!stats || !stats.elo_stats) return {};
    const top5 = stats.elo_stats.top_teams.slice(0, 5);
    return {
      title: { text: 'Elo排名 Top 5', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'value', name: 'Elo' },
      yAxis: { type: 'category', data: top5.map(t => t.team), inverse: true },
      series: [{
        type: 'bar',
        data: top5.map(t => t.elo),
        itemStyle: { 
          color: (params: any) => params.value >= 1600 ? '#f5222d' : params.value >= 1500 ? '#52c41a' : '#faad14'
        },
        label: { show: true, position: 'right', formatter: '{c}' },
      }],
    };
  };

  if (!stats) {
    return (
      <Card loading={loading}>
        <Empty description="暂无统计数据" />
      </Card>
    );
  }

  return (
    <Card loading={loading}>
      {/* ========== 基础统计 ========== */}
      <Title level={5}><FireOutlined /> 基础数据</Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Statistic title="总比赛数" value={stats.basic.total_matches} prefix={<TrophyOutlined />} />
        </Col>
        <Col span={6}>
          <Statistic title="总进球数" value={stats.basic.total_goals} suffix="球" />
        </Col>
        <Col span={6}>
          <Statistic title="场均进球" value={stats.basic.avg_goals} precision={2} suffix="球" />
        </Col>
        <Col span={6}>
          <Statistic 
            title="主场胜率" 
            value={stats.result_stats.home_win_rate} 
            precision={1} 
            suffix="%" 
            valueStyle={{ color: stats.result_stats.home_win_rate > 45 ? '#52c41a' : '#faad14' }}
          />
        </Col>
      </Row>

      {/* ========== 胜平负统计 ========== */}
      <Title level={5}><BarChartOutlined /> 胜平负统计</Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={8}>
          <Card size="small" style={{ borderColor: '#f5222d', background: '#fff2f0' }}>
            <Statistic title="主队获胜" value={stats.result_stats.home_wins} suffix="场" valueStyle={{ color: '#f5222d' }} />
            <Progress percent={stats.result_stats.home_win_rate} strokeColor="#f5222d" showInfo={false} />
            <Text type="secondary" style={{ fontSize: 12 }}>{stats.result_stats.home_win_rate.toFixed(1)}%</Text>
          </Card>
        </Col>
        <Col span={8}>
          <Card size="small" style={{ borderColor: '#faad14', background: '#fffbe6' }}>
            <Statistic title="平局" value={stats.result_stats.draws} suffix="场" valueStyle={{ color: '#faad14' }} />
            <Progress percent={stats.result_stats.draw_rate} strokeColor="#faad14" showInfo={false} />
            <Text type="secondary" style={{ fontSize: 12 }}>{stats.result_stats.draw_rate.toFixed(1)}%</Text>
          </Card>
        </Col>
        <Col span={8}>
          <Card size="small" style={{ borderColor: '#1890ff', background: '#e6f7ff' }}>
            <Statistic title="客队获胜" value={stats.result_stats.away_wins} suffix="场" valueStyle={{ color: '#1890ff' }} />
            <Progress percent={stats.result_stats.away_win_rate} strokeColor="#1890ff" showInfo={false} />
            <Text type="secondary" style={{ fontSize: 12 }}>{stats.result_stats.away_win_rate.toFixed(1)}%</Text>
          </Card>
        </Col>
      </Row>

      {/* ========== 主客场对比 ========== */}
      <Title level={5}><HomeOutlined /> 主客场对比</Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={12}>
          <Card size="small" title="主场数据" style={{ background: '#fff2f0' }}>
            <Row>
              <Col span={8}>
                <Statistic title="胜率" value={(stats.result_stats.home_wins / stats.basic.total_matches * 100).toFixed(1)} suffix="%" valueStyle={{ color: '#f5222d' }} />
              </Col>
              <Col span={8}>
                <Statistic title="进球" value={stats.home_away_stats.home.goals} />
              </Col>
              <Col span={8}>
                <Statistic title="场均" value={stats.home_away_stats.home.avg_goals.toFixed(2)} />
              </Col>
            </Row>
          </Card>
        </Col>
        <Col span={12}>
          <Card size="small" title="客场数据" style={{ background: '#e6f7ff' }}>
            <Row>
              <Col span={8}>
                <Statistic title="胜率" value={(stats.result_stats.away_wins / stats.basic.total_matches * 100).toFixed(1)} suffix="%" valueStyle={{ color: '#1890ff' }} />
              </Col>
              <Col span={8}>
                <Statistic title="进球" value={stats.home_away_stats.away.goals} />
              </Col>
              <Col span={8}>
                <Statistic title="场均" value={stats.home_away_stats.away.avg_goals.toFixed(2)} />
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>

      {/* ========== 常规赛 vs 季后赛 ========== */}
      {stats.round_type_stats.playoff.matches > 0 && (
        <>
          <Title level={5}><BankOutlined /> 常规赛 vs 季后赛</Title>
          <Row gutter={16} style={{ marginBottom: 24 }}>
            <Col span={12}>
              <Card size="small" title={`常规赛 (${stats.round_type_stats.regular.matches}场)`}>
                <Row>
                  <Col span={6}>
                    <Statistic title="主胜" value={stats.round_type_stats.regular.home_wins} valueStyle={{ color: '#f5222d' }} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="平局" value={stats.round_type_stats.regular.draws} valueStyle={{ color: '#faad14' }} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="客胜" value={stats.round_type_stats.regular.away_wins} valueStyle={{ color: '#1890ff' }} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="场均" value={stats.round_type_stats.regular.avg_goals} precision={2} />
                  </Col>
                </Row>
              </Card>
            </Col>
            <Col span={12}>
              <Card size="small" title={`季后赛 (${stats.round_type_stats.playoff.matches}场)`}>
                <Row>
                  <Col span={6}>
                    <Statistic title="主胜" value={stats.round_type_stats.playoff.home_wins} valueStyle={{ color: '#f5222d' }} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="平局" value={stats.round_type_stats.playoff.draws} valueStyle={{ color: '#faad14' }} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="客胜" value={stats.round_type_stats.playoff.away_wins} valueStyle={{ color: '#1890ff' }} />
                  </Col>
                  <Col span={6}>
                    <Statistic title="场均" value={stats.round_type_stats.playoff.avg_goals} precision={2} />
                  </Col>
                </Row>
              </Card>
            </Col>
          </Row>
        </>
      )}

      {/* ========== 排行榜 ========== */}
      <Title level={5}><TrophyOutlined /> 排行榜</Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        {stats.standings_stats.champion && (
          <Col span={8}>
            <Card size="small" title="联赛冠军" style={{ background: '#fff7e6' }}>
              <Tag color="gold">{stats.standings_stats.champion.team}</Tag>
              <Statistic title="积分" value={stats.standings_stats.champion.points} suffix="分" />
            </Card>
          </Col>
        )}
        {stats.standings_stats.top_scorer && (
          <Col span={8}>
            <Card size="small" title="进球最多" style={{ background: '#fff2f0' }}>
              <Tag color="red">{stats.standings_stats.top_scorer.team}</Tag>
              <Statistic title="进球" value={stats.standings_stats.top_scorer.goals} suffix="球" />
            </Card>
          </Col>
        )}
        {stats.standings_stats.best_defense && (
          <Col span={8}>
            <Card size="small" title="防守最佳" style={{ background: '#e6f7ff' }}>
              <Tag color="blue">{stats.standings_stats.best_defense.team}</Tag>
              <Statistic title="失球" value={stats.standings_stats.best_defense.goals_against} suffix="球" />
            </Card>
          </Col>
        )}
      </Row>

      {/* ========== Elo统计 ========== */}
      <Title level={5}><AimOutlined /> Elo统计</Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Statistic title="平均Elo" value={stats.elo_stats.avg_elo} precision={1} />
        </Col>
        <Col span={6}>
          <Statistic title="最高Elo" value={stats.elo_stats.max_elo} precision={1} valueStyle={{ color: '#f5222d' }} />
        </Col>
        <Col span={6}>
          <Statistic title="最低Elo" value={stats.elo_stats.min_elo} precision={1} valueStyle={{ color: '#1890ff' }} />
        </Col>
        <Col span={6}>
          <List
            size="small"
            header={<Text strong>Elo Top 3</Text>}
            dataSource={stats.elo_stats.top_teams.slice(0, 3)}
            renderItem={(item, index) => (
              <List.Item style={{ padding: '4px 0' }}>
                <Tag color={index === 0 ? 'gold' : index === 1 ? 'silver' : 'bronze'}>{index + 1}</Tag>
                <Text>{item.team}</Text>
                <Text type="secondary" style={{ marginLeft: 8 }}>{item.elo}</Text>
              </List.Item>
            )}
          />
        </Col>
      </Row>

      {/* ========== 图表 ========== */}
      <Title level={5}><BarChartOutlined /> 数据分布</Title>
      <Row gutter={24}>
        <Col span={8}>
          <ReactECharts option={getResultChartOption()} style={{ height: 250 }} />
        </Col>
        <Col span={8}>
          <ReactECharts option={getOverUnderChartOption()} style={{ height: 250 }} />
        </Col>
        <Col span={8}>
          <ReactECharts option={getGoalDistributionChartOption()} style={{ height: 250 }} />
        </Col>
      </Row>

      <Row gutter={24} style={{ marginTop: 24 }}>
        <Col span={12}>
          <ReactECharts option={getEloChartOption()} style={{ height: 300 }} />
        </Col>
        <Col span={12}>
          <Card size="small" title="Elo排名完整榜">
            <Table
              size="small"
              dataSource={[
                ...stats.elo_stats.top_teams.map((t, i) => ({ ...t, rank: i + 1, type: 'top' })),
                ...stats.elo_stats.bottom_teams.map((t, i) => ({ ...t, rank: stats.elo_stats.top_teams.length + i + 1, type: 'bottom' })),
              ]}
              columns={[
                { title: '排名', dataIndex: 'rank', width: 60 },
                { title: '球队', dataIndex: 'team' },
                { 
                  title: 'Elo', 
                  dataIndex: 'elo',
                  render: (elo: number) => <Text style={{ color: elo >= 1600 ? '#f5222d' : elo >= 1500 ? '#52c41a' : '#faad14' }}>{elo}</Text>
                },
              ]}
              pagination={false}
              rowClassName={(record) => record.type === 'top' ? 'top-row' : 'bottom-row'}
            />
          </Card>
        </Col>
      </Row>

      <style>{`
        .top-row { background: #fff7e6; }
        .bottom-row { background: #e6f7ff; }
      `}</style>
    </Card>
  );
};

export default LeagueStatsView;
