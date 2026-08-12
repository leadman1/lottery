import React, { useState } from 'react';
import { 
  Card, Row, Col, Table, Tag, Button, DatePicker, 
  Statistic, Empty, Space, Alert, Collapse, Tooltip, Switch
} from 'antd';
import { 
  ThunderboltOutlined, TrophyOutlined, BankOutlined, FireOutlined,
  CheckCircleOutlined, CloseCircleOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';
import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

const { RangePicker } = DatePicker;
const { Panel } = Collapse;

interface OddsRangeStat {
  count: number;
  hits: number;
  hit_rate: number;
  avg_odds: number;
  roi: number;
}

interface BacktestRecord {
  match_id: number;
  match_date: string;
  league: string;
  home_team: string;
  away_team: string;
  model_probs: { home: number; draw: number; away: number };
  odds: { home: number; draw: number; away: number };
  direction_evs: { direction: string; prob: number; odds: number; ev: number }[];
  selected: { directions: string; prob_sum: number; market_odds: number; avg_ev: number };
  selection_reason: string;
  actual_result: string;
  is_hit: boolean;
  profit: number;
  odds_range: string;
}

interface StrategyResult {
  name: string;
  description: string;
  total_bets: number;
  total_hits: number;
  hit_rate: number;
  avg_odds: number;
  avg_ev: number;
  roi: number;
  by_odds_range: Record<string, OddsRangeStat>;
  records: BacktestRecord[];
}

interface CompareResult {
  date_range: string;
  min_odds: number;
  strategy_A: StrategyResult;
  strategy_B: StrategyResult;
  strategy_C: StrategyResult;
  best_strategy: { type: string; name: string; roi: number };
}

const ValueDoubleV2: React.FC = () => {
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [compareResult, setCompareResult] = useState<CompareResult | null>(null);
  const [selectedStrategy, setSelectedStrategy] = useState<string>('B');
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([
    dayjs().subtract(7, 'day'),
    dayjs()
  ]);
  const [useHistoryData, setUseHistoryData] = useState(false);  // 是否使用历史数据
  const [historyLeagues, setHistoryLeagues] = useState<{id: string; name: string; total_matches: number}[]>([]);

  // 获取历史联赛列表
  const fetchHistoryLeagues = async () => {
    try {
      const res = await api.get('/value-doubles-v2/history/leagues');
      setHistoryLeagues(res.data.leagues || []);
    } catch (err) {
      console.error('获取联赛列表失败', err);
    }
  };

  // 运行回测
  const runBacktest = async () => {
    setBacktestLoading(true);
    try {
      if (useHistoryData) {
        // 使用历史数据回测
        const res = await api.get('/value-doubles-v2/history/backtest-all', {
          params: { min_odds: 1.8 }
        });
        // 转换历史数据格式
        const data = res.data;
        setCompareResult({
          date_range: data.date_range,
          min_odds: 1.8,
          strategy_A: data.strategy_A,
          strategy_B: data.strategy_B,
          strategy_C: data.strategy_C,
          best_strategy: data.best_strategy
        });
      } else {
        // 使用实时数据回测
        const [start, end] = dateRange;
        const res = await api.get('/value-doubles-v2/backtest-compare', {
          params: {
            start_date: start.format('YYYY-MM-DD'),
            end_date: end.format('YYYY-MM-DD'),
            min_odds: 1.8
          }
        });
        setCompareResult(res.data);
      }
    } catch (err: any) {
      console.error('回测失败', err);
      alert('回测失败: ' + (err.message || '未知错误'));
    } finally {
      setBacktestLoading(false);
    }
  };

  // 策略颜色配置
  const strategyColors: Record<string, { bg: string; border: string; icon: React.ReactNode; name: string }> = {
    A: { bg: '#f6ffed', border: '#52c41a', icon: <BankOutlined />, name: '保守' },
    B: { bg: '#fff7e6', border: '#fa8c16', icon: <ThunderboltOutlined />, name: '进取' },
    C: { bg: '#e6f7ff', border: '#1890ff', icon: <FireOutlined />, name: '门槛' }
  };

  // 获取当前策略结果
  const currentResult = compareResult?.[`strategy_${selectedStrategy}` as keyof CompareResult] as StrategyResult | undefined;

  // 明细表格列
  const detailColumns = [
    { 
      title: '日期', 
      dataIndex: 'match_date', 
      key: 'match_date',
      width: 90,
      render: (v: string) => v.split('-').slice(1).join('/')
    },
    { 
      title: '联赛', 
      dataIndex: 'league', 
      key: 'league',
      width: 80,
      ellipsis: true
    },
    { 
      title: '比赛', 
      key: 'match',
      width: 140,
      render: (_: any, r: BacktestRecord) => `${r.home_team} vs ${r.away_team}`
    },
    { 
      title: '模型概率', 
      key: 'model_probs',
      width: 180,
      render: (_: any, r: BacktestRecord) => (
        <Space size={4}>
          <Tooltip title={`主胜概率: ${r.model_probs.home}%`}>
            <Tag color="red">主{r.model_probs.home}%</Tag>
          </Tooltip>
          <Tooltip title={`平局概率: ${r.model_probs.draw}%`}>
            <Tag color="blue">平{r.model_probs.draw}%</Tag>
          </Tooltip>
          <Tooltip title={`客胜概率: ${r.model_probs.away}%`}>
            <Tag color="green">客{r.model_probs.away}%</Tag>
          </Tooltip>
        </Space>
      )
    },
    { 
      title: '各方向EV', 
      key: 'direction_evs',
      width: 200,
      render: (_: any, r: BacktestRecord) => (
        <Space size={2}>
          {r.direction_evs.map((ev, i) => (
            <Tooltip key={i} title={`${ev.direction}: 概率${ev.prob}%, 赔率${ev.odds}, EV${ev.ev > 0 ? '+' : ''}${ev.ev}%`}>
              <Tag color={ev.ev > 0 ? 'green' : 'default'} style={{ fontSize: 11 }}>
                {ev.direction[0]}: {ev.ev > 0 ? '+' : ''}{ev.ev}%
              </Tag>
            </Tooltip>
          ))}
        </Space>
      )
    },
    { 
      title: '选择', 
      key: 'selected',
      width: 140,
      render: (_: any, r: BacktestRecord) => (
        <div>
          <Tag color="orange">{r.selected.directions}</Tag>
          <div style={{ fontSize: 11, color: '#888' }}>
            概率: {r.selected.prob_sum}% | 赔率: {r.selected.market_odds}
          </div>
        </div>
      )
    },
    { 
      title: '选择原因', 
      dataIndex: 'selection_reason', 
      key: 'selection_reason',
      width: 200,
      render: (v: string) => (
        <Tooltip title={v}>
          <span style={{ fontSize: 11, color: '#666' }}>{v}</span>
        </Tooltip>
      )
    },
    { 
      title: '赛果', 
      dataIndex: 'actual_result', 
      key: 'actual_result',
      width: 70,
      render: (v: string, r: BacktestRecord) => (
        <Tag color={r.is_hit ? 'green' : 'red'}>
          {v}
        </Tag>
      )
    },
    { 
      title: '结果', 
      key: 'result',
      width: 70,
      render: (_: any, r: BacktestRecord) => (
        <span style={{ color: r.is_hit ? '#52c41a' : '#ff4d4f', fontWeight: 'bold' }}>
          {r.is_hit ? <CheckCircleOutlined /> : <CloseCircleOutlined />}
          {' '}{r.is_hit ? `+${r.profit.toFixed(2)}` : r.profit.toFixed(2)}
        </span>
      )
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      {/* 页面标题 */}
      <div style={{ marginBottom: 24 }}>
        <h2 style={{ margin: 0 }}>
          <ThunderboltOutlined style={{ marginRight: 8 }} />
          高赔双选发现系统 V2
        </h2>
        <p style={{ color: '#666', marginTop: 8 }}>
          基于正确EV公式的3种策略对比分析 | EV = 模型概率 × 赔率 - 1
        </p>
      </div>

      {/* 回测控制 */}
      <Card style={{ marginBottom: 24 }}>
        <Space size="large" wrap>
          {/* 历史数据开关 */}
          <Space>
            <span>使用历史数据：</span>
            <Switch 
              checked={useHistoryData}
              onChange={(checked) => {
                setUseHistoryData(checked);
                if (checked && historyLeagues.length === 0) {
                  fetchHistoryLeagues();
                }
              }}
            />
            {useHistoryData && (
              <Tag color="blue">全{historyLeagues.length}个联赛</Tag>
            )}
          </Space>
          
          {!useHistoryData && (
            <>
              <span>回测日期范围：</span>
              <RangePicker 
                value={dateRange}
                onChange={(dates) => dates && setDateRange(dates as [dayjs.Dayjs, dayjs.Dayjs])}
              />
            </>
          )}
          
          {useHistoryData && (
            <Alert 
              message={`将回测所有 ${historyLeagues.reduce((s, l) => s + l.total_matches, 0).toLocaleString()} 场历史比赛`}
              type="info" 
              showIcon 
              style={{ display: 'inline-block' }}
            />
          )}
          
          <Button 
            type="primary" 
            icon={<TrophyOutlined />}
            onClick={runBacktest}
            loading={backtestLoading}
          >
            运行策略对比回测
          </Button>
        </Space>
      </Card>

      {/* 回测结果 */}
      {compareResult ? (
        <>
          {/* 最佳策略提示 */}
          <Alert
            message={`最佳策略: ${compareResult.best_strategy.type} (${compareResult.best_strategy.name})`}
            description={`ROI: +${compareResult.best_strategy.roi.toFixed(2)}%`}
            type="success"
            showIcon
            icon={<TrophyOutlined />}
            style={{ marginBottom: 24 }}
          />

          {/* 策略对比总览 */}
          <Row gutter={16} style={{ marginBottom: 24 }}>
            {(['A', 'B', 'C'] as const).map(key => {
              const result = compareResult[`strategy_${key}` as keyof CompareResult] as StrategyResult;
              const colors = strategyColors[key];
              const isBest = compareResult.best_strategy.type === key;
              
              return (
                <Col span={8} key={key}>
                  <Card 
                    style={{ 
                      background: colors.bg,
                      borderColor: isBest ? '#fa8c16' : colors.border,
                      borderWidth: isBest ? 2 : 1,
                      cursor: 'pointer'
                    }}
                    onClick={() => setSelectedStrategy(key)}
                    hoverable
                  >
                    {isBest && (
                      <Tag color="orange" style={{ position: 'absolute', top: 8, right: 8 }}>
                        最佳
                      </Tag>
                    )}
                    <Space>
                      {colors.icon}
                      <span style={{ fontWeight: 'bold' }}>{colors.name}策略({key})</span>
                    </Space>
                    <p style={{ fontSize: 12, color: '#888', margin: '4px 0 12px' }}>
                      {result.description}
                    </p>
                    
                    <Row gutter={8}>
                      <Col span={12}>
                        <Statistic 
                          title="总注数" 
                          value={result.total_bets} 
                          valueStyle={{ fontSize: 20 }}
                        />
                      </Col>
                      <Col span={12}>
                        <Statistic 
                          title="命中率" 
                          value={result.hit_rate} 
                          suffix="%"
                          valueStyle={{ 
                            fontSize: 20,
                            color: result.hit_rate > 50 ? '#52c41a' : '#ff4d4f'
                          }}
                        />
                      </Col>
                    </Row>
                    
                    <Statistic 
                      title="ROI" 
                      value={result.roi} 
                      suffix="%"
                      valueStyle={{ 
                        fontSize: 24,
                        color: result.roi > 0 ? '#52c41a' : '#ff4d4f',
                        fontWeight: 'bold'
                      }}
                    />
                  </Card>
                </Col>
              );
            })}
          </Row>

          {/* 策略详细对比表 */}
          <Card title="策略指标对比" style={{ marginBottom: 24 }}>
            <Table
              dataSource={[
                { key: '1', metric: '总投注数', A: compareResult.strategy_A.total_bets, B: compareResult.strategy_B.total_bets, C: compareResult.strategy_C.total_bets },
                { key: '2', metric: '命中数', A: compareResult.strategy_A.total_hits, B: compareResult.strategy_B.total_hits, C: compareResult.strategy_C.total_hits },
                { key: '3', metric: '命中率', A: `${compareResult.strategy_A.hit_rate.toFixed(1)}%`, B: `${compareResult.strategy_B.hit_rate.toFixed(1)}%`, C: `${compareResult.strategy_C.hit_rate.toFixed(1)}%` },
                { key: '4', metric: '平均赔率', A: compareResult.strategy_A.avg_odds.toFixed(3), B: compareResult.strategy_B.avg_odds.toFixed(3), C: compareResult.strategy_C.avg_odds.toFixed(3) },
                { key: '5', metric: 'ROI', A: `${compareResult.strategy_A.roi.toFixed(1)}%`, B: `${compareResult.strategy_B.roi.toFixed(1)}%`, C: `${compareResult.strategy_C.roi.toFixed(1)}%`, highlight: true },
              ]}
              columns={[
                { title: '指标', dataIndex: 'metric', key: 'metric', width: 120 },
                { 
                  title: '策略A(保守)', 
                  dataIndex: 'A', 
                  key: 'A',
                  render: (v: any, r: any) => <span style={{ color: r.highlight && Number(v) > 0 ? '#52c41a' : undefined, fontWeight: r.highlight ? 'bold' : undefined }}>{v}</span>
                },
                { 
                  title: '策略B(进取)', 
                  dataIndex: 'B', 
                  key: 'B',
                  render: (v: any, r: any) => <span style={{ color: r.highlight && Number(v) > 0 ? '#52c41a' : undefined, fontWeight: compareResult.best_strategy.type === 'B' ? 'bold' : undefined }}>{v}</span>
                },
                { 
                  title: '策略C(门槛)', 
                  dataIndex: 'C', 
                  key: 'C',
                  render: (v: any, r: any) => <span style={{ color: r.highlight && Number(v) > 0 ? '#52c41a' : undefined, fontWeight: r.highlight ? 'bold' : undefined }}>{v}</span>
                },
              ]}
              pagination={false}
              size="small"
            />
          </Card>

          {/* 回测明细 */}
          {currentResult && (
            <Card 
              title={
                <Space>
                  <span>回测明细 - 策略{selectedStrategy}({strategyColors[selectedStrategy].name})</span>
                  <Tag>{currentResult.records.length} 注</Tag>
                  <Tag color={currentResult.hit_rate > 50 ? 'green' : 'red'}>
                    命中率 {currentResult.hit_rate.toFixed(1)}%
                  </Tag>
                  <Tag color={currentResult.roi > 0 ? 'green' : 'red'}>
                    ROI {currentResult.roi.toFixed(1)}%
                  </Tag>
                </Space>
              }
              style={{ marginBottom: 24 }}
            >
              <Table
                dataSource={currentResult.records}
                columns={detailColumns}
                rowKey={(r) => `${r.match_date}-${r.match_id}`}
                size="small"
                pagination={{ pageSize: 20, showTotal: (t: number) => `共 ${t} 条` }}
                rowClassName={(r) => r.is_hit ? 'ant-table-row-hit' : 'ant-table-row-miss'}
              />
            </Card>
          )}

          {/* 赔率区间明细 */}
          <Collapse>
            <Panel header="按赔率区间明细" key="odds-range">
              <Table
                dataSource={[
                  { range: '1.8-2.0', A: compareResult.strategy_A.by_odds_range?.['1.8-2.0'], B: compareResult.strategy_B.by_odds_range?.['1.8-2.0'], C: compareResult.strategy_C.by_odds_range?.['1.8-2.0'] },
                  { range: '2.0-2.5', A: compareResult.strategy_A.by_odds_range?.['2.0-2.5'], B: compareResult.strategy_B.by_odds_range?.['2.0-2.5'], C: compareResult.strategy_C.by_odds_range?.['2.0-2.5'] },
                  { range: '2.5-3.0', A: compareResult.strategy_A.by_odds_range?.['2.5-3.0'], B: compareResult.strategy_B.by_odds_range?.['2.5-3.0'], C: compareResult.strategy_C.by_odds_range?.['2.5-3.0'] },
                  { range: '3.0+', A: compareResult.strategy_A.by_odds_range?.['3.0+'], B: compareResult.strategy_B.by_odds_range?.['3.0+'], C: compareResult.strategy_C.by_odds_range?.['3.0+'] },
                ]}
                columns={[
                  { title: '赔率区间', dataIndex: 'range', key: 'range', width: 100 },
                  ...(['A', 'B', 'C'] as const).map(key => ({
                    title: `策略${key}(${strategyColors[key].name})`,
                    key,
                    render: (_: any, record: any) => {
                      const data = record[key];
                      if (!data) return '-';
                      return (
                        <div>
                          <div>注数: {data.count} | 命中: {data.hits}</div>
                          <div>命中率: <span style={{ color: data.hit_rate > 50 ? '#52c41a' : '#ff4d4f' }}>{data.hit_rate.toFixed(1)}%</span></div>
                          <div>ROI: <span style={{ color: data.roi > 0 ? '#52c41a' : '#ff4d4f' }}>{data.roi.toFixed(1)}%</span></div>
                        </div>
                      );
                    }
                  }))
                ]}
                pagination={false}
                size="small"
              />
            </Panel>
          </Collapse>
        </>
      ) : (
        <Card>
          <Empty description="点击上方「运行策略对比回测」按钮开始分析" />
        </Card>
      )}

      {/* 策略说明 */}
      <Card title="策略说明" style={{ marginTop: 24 }}>
        <Row gutter={16}>
          <Col span={8}>
            <h4 style={{ color: '#52c41a' }}>
              <BankOutlined /> 策略A (保守)
            </h4>
            <p style={{ fontSize: 12, color: '#666' }}>
              两个方向EV都为正，且赔率 {'>'} 1.8<br/>
              条件最严格，注数最少
            </p>
          </Col>
          <Col span={8}>
            <h4 style={{ color: '#fa8c16' }}>
              <ThunderboltOutlined /> 策略B (进取)
            </h4>
            <p style={{ fontSize: 12, color: '#666' }}>
              EV最高方向 + 任意次高方向，赔率 {'>'} 1.8<br/>
              条件适中，注数最多
            </p>
          </Col>
          <Col span={8}>
            <h4 style={{ color: '#1890ff' }}>
              <FireOutlined /> 策略C (门槛)
            </h4>
            <p style={{ fontSize: 12, color: '#666' }}>
              EV {'>'} 5% 选单选，0 {'<'} EV {'<'} 5% 选双选<br/>
              根据EV大小动态选择
            </p>
          </Col>
        </Row>
      </Card>
    </div>
  );
};

export default ValueDoubleV2;
