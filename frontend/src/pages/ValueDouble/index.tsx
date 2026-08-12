import { useState, useEffect } from 'react';
import { Card, Table, Tag, Button, Row, Col, Statistic, DatePicker, Space, Modal, Descriptions } from 'antd';
import { TrophyFilled, FireOutlined, DollarOutlined, PercentageOutlined, RiseOutlined } from '@ant-design/icons';
import api from '../../api';
import dayjs from 'dayjs';

const { RangePicker } = DatePicker;

interface DoubleOption {
  directions: string;
  prob_sum: number;
  double_odds: number;
  ev: number;
  is_high_odds: boolean;
  is_value: boolean;
}

interface Candidate {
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
  score: number;
  double_options: DoubleOption[];
  best_double: {
    directions: string;
    prob_sum: number;
    double_odds: number;
    ev: number;
  } | null;
}

interface BacktestResult {
  total_matches: number;
  total_hits: number;
  hit_rate: number;
  avg_odds: number;
  avg_ev: number;
  total_profit: number;
  roi: number;
  by_odds_range: OddsRangeStat[];
  records: BacktestRecord[];
}

interface OddsRangeStat {
  range: string;
  count: number;
  hit_count: number;
  hit_rate: number;
  avg_odds: number;
  avg_ev: number;
  total_profit: number;
  roi: number;
}

interface BacktestRecord {
  match_date: string;
  league: string;
  home_team: string;
  away_team: string;
  directions: string;
  double_odds: number;
  ev: number;
  actual_result: string;
  is_hit: boolean;
  profit: number;
}

export default function ValueDouble() {
  const [loading, setLoading] = useState(false);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [todayReport, setTodayReport] = useState<any>(null);
  const [backtestResult, setBacktestResult] = useState<BacktestResult | null>(null);
  const [statsSummary, setStatsSummary] = useState<any>(null);
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([
    dayjs().subtract(30, 'day'),
    dayjs()
  ]);
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);

  useEffect(() => {
    loadTodayReport();
    loadStatsSummary();
  }, []);

  const loadTodayReport = async () => {
    try {
      const res = await api.get('/value-doubles/today');
      setTodayReport(res.data);
    } catch (e) {
      console.error('Failed to load today report', e);
    }
  };

  const loadStatsSummary = async () => {
    try {
      const res = await api.get('/value-doubles/stats-summary');
      setStatsSummary(res.data);
    } catch (e) {
      console.error('Failed to load stats summary', e);
    }
  };

  const loadCandidates = async (date: string) => {
    setLoading(true);
    try {
      const res = await api.get(`/value-doubles/candidates?date_str=${date}`);
      setCandidates(res.data.candidates || []);
    } catch (e) {
      console.error('Failed to load candidates', e);
    } finally {
      setLoading(false);
    }
  };

  const runBacktest = async () => {
    if (!dateRange) return;
    setLoading(true);
    try {
      const res = await api.get('/value-doubles/backtest', {
        params: {
          start_date: dateRange[0].format('YYYY-MM-DD'),
          end_date: dateRange[1].format('YYYY-MM-DD'),
          min_odds: 1.8,
          min_ev: 0.0
        }
      });
      setBacktestResult(res.data);
    } catch (e) {
      console.error('Failed to run backtest', e);
    } finally {
      setLoading(false);
    }
  };

  const columns = [
    {
      title: '联赛',
      dataIndex: 'league',
      key: 'league',
      width: 100,
      render: (text: string) => <Tag color="blue">{text || '未知'}</Tag>
    },
    {
      title: '比赛',
      key: 'match',
      render: (_: any, record: Candidate) => (
        <span>{record.home_team} vs {record.away_team}</span>
      )
    },
    {
      title: '时间',
      dataIndex: 'match_time',
      key: 'match_time',
      width: 60
    },
    {
      title: '方向',
      key: 'directions',
      render: (_: any, record: Candidate) => (
        record.best_double ? (
          <Tag color="green">{record.best_double.directions}</Tag>
        ) : <span style={{ color: '#999' }}>-</span>
      )
    },
    {
      title: '概率和',
      dataIndex: 'best_double',
      key: 'prob_sum',
      width: 80,
      render: (bd: any) => bd ? `${(bd.prob_sum * 100).toFixed(1)}%` : '-'
    },
    {
      title: '双选赔率',
      dataIndex: 'best_double',
      key: 'double_odds',
      width: 90,
      render: (bd: any) => bd ? (
        <span style={{ color: '#f5222d', fontWeight: 'bold' }}>{bd.double_odds.toFixed(3)}</span>
      ) : '-'
    },
    {
      title: 'EV',
      dataIndex: 'best_double',
      key: 'ev',
      width: 80,
      render: (bd: any) => bd ? (
        <Tag color={bd.ev > 0 ? 'success' : 'error'}>
          {bd.ev > 0 ? '+' : ''}{bd.ev.toFixed(1)}%
        </Tag>
      ) : '-'
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      key: 'confidence',
      width: 80,
      render: (v: number) => `${(v * 100).toFixed(1)}%`
    },
    {
      title: '操作',
      key: 'action',
      width: 80,
      render: (_: any, record: Candidate) => (
        <Button type="link" size="small" onClick={() => setSelectedCandidate(record)}>
          详情
        </Button>
      )
    }
  ];

  const backtestColumns = [
    {
      title: '日期',
      dataIndex: 'match_date',
      key: 'match_date',
      width: 100
    },
    {
      title: '联赛',
      dataIndex: 'league',
      key: 'league',
      width: 80,
      render: (text: string) => <Tag color="blue">{text || '未知'}</Tag>
    },
    {
      title: '比赛',
      key: 'match',
      render: (_: any, record: BacktestRecord) => (
        <span>{record.home_team} vs {record.away_team}</span>
      )
    },
    {
      title: '双选方向',
      dataIndex: 'directions',
      key: 'directions',
      width: 100
    },
    {
      title: '赔率',
      dataIndex: 'double_odds',
      key: 'double_odds',
      width: 70
    },
    {
      title: 'EV',
      dataIndex: 'ev',
      key: 'ev',
      width: 70,
      render: (v: number) => (
        <span style={{ color: v > 0 ? '#52c41a' : '#f5222d' }}>
          {v > 0 ? '+' : ''}{v.toFixed(1)}%
        </span>
      )
    },
    {
      title: '实际结果',
      dataIndex: 'actual_result',
      key: 'actual_result',
      width: 80
    },
    {
      title: '命中',
      dataIndex: 'is_hit',
      key: 'is_hit',
      width: 60,
      render: (hit: boolean) => (
        <Tag color={hit ? 'success' : 'error'}>{hit ? '中' : '不中'}</Tag>
      )
    },
    {
      title: '收益',
      dataIndex: 'profit',
      key: 'profit',
      width: 70,
      render: (v: number) => (
        <span style={{ color: v > 0 ? '#52c41a' : '#f5222d' }}>
          {v > 0 ? '+' : ''}{v.toFixed(2)}
        </span>
      )
    }
  ];

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 24 }}>
        <TrophyFilled style={{ color: '#faad14', marginRight: 8 }} />
        高赔双选发现系统
      </h2>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="今日发现数"
              value={todayReport?.high_odds_count || 0}
              prefix={<FireOutlined />}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="平均赔率"
              value={todayReport?.avg_odds || 0}
              precision={2}
              prefix={<DollarOutlined />}
              valueStyle={{ color: '#f5222d' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="平均EV"
              value={todayReport?.avg_ev || 0}
              suffix="%"
              prefix={<RiseOutlined />}
              valueStyle={{ color: todayReport?.avg_ev > 0 ? '#52c41a' : '#f5222d' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="近30天命中率"
              value={statsSummary?.summary?.hit_rate || 0}
              suffix="%"
              prefix={<PercentageOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 今日发现列表 */}
      <Card
        title="今日高赔双选发现"
        extra={
          <Space>
            <Button onClick={() => loadCandidates(dayjs().format('YYYY-MM-DD'))}>
              刷新
            </Button>
          </Space>
        }
        style={{ marginBottom: 24 }}
      >
        <Table
          columns={columns}
          dataSource={candidates}
          rowKey="match_id"
          loading={loading}
          size="small"
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: '今日暂无高赔双选发现' }}
        />
      </Card>

      {/* 回测分析 */}
      <Card title="回测分析">
        <Space style={{ marginBottom: 16 }}>
          <RangePicker
            value={dateRange}
            onChange={(dates) => dates && setDateRange(dates as [dayjs.Dayjs, dayjs.Dayjs])}
          />
          <Button type="primary" onClick={runBacktest} loading={loading}>
            开始回测
          </Button>
        </Space>

        {backtestResult && (
          <>
            {/* 回测概览 */}
            <Row gutter={16} style={{ marginBottom: 16 }}>
              <Col span={4}>
                <Statistic title="总投注数" value={backtestResult.total_matches} />
              </Col>
              <Col span={4}>
                <Statistic title="命中数" value={backtestResult.total_hits} />
              </Col>
              <Col span={4}>
                <Statistic
                  title="命中率"
                  value={backtestResult.hit_rate}
                  suffix="%"
                  valueStyle={{ color: '#1890ff' }}
                />
              </Col>
              <Col span={4}>
                <Statistic title="平均赔率" value={backtestResult.avg_odds} precision={2} />
              </Col>
              <Col span={4}>
                <Statistic
                  title="平均EV"
                  value={backtestResult.avg_ev}
                  suffix="%"
                  valueStyle={{ color: backtestResult.avg_ev > 0 ? '#52c41a' : '#f5222d' }}
                />
              </Col>
              <Col span={4}>
                <Statistic
                  title="ROI"
                  value={backtestResult.roi}
                  suffix="%"
                  valueStyle={{ color: backtestResult.roi > 0 ? '#52c41a' : '#f5222d' }}
                />
              </Col>
            </Row>

            {/* 赔率区间统计 */}
            <Table
              title={() => '按赔率区间统计'}
              columns={[
                { title: '赔率区间', dataIndex: 'range', key: 'range' },
                { title: '场次', dataIndex: 'count', key: 'count' },
                { title: '命中数', dataIndex: 'hit_count', key: 'hit_count' },
                {
                  title: '命中率',
                  dataIndex: 'hit_rate',
                  key: 'hit_rate',
                  render: (v: number) => `${v.toFixed(1)}%`
                },
                {
                  title: '平均赔率',
                  dataIndex: 'avg_odds',
                  key: 'avg_odds',
                  render: (v: number) => v.toFixed(3)
                },
                {
                  title: '平均EV',
                  dataIndex: 'avg_ev',
                  key: 'avg_ev',
                  render: (v: number) => (
                    <span style={{ color: v > 0 ? '#52c41a' : '#f5222d' }}>
                      {v > 0 ? '+' : ''}{v.toFixed(1)}%
                    </span>
                  )
                },
                {
                  title: 'ROI',
                  dataIndex: 'roi',
                  key: 'roi',
                  render: (v: number) => (
                    <span style={{ color: v > 0 ? '#52c41a' : '#f5222d' }}>
                      {v > 0 ? '+' : ''}{v.toFixed(1)}%
                    </span>
                  )
                },
              ]}
              dataSource={backtestResult.by_odds_range}
              rowKey="range"
              pagination={false}
              size="small"
            />

            {/* 回测明细 */}
            <Table
              title={() => '回测明细（前100条）'}
              columns={backtestColumns}
              dataSource={backtestResult.records}
              rowKey={(record, index) => `${record.match_date}-${index}`}
              pagination={{ pageSize: 10 }}
              size="small"
              style={{ marginTop: 16 }}
            />
          </>
        )}
      </Card>

      {/* 详情弹窗 */}
      <Modal
        title="双选详情"
        open={!!selectedCandidate}
        onCancel={() => setSelectedCandidate(null)}
        footer={null}
        width={700}
      >
        {selectedCandidate && (
          <Descriptions bordered column={2}>
            <Descriptions.Item label="联赛">{selectedCandidate.league}</Descriptions.Item>
            <Descriptions.Item label="时间">{selectedCandidate.match_time}</Descriptions.Item>
            <Descriptions.Item label="比赛" span={2}>
              {selectedCandidate.home_team} vs {selectedCandidate.away_team}
            </Descriptions.Item>
            <Descriptions.Item label="主胜概率">{selectedCandidate.prob_home.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="主胜赔率">{selectedCandidate.odds_home.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="平局概率">{selectedCandidate.prob_draw.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="平局赔率">{selectedCandidate.odds_draw.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="客胜概率">{selectedCandidate.prob_away.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="客胜赔率">{selectedCandidate.odds_away.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="置信度">{(selectedCandidate.confidence * 100).toFixed(1)}%</Descriptions.Item>
            <Descriptions.Item label="综合评分">{selectedCandidate.score.toFixed(4)}</Descriptions.Item>
          </Descriptions>
        )}
        
        {selectedCandidate && (
          <Table
            title={() => '所有双选组合'}
            columns={[
              { title: '双选方向', dataIndex: 'directions', key: 'directions' },
              { title: '概率和', dataIndex: 'prob_sum', key: 'prob_sum', render: (v: number) => `${(v * 100).toFixed(1)}%` },
              { title: '双选赔率', dataIndex: 'double_odds', key: 'double_odds' },
              {
                title: 'EV',
                dataIndex: 'ev',
                key: 'ev',
                render: (v: number, record: any) => (
                  <span style={{ color: v > 0 ? '#52c41a' : '#f5222d' }}>
                    {v > 0 ? '+' : ''}{(v).toFixed(1)}%
                    {record.is_high_odds && <Tag color="gold" style={{ marginLeft: 4 }}>高赔</Tag>}
                    {record.is_value && <Tag color="success" style={{ marginLeft: 4 }}>有价值</Tag>}
                  </span>
                )
              },
            ]}
            dataSource={selectedCandidate.double_options}
            rowKey="directions"
            pagination={false}
            size="small"
          />
        )}
      </Modal>
    </div>
  );
}
