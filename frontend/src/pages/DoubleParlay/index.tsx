import { useState, useEffect } from 'react';
import { Card, Table, Tag, Button, Row, Col, Space, Select, message, Divider, Alert, Tabs, Statistic } from 'antd';
import { ThunderboltFilled, TrophyFilled, SettingOutlined, ReloadOutlined, HistoryOutlined } from '@ant-design/icons';
import api from '../../api';

interface MatchItem {
  match_id: number;
  league: string;
  home_team: string;
  away_team: string;
  match_time: string;
  prob_home: number;
  prob_draw: number;
  prob_away: number;
  odds_home: number;
  odds_draw: number;
  odds_away: number;
  confidence: number;
  recommended: boolean;
  recommend_reason: string;
  best_double: {
    direction1: string;
    direction2: string;
    prob_sum: number;
    double_odds: number;
    ev: number;
  } | null;
}

interface Config {
  bet_mode: string;
  base_stake: number;
  target_profit: number;
  max_round_losses: number;
}

interface ParlayRec {
  id: number;
  combo_id: string;
  combo_type: string;
  total_odds: number;
  confidence: number;
  matches: any[];
  status: string;
  stake: number;
  profit: number;
  bet_date: string;
  period: string;
  note: string;
  bet_mode: string;
  round_id: number;
  round_index: number;
  round_result: string;
}

interface Stats {
  total: number;
  won: number;
  lost: number;
  pending: number;
  hit_rate: number;
  total_stake: number;
  total_profit: number;
  roi: number;
  rounds: Record<string, { won: number; lost: number; ongoing: number }>;
}

export default function DoubleParlay() {
  const [loading, setLoading] = useState(false);
  const [matchesData, setMatchesData] = useState<{
    period: string;
    total_matches: number;
    recommended_count: number;
    matches: MatchItem[];
  } | null>(null);
  const [config, setConfig] = useState<Config>({
    bet_mode: 'fixed',
    base_stake: 10,
    target_profit: 1,
    max_round_losses: 8,
  });
  const [selectedRecord, setSelectedRecord] = useState<ParlayRec | null>(null);
  const [generating, setGenerating] = useState(false);
  const [records, setRecords] = useState<ParlayRec[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    loadConfig();
    loadMatches();
    loadRecords();
    loadStats();
  }, []);

  const loadConfig = async () => {
    try {
      const res = await api.get('/double-parlay/config');
      setConfig(res.data);
    } catch (e) {
      console.error('Failed to load config', e);
    }
  };

  const loadMatches = async () => {
    setLoading(true);
    try {
      const res = await api.get('/double-parlay/matches');
      setMatchesData(res.data);
    } catch (e) {
      console.error('Failed to load matches', e);
    } finally {
      setLoading(false);
    }
  };

  const loadRecords = async () => {
    try {
      const res = await api.get('/double-parlay/records');
      setRecords(res.data.records || []);
    } catch (e) {
      console.error('Failed to load records', e);
    }
  };

  const loadStats = async () => {
    try {
      const res = await api.get('/double-parlay/stats');
      setStats(res.data);
    } catch (e) {
      console.error('Failed to load stats', e);
    }
  };

  const handleConfigChange = async (key: string, value: any) => {
    try {
      await api.put('/double-parlay/config', { [key]: value });
      setConfig({ ...config, [key]: value });
      message.success('配置已保存');
    } catch (e) {
      message.error('保存配置失败');
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await api.post('/double-parlay/generate');
      if (res.data.generated) {
        message.success('双选2串1已生成！');
        setSelectedRecord(res.data.record);
        setMatchesData(res.data.matches);
        loadRecords();
        loadStats();
      } else {
        message.info(res.data.message);
      }
    } catch (e: any) {
      message.error(e.response?.data?.message || '生成失败');
    } finally {
      setGenerating(false);
    }
  };

  // 规则说明
  const rules = [
    ['固定模式', '每天固定投入基础金额（默认10元）'],
    ['回本追盈', '每轮从基础金额起投，命中即回本+盈利'],
    ['选择标准', '选择今天期次下有高赔双选的比赛'],
    ['2串1', '选择2场比赛的双选组合进行投注'],
  ];

  const columns = [
    {
      title: '序号',
      key: 'index',
      width: 60,
      render: (_: any, __: any, idx: number) => idx + 1,
    },
    {
      title: '状态',
      key: 'status',
      width: 80,
      render: (_: any, r: MatchItem) => {
        if (r.best_double) {
          if (r.best_double.ev > 0) {
            return <Tag color="green">有价值</Tag>;
          }
          return <Tag color="blue">有双选</Tag>;
        }
        return <Tag color="default">无</Tag>;
      },
    },
    {
      title: '联赛',
      dataIndex: 'league',
      key: 'league',
      width: 100,
      render: (text: string) => <Tag color="blue">{text || '未知'}</Tag>,
    },
    {
      title: '比赛',
      key: 'match',
      render: (_: any, r: MatchItem) => (
        <span>{r.home_team} vs {r.away_team}</span>
      ),
    },
    {
      title: '时间',
      dataIndex: 'match_time',
      key: 'match_time',
      width: 60,
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      key: 'confidence',
      width: 70,
      render: (v: number) => `${(v * 100).toFixed(0)}%`,
    },
    {
      title: '推荐双选',
      key: 'double',
      width: 140,
      render: (_: any, r: MatchItem) => {
        if (!r.best_double) {
          return <Tag color="default">-</Tag>;
        }
        const bd = r.best_double;
        return (
          <span>
            <Tag color="orange">{bd.direction1}+{bd.direction2}</Tag>
            <Tag color="red">{bd.double_odds.toFixed(3)}</Tag>
          </span>
        );
      },
    },
    {
      title: 'EV',
      key: 'ev',
      width: 70,
      render: (_: any, r: MatchItem) => {
        if (!r.best_double) return '-';
        const ev = r.best_double.ev;
        return (
          <Tag color={ev > 0 ? 'success' : 'error'}>
            {ev > 0 ? '+' : ''}{ev.toFixed(1)}%
          </Tag>
        );
      },
    },
  ];

  // 历史记录列
  const recordColumns = [
    {
      title: '日期',
      dataIndex: 'bet_date',
      key: 'bet_date',
      width: 100,
    },
    {
      title: '期次',
      dataIndex: 'period',
      key: 'period',
      width: 80,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 70,
      render: (v: string) => {
        if (v === 'won') return <Tag color="success">中</Tag>;
        if (v === 'lost') return <Tag color="error">黑</Tag>;
        return <Tag color="processing">待定</Tag>;
      },
    },
    {
      title: '投注内容',
      key: 'matches',
      render: (_: any, r: ParlayRec) => (
        <div style={{ fontSize: 12 }}>
          {r.matches?.map((m: any, i: number) => (
            <div key={i}>
              <Tag color="blue">{m.league}</Tag>
              {m.home_team} vs {m.away_team}
              <Tag color="orange" style={{ marginLeft: 4 }}>{m.direction_cn}</Tag>
            </div>
          ))}
        </div>
      ),
    },
    {
      title: '赔率',
      dataIndex: 'total_odds',
      key: 'total_odds',
      width: 70,
      render: (v: number) => <Tag color="red">{v?.toFixed(3)}</Tag>,
    },
    {
      title: '投入',
      dataIndex: 'stake',
      key: 'stake',
      width: 70,
      render: (v: number) => `${v}元`,
    },
    {
      title: '收益',
      dataIndex: 'profit',
      key: 'profit',
      width: 70,
      render: (v: number) => (
        <span style={{ color: v > 0 ? '#52c41a' : v < 0 ? '#f5222d' : '#666' }}>
          {v > 0 ? '+' : ''}{v?.toFixed(2)}
        </span>
      ),
    },
    {
      title: '模式',
      dataIndex: 'bet_mode',
      key: 'bet_mode',
      width: 80,
      render: (v: string) => v === 'fixed' ? '固定' : '追盈',
    },
  ];

  const recommendedMatches = matchesData?.matches?.filter(m => m.best_double) || [];
  const tierDesc = {
    fixed: '固定模式',
    recovery: '回本追盈',
  };

  const tabItems = [
    {
      key: 'parlay',
      label: '投注计划',
      children: (
        <>
          {/* 配置和操作 */}
          <Card style={{ marginBottom: 16 }}>
            <Row gutter={16} align="middle">
              <Col>
                <Space>
                  <span>投注模式：</span>
                  <Select
                    value={config.bet_mode}
                    onChange={(v) => handleConfigChange('bet_mode', v)}
                    style={{ width: 120 }}
                  >
                    <Select.Option value="fixed">固定模式</Select.Option>
                    <Select.Option value="recovery">回本追盈</Select.Option>
                  </Select>
                </Space>
              </Col>
              <Col>
                <Space>
                  <span>基础金额：</span>
                  <Select
                    value={config.base_stake}
                    onChange={(v) => handleConfigChange('base_stake', v)}
                    style={{ width: 100 }}
                  >
                    {[5, 10, 20, 50, 100].map(v => (
                      <Select.Option key={v} value={v}>{v}元</Select.Option>
                    ))}
                  </Select>
                </Space>
              </Col>
              <Col>
                <Button
                  type="primary"
                  icon={<TrophyFilled />}
                  onClick={handleGenerate}
                  loading={generating}
                  size="large"
                  style={{ background: '#fa8c16' }}
                >
                  自动出单
                </Button>
              </Col>
              <Col>
                <Button icon={<ReloadOutlined />} onClick={loadMatches}>
                  刷新
                </Button>
              </Col>
              <Col flex="auto">
                <div style={{ textAlign: 'right', color: '#666' }}>
                  期次：{matchesData?.period || '-'} | 
                  共{matchesData?.total_matches || 0}场比赛 | 
                  {recommendedMatches.length}场有双选
                </div>
              </Col>
            </Row>
          </Card>

          {/* 已生成投注单 */}
          {selectedRecord && (
            <Card
              title={
                <span>
                  <TrophyFilled style={{ color: '#fa8c16', marginRight: 8 }} />
                  今日投注单
                </span>
              }
              style={{ marginBottom: 16, background: '#fffbe6' }}
              extra={<Tag color="processing">{tierDesc[config.bet_mode as keyof typeof tierDesc] || config.bet_mode}</Tag>}
            >
              <Row gutter={16}>
                <Col span={4}>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: 24, fontWeight: 'bold', color: '#fa8c16' }}>
                      {selectedRecord.total_odds?.toFixed(3)}
                    </div>
                    <div style={{ color: '#666' }}>组合赔率</div>
                  </div>
                </Col>
                <Col span={4}>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: 24, fontWeight: 'bold', color: '#f5222d' }}>
                      {selectedRecord.stake}元
                    </div>
                    <div style={{ color: '#666' }}>投注金额</div>
                  </div>
                </Col>
                <Col span={4}>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ fontSize: 24, fontWeight: 'bold', color: '#1890ff' }}>
                      {(selectedRecord.confidence * 100).toFixed(0)}%
                    </div>
                    <div style={{ color: '#666' }}>置信度</div>
                  </div>
                </Col>
                <Col span={12}>
                  <div style={{ fontSize: 16 }}>
                    {selectedRecord.matches?.map((m: any, i: number) => (
                      <div key={i} style={{ marginBottom: 4 }}>
                        <Tag color="blue">{m.league}</Tag>
                        <span>{m.home_team} vs {m.away_team}</span>
                        <Divider type="vertical" />
                        <Tag color="orange">{m.direction_cn}</Tag>
                        <Tag color="red">{m.odds?.toFixed(3)}</Tag>
                        <span style={{ color: '#666' }}>({(m.prob * 100).toFixed(1)}%)</span>
                      </div>
                    ))}
                  </div>
                </Col>
              </Row>
            </Card>
          )}

          {/* 候选比赛详情 */}
          <Card
            title={
              <span>
                <SettingOutlined style={{ marginRight: 8 }} />
                候选比赛详情
              </span>
            }
          >
            <Alert
              message="说明"
              description={
                <ul style={{ margin: 0, paddingLeft: 20 }}>
                  <li><Tag color="green">有价值</Tag> 表示该双选组合EV为正</li>
                  <li><Tag color="blue">有双选</Tag> 表示有双选组合但EV为负或较低</li>
                  <li><Tag color="default">无</Tag> 表示无双选组合</li>
                </ul>
              }
              type="info"
              style={{ marginBottom: 16 }}
            />
            <Table
              columns={columns}
              dataSource={matchesData?.matches || []}
              rowKey="match_id"
              loading={loading}
              size="small"
              pagination={{ pageSize: 15 }}
            />
          </Card>
        </>
      ),
    },
    {
      key: 'history',
      label: (
        <span>
          <HistoryOutlined />
          历史记录
        </span>
      ),
      children: (
        <>
          {/* 统计数据 */}
          {stats && (
            <Row gutter={16} style={{ marginBottom: 16 }}>
              <Col span={4}>
                <Card>
                  <Statistic title="总投注" value={stats.total} />
                </Card>
              </Col>
              <Col span={4}>
                <Card>
                  <Statistic title="命中" value={stats.won} valueStyle={{ color: '#52c41a' }} />
                </Card>
              </Col>
              <Col span={4}>
                <Card>
                  <Statistic title="未中" value={stats.lost} valueStyle={{ color: '#f5222d' }} />
                </Card>
              </Col>
              <Col span={4}>
                <Card>
                  <Statistic title="命中率" value={stats.hit_rate} suffix="%" />
                </Card>
              </Col>
              <Col span={4}>
                <Card>
                  <Statistic title="总投入" value={stats.total_stake} prefix="¥" />
                </Card>
              </Col>
              <Col span={4}>
                <Card>
                  <Statistic 
                    title="总收益" 
                    value={stats.total_profit} 
                    prefix={stats.total_profit >= 0 ? '+' : ''}
                    valueStyle={{ color: stats.total_profit >= 0 ? '#52c41a' : '#f5222d' }}
                  />
                </Card>
              </Col>
            </Row>
          )}

          {/* 历史记录列表 */}
          <Card title="投注历史">
            <Table
              columns={recordColumns}
              dataSource={records}
              rowKey="id"
              size="small"
              pagination={{ pageSize: 10 }}
            />
          </Card>
        </>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 24 }}>
        <ThunderboltFilled style={{ color: '#faad14', marginRight: 8 }} />
        双选2串1计划倍投
      </h2>

      {/* 规则说明 */}
      <Card size="small" style={{ marginBottom: 16, background: '#fafafa' }}>
        <Row gutter={16}>
          {rules.map(([title, desc]) => (
            <Col span={6} key={title}>
              <div style={{ fontWeight: 'bold', color: '#333' }}>{title}</div>
              <div style={{ color: '#666', fontSize: 12 }}>{desc}</div>
            </Col>
          ))}
        </Row>
      </Card>

      <Tabs items={tabItems} defaultActiveKey="parlay" />
    </div>
  );
}
