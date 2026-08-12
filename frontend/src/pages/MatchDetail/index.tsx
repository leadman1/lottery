import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Tag, Space, Statistic, Table,
  Spin, Button, Tabs, Badge, Tooltip, Progress, Alert,
} from 'antd'
import {
  ArrowLeftOutlined, FieldTimeOutlined, TrophyOutlined,
  MedicineBoxOutlined, BarChartOutlined, HistoryOutlined,
  AimOutlined, ThunderboltOutlined, DashboardOutlined,
  BranchesOutlined, CrownOutlined,
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'

const api = axios.create({ baseURL: '/api' })

interface MatchDetailData {
  match: {
    id: number; league: string; round: string; season: string
    home_team: string; away_team: string
    match_time: string; status: string
    home_score: number | null; away_score: number | null
    external_id: string
  }
  odds: Array<{
    bookmaker: string
    home_win: number; draw: number; away_win: number
    handicap: number | null
    handicap_home: number | null; handicap_draw: number | null; handicap_away: number | null
    score_odds: Record<string, number> | null
    total_goals_odds: Record<string, number> | null
    half_full_odds: Record<string, number> | null
  }>
  feature: {
    home_stats: Record<string, unknown>; away_stats: Record<string, unknown>
    goal_avg: Record<string, unknown> | null
    loss_goal_avg: Record<string, unknown> | null
  } | null
  head_to_head: Array<{
    match_date: string; league: string
    home_team: string; away_team: string
    full_score: string; half_score: string
    result: string; total_goals: number | null
  }>
  recent_form: {
    home: Array<{ match_date: string; league: string; home_team: string; away_team: string; full_score: string; result: string }>
    away: Array<{ match_date: string; league: string; home_team: string; away_team: string; full_score: string; result: string }>
  }
  injury_suspension: {
    home: Array<{ player_name: string; player_number: string; position: string; is_injured: boolean; is_suspended: boolean }>
    away: Array<{ player_name: string; player_number: string; position: string; is_injured: boolean; is_suspended: boolean }>
  }
  analysis: {
    support_rate: Record<string, unknown> | null
    odds_history: Record<string, unknown> | null
    standings: Record<string, unknown> | null
    top_players: Record<string, unknown> | null
  } | null
}

export default function MatchDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [data, setData] = useState<MatchDetailData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!id) return
    setLoading(true)
    api.get(`/fetch/match/${id}`)
      .then(({ data }) => setData(data))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <div style={{ textAlign: 'center', padding: 100 }}><Spin size="large" tip="加载中..." /></div>
  if (!data) return <div style={{ textAlign: 'center', padding: 100 }}>比赛不存在</div>

  const { match: m, odds, feature, head_to_head, recent_form, injury_suspension, analysis } = data
  const mainOdds = odds[0]

  // 结果颜色
  const resultColor = (r: string) => {
    if (r === 'home' || r === 'win') return '#52c41a'
    if (r === 'draw') return '#faad14'
    if (r === 'away' || r === 'lose') return '#ff4d4f'
    return '#999'
  }

  const halfFullLabels: Record<string, string> = {
    hh: '胜/胜', hd: '胜/平', ha: '胜/负',
    dh: '平/胜', dd: '平/平', da: '平/负',
    ah: '负/胜', ad: '负/平', aa: '负/负',
  }

  return (
    <div>
      <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)} style={{ marginBottom: 16 }}>返回</Button>

      {/* 比赛基本信息 */}
      <Card>
        <Row align="middle" gutter={24}>
          <Col flex="auto">
            <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>{m.round} | {m.league} | {m.season}</div>
            <div style={{ fontSize: 24, fontWeight: 'bold' }}>
              {m.home_team}
              <span style={{ margin: '0 16px', color: '#1890ff', fontSize: 20 }}>
                {m.home_score != null ? `${m.home_score} - ${m.away_score}` : 'VS'}
              </span>
              {m.away_team}
            </div>
            <div style={{ color: '#666', marginTop: 4 }}>
              <FieldTimeOutlined style={{ marginRight: 4 }} />
              {m.match_time ? dayjs(m.match_time).format('YYYY-MM-DD HH:mm') : '-'}
              <Tag style={{ marginLeft: 12 }} color={m.status === 'finished' ? 'green' : 'blue'}>
                {m.status === 'finished' ? '已结束' : '未开始'}
              </Tag>
            </div>
          </Col>
          {mainOdds && (
            <Col>
              <Space size="large">
                <Statistic title="主胜" value={mainOdds.home_win} precision={2} valueStyle={{ color: '#52c41a' }} />
                <Statistic title="平局" value={mainOdds.draw} precision={2} valueStyle={{ color: '#faad14' }} />
                <Statistic title="客胜" value={mainOdds.away_win} precision={2} valueStyle={{ color: '#ff4d4f' }} />
              </Space>
            </Col>
          )}
        </Row>
      </Card>

      <Tabs style={{ marginTop: 16 }} items={[
        {
          key: 'odds',
          label: <span><BarChartOutlined /> 赔率数据</span>,
          children: <OddsTab odds={mainOdds} halfFullLabels={halfFullLabels} />,
        },
        {
          key: 'feature',
          label: <span><AimOutlined /> 特征分析</span>,
          children: <FeatureTab feature={feature} homeTeam={m.home_team} awayTeam={m.away_team} />,
        },
        {
          key: 'h2h',
          label: <span><HistoryOutlined /> 历史交锋</span>,
          children: <H2HTab records={head_to_head} resultColor={resultColor} />,
        },
        {
          key: 'form',
          label: <span><ThunderboltOutlined /> 比赛近况</span>,
          children: <FormTab data={recent_form} homeTeam={m.home_team} awayTeam={m.away_team} resultColor={resultColor} />,
        },
        {
          key: 'injury',
          label: <span><MedicineBoxOutlined /> 伤停信息 <Badge count={injury_suspension.home.length + injury_suspension.away.length} size="small" /></span>,
          children: <InjuryTab data={injury_suspension} homeTeam={m.home_team} awayTeam={m.away_team} />,
        },
        {
          key: 'analysis',
          label: <span><TrophyOutlined /> 综合分析</span>,
          children: <AnalysisTab analysis={analysis} />,
        },
        {
          key: 'prediction',
          label: <span><DashboardOutlined /> 预测分析</span>,
          children: <PredictionAnalysisTab matchId={m.id} homeTeam={m.home_team} awayTeam={m.away_team} />,
        },
      ]} />
    </div>
  )
}

/* ============ 赔率 Tab ============ */
function OddsTab({ odds, halfFullLabels }: { odds: MatchDetailData['odds'][0] | undefined; halfFullLabels: Record<string, string> }) {
  if (!odds) return <div style={{ color: '#999', padding: 20 }}>暂无赔率数据</div>

  return (
    <Row gutter={[16, 16]}>
      <Col xs={24} md={12}>
        <Card title="胜平负 (HAD)" size="small">
          <Row gutter={16}>
            <Col span={8}><Statistic title="主胜" value={odds.home_win} precision={2} /></Col>
            <Col span={8}><Statistic title="平局" value={odds.draw} precision={2} /></Col>
            <Col span={8}><Statistic title="客胜" value={odds.away_win} precision={2} /></Col>
          </Row>
        </Card>
      </Col>
      <Col xs={24} md={12}>
        <Card title={`让球胜平负 (HHAD) 让${odds.handicap ?? 0}球`} size="small">
          <Row gutter={16}>
            <Col span={8}><Statistic title="主胜" value={odds.handicap_home ?? 0} precision={2} /></Col>
            <Col span={8}><Statistic title="平局" value={odds.handicap_draw ?? 0} precision={2} /></Col>
            <Col span={8}><Statistic title="客胜" value={odds.handicap_away ?? 0} precision={2} /></Col>
          </Row>
        </Card>
      </Col>
      {odds.total_goals_odds && (
        <Col xs={24}>
          <Card title="总进球数 (TTG)" size="small">
            <Row gutter={8}>
              {Object.entries(odds.total_goals_odds).filter(([k]) => k.startsWith('s')).map(([k, v]) => (
                <Col key={k} span={3}><Statistic title={`${k.replace('s', '')}球`} value={v as number} precision={2} valueStyle={{ fontSize: 16 }} /></Col>
              ))}
            </Row>
          </Card>
        </Col>
      )}
      {odds.half_full_odds && (
        <Col xs={24}>
          <Card title="半全场 (HAFU)" size="small">
            <Row gutter={8}>
              {Object.entries(odds.half_full_odds).filter(([k]) => halfFullLabels[k]).map(([k, v]) => (
                <Col key={k} span={3} style={{ marginBottom: 8 }}>
                  <Tooltip title={halfFullLabels[k]}>
                    <div style={{ textAlign: 'center', padding: '8px 4px', background: '#f5f5f5', borderRadius: 4 }}>
                      <div style={{ fontSize: 12, color: '#666' }}>{halfFullLabels[k]}</div>
                      <div style={{ fontWeight: 'bold' }}>{(v as number).toFixed(2)}</div>
                    </div>
                  </Tooltip>
                </Col>
              ))}
            </Row>
          </Card>
        </Col>
      )}
      {odds.score_odds && (
        <Col xs={24}>
          <Card title="比分赔率 (CRS)" size="small">
            <Row gutter={4}>
              {Object.entries(odds.score_odds).filter(([k]) => k.startsWith('s') && k.length === 5).sort().map(([k, v]) => {
                const match = k.match(/s(\d)s(\d)/)
                if (!match) return null
                return (
                  <Col key={k} span={2} style={{ marginBottom: 4 }}>
                    <div style={{ textAlign: 'center', padding: '4px 2px', background: '#fafafa', borderRadius: 4, fontSize: 12 }}>
                      <div style={{ fontWeight: 'bold' }}>{match[1]}:{match[2]}</div>
                      <div style={{ color: '#1890ff' }}>{(v as number).toFixed(1)}</div>
                    </div>
                  </Col>
                )
              })}
            </Row>
          </Card>
        </Col>
      )}
    </Row>
  )
}

/* ============ 特征分析 Tab ============ */
function FeatureTab({ feature, homeTeam, awayTeam }: { feature: MatchDetailData['feature']; homeTeam: string; awayTeam: string }) {
  if (!feature) return <div style={{ color: '#999', padding: 20 }}>暂无特征分析数据</div>
  const ga = feature.goal_avg as Record<string, string> | null
  const lga = feature.loss_goal_avg as Record<string, string> | null

  return (
    <Row gutter={[16, 16]}>
      <Col xs={24} md={12}>
        <Card title="场均进球" size="small">
          {ga && (
            <Row gutter={16}>
              <Col span={12}><Statistic title={homeTeam} value={parseFloat(ga.homeGoalAvgCnt || '0')} precision={1} /></Col>
              <Col span={12}><Statistic title={awayTeam} value={parseFloat(ga.awayGoalAvgCnt || '0')} precision={1} /></Col>
            </Row>
          )}
        </Card>
      </Col>
      <Col xs={24} md={12}>
        <Card title="场均失球" size="small">
          {lga && (
            <Row gutter={16}>
              <Col span={12}><Statistic title={homeTeam} value={parseFloat(lga.homeLossGoalAvgCnt || '0')} precision={1} /></Col>
              <Col span={12}><Statistic title={awayTeam} value={parseFloat(lga.awayLossGoalAvgCnt || '0')} precision={1} /></Col>
            </Row>
          )}
        </Card>
      </Col>
    </Row>
  )
}

/* ============ 历史交锋 Tab ============ */
function H2HTab({ records, resultColor }: { records: MatchDetailData['head_to_head']; resultColor: (r: string) => string }) {
  if (!records.length) return <div style={{ color: '#999', padding: 20 }}>暂无历史交锋数据</div>
  return (
    <Table
      dataSource={records}
      rowKey={(_, i) => String(i)}
      size="small"
      pagination={false}
      columns={[
        { title: '日期', dataIndex: 'match_date', width: 100 },
        { title: '赛事', dataIndex: 'league', width: 80, render: (v: string) => <Tag>{v}</Tag> },
        { title: '主队', dataIndex: 'home_team', width: 120 },
        { title: '比分', dataIndex: 'full_score', width: 60, align: 'center', render: (v: string) => <span style={{ fontWeight: 'bold' }}>{v}</span> },
        { title: '半场', dataIndex: 'half_score', width: 60, align: 'center' },
        { title: '客队', dataIndex: 'away_team', width: 120 },
        { title: '结果', dataIndex: 'result', width: 60, render: (v: string) => <Tag color={resultColor(v)}>{v === 'home' ? '主胜' : v === 'draw' ? '平局' : '客胜'}</Tag> },
        { title: '总进球', dataIndex: 'total_goals', width: 60, align: 'center' },
      ]}
    />
  )
}

/* ============ 比赛近况 Tab ============ */
function FormTab({ data, homeTeam, awayTeam, resultColor }: {
  data: MatchDetailData['recent_form']; homeTeam: string; awayTeam: string
  resultColor: (r: string) => string
}) {
  const formCols = (side: 'home' | 'away', teamName: string) => {
    const records = data[side] || []
    return (
      <Col xs={24} md={12}>
        <Card title={`${teamName} 近况`} size="small">
          <Table
            dataSource={records}
            rowKey={(_, i) => String(i)}
            size="small"
            pagination={false}
            columns={[
              { title: '日期', dataIndex: 'match_date', width: 80 },
              { title: '赛事', dataIndex: 'league', width: 60, render: (v: string) => <Tag style={{ fontSize: 10 }}>{v}</Tag> },
              { title: '对阵', key: 'teams', render: (_: unknown, r: { home_team: string; away_team: string }) => `${r.home_team} vs ${r.away_team}` },
              { title: '比分', dataIndex: 'full_score', width: 50, align: 'center', render: (v: string) => <b>{v}</b> },
              { title: '结果', dataIndex: 'result', width: 50, render: (v: string) => <Tag color={resultColor(v)} style={{ fontSize: 10 }}>{v === 'win' ? '胜' : v === 'draw' ? '平' : '负'}</Tag> },
            ]}
          />
        </Card>
      </Col>
    )
  }
  return <Row gutter={16}>{formCols('home', homeTeam)}{formCols('away', awayTeam)}</Row>
}

/* ============ 伤停信息 Tab ============ */
function InjuryTab({ data, homeTeam, awayTeam }: { data: MatchDetailData['injury_suspension']; homeTeam: string; awayTeam: string }) {
  const total = data.home.length + data.away.length
  if (!total) return (
    <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
      <MedicineBoxOutlined style={{ fontSize: 32, marginBottom: 12, color: '#d9d9d9' }} />
      <div>竞彩网暂无该场比赛的伤停信息</div>
      <div style={{ fontSize: 12, marginTop: 8, color: '#bbb' }}>
        提示：竞彩网对部分联赛（如北欧联赛、美职联等）的伤停数据覆盖不全，主流联赛数据更完整
      </div>
    </div>
  )

  const injuryCols = (side: 'home' | 'away', teamName: string) => {
    const list = data[side]
    type InjuryRecord = { player_name: string; player_number: string; position: string; is_injured: boolean; is_suspended: boolean; appearances?: number; starts?: number }
    return (
      <Col xs={24} md={12}>
        <Card title={`${teamName} 伤停 (${list.length}人)`} size="small">
          <Table<InjuryRecord>
            dataSource={list as InjuryRecord[]}
            rowKey={(_, i) => String(i)}
            size="small"
            pagination={false}
            columns={[
              { title: '号码', dataIndex: 'player_number', width: 50 },
              { title: '球员', dataIndex: 'player_name' },
              { title: '位置', dataIndex: 'position', width: 60 },
              { title: '类型', key: 'type', width: 60, render: (_, r) => (
                <Space>
                  {r.is_injured && <Tag color="red">伤</Tag>}
                  {r.is_suspended && <Tag color="orange">停</Tag>}
                </Space>
              )},
              { title: '出场/首发', key: 'apps', width: 80, render: (_, r) => `${r.appearances ?? '-'}/${r.starts ?? '-'}` },
            ]}
          />
        </Card>
      </Col>
    )
  }
  return <Row gutter={16}>{injuryCols('home', homeTeam)}{injuryCols('away', awayTeam)}</Row>
}

/* ============ 综合分析 Tab ============ */
function AnalysisTab({ analysis }: { analysis: MatchDetailData['analysis'] }) {
  if (!analysis) return <div style={{ color: '#999', padding: 20 }}>暂无综合分析数据</div>

  const sr = analysis.support_rate as Record<string, Record<string, string>> | null

  return (
    <Row gutter={[16, 16]}>
      {sr && Object.entries(sr).map(([pool, vals]) => (
        <Col xs={24} md={12} key={pool}>
          <Card title={`${pool === 'HHAD' ? '让球' : '胜平负'}支持率`} size="small">
            <Space direction="vertical" style={{ width: '100%' }}>
              <div>主胜: <b>{vals.h_support}</b> | 概率: {vals.h_prob}</div>
              <Progress percent={parseInt(vals.h_support || '0')} strokeColor="#52c41a" size="small" />
              <div>平局: <b>{vals.d_support}</b> | 概率: {vals.d_prob}</div>
              <Progress percent={parseInt(vals.d_support || '0')} strokeColor="#faad14" size="small" />
              <div>客胜: <b>{vals.a_support}</b> | 概率: {vals.a_prob}</div>
              <Progress percent={parseInt(vals.a_support || '0')} strokeColor="#ff4d4f" size="small" />
            </Space>
          </Card>
        </Col>
      ))}
      {analysis.top_players && (
        <Col xs={24}>
          <Card title="核心射手" size="small">
            <Row gutter={16}>
              {(['home', 'away'] as const).map(side => {
                const players = (analysis.top_players as Record<string, Array<Record<string, unknown>>>)[side] || []
                return (
                  <Col span={12} key={side}>
                    {players.map((p, i) => (
                      <div key={i} style={{ padding: '4px 0', borderBottom: '1px solid #f0f0f0' }}>
                        #{p.number as string} {p.name as string} ({p.position as string})
                        - 进球:{p.goals as string} 助攻:{p.assists as string} 出场:{p.appearances as string}
                      </div>
                    ))}
                  </Col>
                )
              })}
            </Row>
          </Card>
        </Col>
      )}
    </Row>
  )
}

/* ============ 预测分析 Tab ============ */
interface PredictionAnalysisData {
  id: number
  match_id: number
  created_at: string
  model_version: string
  league_code: string
  home_team: string
  away_team: string
  elo: { home: number; away: number; prob_home: number; prob_draw: number; prob_away: number }
  odds: { home: number; draw: number; away: number; prob_home: number; prob_draw: number; prob_away: number }
  form: { prob_home: number; prob_draw: number; prob_away: number; home_records: unknown[]; away_records: unknown[] }
  h2h: { prob_home: number; prob_draw: number; prob_away: number; records: unknown[] }
  injury: { home_penalty: number; away_penalty: number }
  league_baseline: { home: number; draw: number; away: number; home_advantage: number }
  weights: { elo: number; odds: number; form: number; h2h: number; injury: number; league: number }
  factor_contributions: Record<string, { home: number; draw: number; away: number; weight: number; weight_percent: number }>
  final_prob: { home: number; draw: number; away: number }
  confidence: { value: number; prob_diff: number; agreement: number; pass_gate: boolean }
  recommendation: { text: string; level: string }
  discovery: { is_discovery: boolean; direction: string; deviation: number; odds: number; prob: number }
  prediction: { score: string; home_goals: number; away_goals: number; over_2_5_prob: number }
  actual: { home_score: number; away_score: number; result: string; is_correct: boolean } | null
  updated_at: string
}

function PredictionAnalysisTab({ matchId, homeTeam, awayTeam }: { matchId: number; homeTeam: string; awayTeam: string }) {
  const [analysis, setAnalysis] = useState<PredictionAnalysisData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get(`/predictions/analysis/${matchId}`)
      .then(({ data }) => setAnalysis(data))
      .catch(() => setAnalysis(null))
      .finally(() => setLoading(false))
  }, [matchId])

  if (loading) return <div style={{ textAlign: 'center', padding: 40 }}><Spin tip="加载分析数据..." /></div>
  if (!analysis) return (
    <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
      <DashboardOutlined style={{ fontSize: 32, marginBottom: 12, color: '#d9d9d9' }} />
      <div>暂无预测分析数据</div>
      <div style={{ fontSize: 12, marginTop: 8 }}>请先在预测页面执行预测分析</div>
    </div>
  )

  // 计算主客胜率条形宽度
  const probWidth = (prob: number) => `${(prob * 100).toFixed(1)}%`

  // 因子图标映射
  const factorIcons: Record<string, React.ReactNode> = {
    elo: <BranchesOutlined />,
    odds: <BarChartOutlined />,
    form: <ThunderboltOutlined />,
    h2h: <HistoryOutlined />,
    injury: <MedicineBoxOutlined />,
    league: <CrownOutlined />,
    '综合概率': <DashboardOutlined />,
  }

  return (
    <div>
      {/* 基本信息 */}
      <Card size="small" style={{ marginBottom: 16 }}>
        <Row gutter={16} align="middle">
          <Col>
            <Space>
              <Tag>模型: {analysis.model_version}</Tag>
              <Tag>联赛: {analysis.league_code}</Tag>
              <Tag color={analysis.confidence.pass_gate ? 'green' : 'orange'}>
                置信度门: {analysis.confidence.pass_gate ? '通过' : '未通过'}
              </Tag>
              {analysis.discovery.is_discovery && (
                <Tag color="purple">价值发现</Tag>
              )}
            </Space>
          </Col>
          <Col flex="auto">
            <div style={{ textAlign: 'right', color: '#666', fontSize: 12 }}>
              分析时间: {analysis.created_at ? dayjs(analysis.created_at).format('YYYY-MM-DD HH:mm') : '-'}
            </div>
          </Col>
        </Row>
      </Card>

      {/* 预测结论 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={24} md={8}>
          <Card size="small" title="最终预测">
            <div style={{ textAlign: 'center', padding: '16px 0' }}>
              <div style={{ fontSize: 24, fontWeight: 'bold', color: '#1890ff' }}>{homeTeam}</div>
              <div style={{ fontSize: 16, margin: '8px 0', color: '#666' }}>
                概率: {analysis.final_prob.home.toFixed(1)}% - {analysis.final_prob.draw.toFixed(1)}% - {analysis.final_prob.away.toFixed(1)}%
              </div>
              <div style={{ fontSize: 20, fontWeight: 'bold', color: '#ff4d4f' }}>{awayTeam}</div>
              <div style={{ marginTop: 12 }}>
                <Tag color={analysis.recommendation.text.includes('主') ? 'green' : analysis.recommendation.text.includes('客') ? 'red' : 'orange'} style={{ fontSize: 14 }}>
                  {analysis.recommendation.text}
                </Tag>
              </div>
            </div>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card size="small" title="置信度分析">
            <Row gutter={16}>
              <Col span={12}>
                <Statistic title="综合置信度" value={(analysis.confidence.value * 100).toFixed(1)} suffix="%" valueStyle={{ color: analysis.confidence.value > 0.6 ? '#52c41a' : '#faad14' }} />
              </Col>
              <Col span={12}>
                <Statistic title="概率差" value={(analysis.confidence.prob_diff * 100).toFixed(1)} suffix="%" />
              </Col>
            </Row>
            <Progress
              percent={Math.round(analysis.confidence.value * 100)}
              strokeColor={analysis.confidence.value > 0.6 ? '#52c41a' : analysis.confidence.value > 0.4 ? '#faad14' : '#ff4d4f'}
              style={{ marginTop: 8 }}
            />
            <div style={{ fontSize: 12, color: '#999', marginTop: 4 }}>
              因子一致率: {(analysis.confidence.agreement * 100).toFixed(0)}%
            </div>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card size="small" title="比分预测">
            <div style={{ textAlign: 'center', padding: '16px 0' }}>
              <div style={{ fontSize: 32, fontWeight: 'bold' }}>{analysis.prediction.score}</div>
              <div style={{ fontSize: 12, color: '#666', marginTop: 8 }}>
                大球概率: {(analysis.prediction.over_2_5_prob * 100).toFixed(1)}%
              </div>
            </div>
          </Card>
        </Col>
      </Row>

      {/* 因子贡献可视化 */}
      <Card size="small" title="因子贡献可视化" style={{ marginBottom: 16 }}>
        <Row gutter={[16, 16]}>
          {/* 主队因子贡献 */}
          <Col xs={24} md={12}>
            <Card title={`${homeTeam} 因子贡献`} size="small">
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>ELO实力</div>
                <Progress percent={Math.round((analysis.factor_contributions.elo?.home || 0) * 100)} strokeColor="#1890ff" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.elo?.home * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>赔率</div>
                <Progress percent={Math.round((analysis.factor_contributions.odds?.home || 0) * 100)} strokeColor="#52c41a" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.odds?.home * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>近况</div>
                <Progress percent={Math.round((analysis.factor_contributions.form?.home || 0) * 100)} strokeColor="#722ed1" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.form?.home * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>交锋</div>
                <Progress percent={Math.round((analysis.factor_contributions.h2h?.home || 0) * 100)} strokeColor="#fa8c16" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.h2h?.home * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>伤停</div>
                <Progress percent={Math.round((analysis.factor_contributions.injury?.home || 0) * 100)} strokeColor="#eb2f96" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.injury?.home * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center' }}>
                <div style={{ width: 60 }}>联赛</div>
                <Progress percent={Math.round((analysis.factor_contributions.league?.home || 0) * 100)} strokeColor="#13c2c2" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.league?.home * 100).toFixed(1)}%</div>
              </div>
            </Card>
          </Col>
          {/* 客队因子贡献 */}
          <Col xs={24} md={12}>
            <Card title={`${awayTeam} 因子贡献`} size="small">
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>ELO实力</div>
                <Progress percent={Math.round((analysis.factor_contributions.elo?.away || 0) * 100)} strokeColor="#1890ff" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.elo?.away * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>赔率</div>
                <Progress percent={Math.round((analysis.factor_contributions.odds?.away || 0) * 100)} strokeColor="#52c41a" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.odds?.away * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>近况</div>
                <Progress percent={Math.round((analysis.factor_contributions.form?.away || 0) * 100)} strokeColor="#722ed1" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.form?.away * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>交锋</div>
                <Progress percent={Math.round((analysis.factor_contributions.h2h?.away || 0) * 100)} strokeColor="#fa8c16" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.h2h?.away * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ width: 60 }}>伤停</div>
                <Progress percent={Math.round((analysis.factor_contributions.injury?.away || 0) * 100)} strokeColor="#eb2f96" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.injury?.away * 100).toFixed(1)}%</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center' }}>
                <div style={{ width: 60 }}>联赛</div>
                <Progress percent={Math.round((analysis.factor_contributions.league?.away || 0) * 100)} strokeColor="#13c2c2" size="small" style={{ flex: 1 }} />
                <div style={{ width: 50, textAlign: 'right' }}>{(analysis.factor_contributions.league?.away * 100).toFixed(1)}%</div>
              </div>
            </Card>
          </Col>
        </Row>
      </Card>

      {/* 各因子详细概率 */}
      <Card size="small" title="各因子概率对比" style={{ marginBottom: 16 }}>
        <Table
          size="small"
          pagination={false}
          dataSource={[
            { factor: 'ELO实力', home: analysis.elo.prob_home, draw: analysis.elo.prob_draw, away: analysis.elo.prob_away, weight: analysis.weights.elo },
            { factor: '赔率数据', home: analysis.odds.prob_home, draw: analysis.odds.prob_draw, away: analysis.odds.prob_away, weight: analysis.weights.odds },
            { factor: '近况状态', home: analysis.form.prob_home, draw: analysis.form.prob_draw, away: analysis.form.prob_away, weight: analysis.weights.form },
            { factor: '历史交锋', home: analysis.h2h.prob_home, draw: analysis.h2h.prob_draw, away: analysis.h2h.prob_away, weight: analysis.weights.h2h },
            { factor: '伤停影响', home: 0.5 - analysis.injury.home_penalty, draw: 0.5, away: 0.5 - analysis.injury.away_penalty, weight: analysis.weights.injury },
            { factor: '联赛特性', home: analysis.league_baseline.home, draw: analysis.league_baseline.draw, away: analysis.league_baseline.away, weight: analysis.weights.league },
            { factor: '综合概率', home: analysis.final_prob.home, draw: analysis.final_prob.draw, away: analysis.final_prob.away, weight: 1 },
          ]}
          rowKey="factor"
          columns={[
            { title: '因子', dataIndex: 'factor', width: 100, render: (v) => <Space>{factorIcons[v as string]}{v}</Space> },
            { title: '主胜', dataIndex: 'home', render: (v: number) => (
              <div style={{ display: 'flex', alignItems: 'center' }}>
                <div style={{ width: probWidth(v), background: '#52c41a', height: 16, borderRadius: 2, marginRight: 8 }} />
                <span>{(v * 100).toFixed(1)}%</span>
              </div>
            )},
            { title: '平局', dataIndex: 'draw', render: (v: number) => (
              <div style={{ display: 'flex', alignItems: 'center' }}>
                <div style={{ width: probWidth(v), background: '#faad14', height: 16, borderRadius: 2, marginRight: 8 }} />
                <span>{(v * 100).toFixed(1)}%</span>
              </div>
            )},
            { title: '客胜', dataIndex: 'away', render: (v: number) => (
              <div style={{ display: 'flex', alignItems: 'center' }}>
                <div style={{ width: probWidth(v), background: '#ff4d4f', height: 16, borderRadius: 2, marginRight: 8 }} />
                <span>{(v * 100).toFixed(1)}%</span>
              </div>
            )},
            { title: '权重', dataIndex: 'weight', render: (v: number) => `${(v * 100).toFixed(0)}%` },
          ]}
        />
      </Card>

      {/* 价值发现 */}
      {analysis.discovery.is_discovery && (
        <Card size="small" title="价值发现" style={{ marginBottom: 16 }}>
          <Alert
            type="warning"
            message={
              <Space>
                <span>发现 {analysis.discovery.direction} 方向存在价值投注机会</span>
                <Tag color="purple">概率: {(analysis.discovery.prob * 100).toFixed(1)}%</Tag>
                <Tag color="cyan">赔率: {analysis.discovery.odds.toFixed(2)}</Tag>
                <Tag color="green">偏差: {(analysis.discovery.deviation * 100).toFixed(1)}%</Tag>
              </Space>
            }
          />
        </Card>
      )}

      {/* 实际结果（如果有） */}
      {analysis.actual && (
        <Card size="small" title="实际结果">
          <Row gutter={16}>
            <Col span={8}>
              <Statistic
                title="实际比分"
                value={`${analysis.actual.home_score} - ${analysis.actual.away_score}`}
              />
            </Col>
            <Col span={8}>
              <Statistic
                title="比赛结果"
                value={analysis.actual.result === 'home' ? '主胜' : analysis.actual.result === 'draw' ? '平局' : '客胜'}
                valueStyle={{ color: analysis.actual.is_correct ? '#52c41a' : '#ff4d4f' }}
              />
            </Col>
            <Col span={8}>
              <Statistic
                title="预测正确"
                value={analysis.actual.is_correct ? '是' : '否'}
                valueStyle={{ color: analysis.actual.is_correct ? '#52c41a' : '#ff4d4f' }}
              />
            </Col>
          </Row>
        </Card>
      )}
    </div>
  )
}
