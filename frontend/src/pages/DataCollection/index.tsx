import { useState, useEffect, useCallback, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Button, Table, Tag, Space, Statistic,
  DatePicker, message, Timeline, Badge, Descriptions, Tooltip,
  Switch, TimePicker, Select, Collapse,
} from 'antd'
import {
  CloudDownloadOutlined, ReloadOutlined, ClockCircleOutlined,
  CheckCircleOutlined, CloseCircleOutlined, SyncOutlined,
  DatabaseOutlined, HistoryOutlined, EyeOutlined, SettingOutlined,
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'

const api = axios.create({ baseURL: '/api' })

interface CollectionRecord {
  date: string
  success: boolean
  total: number
  new: number
  updated: number
  odds_new: number
  message: string
  elapsed_seconds: number
  triggered_by: string
  executed_at: string
}

interface SchedulerInfo {
  running: boolean
  jobs: Array<{
    id: string
    name: string
    next_run_time: string | null
    trigger: string
  }>
  fetch_history: CollectionRecord[]
  results_history: CollectionRecord[]
  results_config: {
    enabled: boolean
    hour: number
    minute: number
  }
}

interface CollectedMatch {
  id: number
  league: string
  home_team: string
  away_team: string
  match_time: string
  status: string
  home_score: number | null
  away_score: number | null
  injury_count: number
  period: string  // 期次 如 260811
  match_num: string  // 编号 如 周二001
  odds_summary: {
    home_win: number
    draw: number
    away_win: number
    handicap: number | null
    handicap_home: number | null
    has_score_odds: boolean
    has_total_goals: boolean
    has_half_full: boolean
  }
}

// 轮次分组 - 按 match_num 中的"周X"前缀分组
interface RoundGroup {
  round_name: string  // 如 周二
  period: string      // 期次 如 260811
  count: number
  matches: CollectedMatch[]
}

export default function DataCollection() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [resultsLoading, setResultsLoading] = useState(false)
  const [selectedDate, setSelectedDate] = useState(dayjs())
  const [filterDate, setFilterDate] = useState<string>('all')  // 筛选期次
  const [schedulerInfo, setSchedulerInfo] = useState<SchedulerInfo | null>(null)
  const [matches, setMatches] = useState<CollectedMatch[]>([])
  const [matchesLoading, setMatchesLoading] = useState(false)
  const [resultsEnabled, setResultsEnabled] = useState(false)
  const [resultsTime, setResultsTime] = useState<dayjs.Dayjs | null>(null)

  const fetchSchedulerStatus = useCallback(async () => {
    try {
      const { data } = await api.get('/fetch/scheduler')
      setSchedulerInfo(data)
      setResultsEnabled(data.results_config?.enabled ?? false)
      if (data.results_config?.hour !== undefined) {
        setResultsTime(dayjs().hour(data.results_config.hour).minute(data.results_config.minute))
      }
    } catch {
      // ignore
    }
  }, [])

  const fetchCollectedMatches = useCallback(async () => {
    setMatchesLoading(true)
    try {
      const { data } = await api.get('/fetch/matches', { params: { limit: 100 } })
      setMatches(data.matches || [])
    } catch {
      // ignore
    } finally {
      setMatchesLoading(false)
    }
  }, [])

  // 按轮次分组 - 从 match_num 中提取"周X"前缀
  const roundGroups: RoundGroup[] = useMemo(() => {
    const groups: Record<string, RoundGroup> = {}
    
    for (const m of matches) {
      // 从 match_num 提取轮次名称 如 "周二001" -> "周二"
      const matchNum = m.match_num || ''
      const roundMatch = matchNum.match(/^([周日月火水木金土]+)/)
      const roundName = roundMatch ? roundMatch[1] : '未知'
      const period = m.period || 'unknown'
      
      // 轮次 key = 期次+轮次名 如 "260811_周二"
      const key = `${period}_${roundName}`
      
      if (!groups[key]) {
        groups[key] = {
          round_name: roundName,
          period: period,
          count: 0,
          matches: []
        }
      }
      groups[key].matches.push(m)
      groups[key].count++
    }
    
    // 1. 每个轮次内按时间排序（时间越早越在上面）
    for (const key in groups) {
      groups[key].matches.sort((a, b) => {
        const timeA = a.match_time || ''
        const timeB = b.match_time || ''
        return timeA.localeCompare(timeB)
      })
    }
    
    // 2. 按期次和轮次排序
    return Object.values(groups).sort((a, b) => {
      if (a.period !== b.period) return b.period.localeCompare(a.period)
      const order = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
      return order.indexOf(a.round_name) - order.indexOf(b.round_name)
    })
  }, [matches])

  // 筛选后的轮次列表
  const filteredRounds = filterDate === 'all' 
    ? roundGroups 
    : roundGroups.filter(g => g.period === filterDate)

  useEffect(() => {
    fetchSchedulerStatus()
    fetchCollectedMatches()
  }, [fetchSchedulerStatus, fetchCollectedMatches])

  const handleCollect = async () => {
    setLoading(true)
    try {
      const dateStr = selectedDate.format('YYYY-MM-DD')
      const { data } = await api.post(`/fetch/daily?target_date=${dateStr}`)
      if (data.success) {
        message.success(data.message || '采集完成')
      } else {
        message.warning(data.message || '采集无数据')
      }
      fetchSchedulerStatus()
      fetchCollectedMatches()
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } }
      message.error(error.response?.data?.detail || '采集失败')
    } finally {
      setLoading(false)
    }
  }

  const handleCollectResults = async () => {
    setResultsLoading(true)
    try {
      const yesterday = dayjs().subtract(1, 'day').format('YYYY-MM-DD')
      const { data } = await api.post(`/fetch/results?target_date=${yesterday}`)
      message.success(data.message || '赛果采集成功')
      fetchSchedulerStatus()
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } }
      message.error(error.response?.data?.detail || '赛果采集失败')
    } finally {
      setResultsLoading(false)
    }
  }

  const handleCollectResultsToday = async () => {
    setResultsLoading(true)
    try {
      const { data } = await api.post('/fetch/results/today')
      message.success(data.message || '今日赛果采集成功')
      fetchSchedulerStatus()
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } }
      message.error(error.response?.data?.detail || '采集失败')
    } finally {
      setResultsLoading(false)
    }
  }

  const handleUpdateResultsSchedule = async (enabled: boolean, time: dayjs.Dayjs | null) => {
    if (!time) {
      message.error('请选择时间')
      return
    }
    try {
      const { data } = await api.put('/fetch/scheduler/results-schedule', null, {
        params: { enabled, hour: time.hour(), minute: time.minute() }
      })
      message.success(data.message)
      fetchSchedulerStatus()
    } catch {
      message.error('配置更新失败')
    }
  }

  const matchColumns = [
    {
      title: '联赛',
      dataIndex: 'league',
      key: 'league',
      width: 80,
      render: (v: string) => <Tag color="blue">{v}</Tag>,
    },
    {
      title: '主队',
      dataIndex: 'home_team',
      key: 'home_team',
      width: 120,
    },
    {
      title: '比分',
      key: 'score',
      width: 80,
      align: 'center' as const,
      render: (_: unknown, r: CollectedMatch) =>
        r.home_score != null ? (
          <span style={{ fontWeight: 'bold', color: '#1890ff' }}>
            {r.home_score} - {r.away_score}
          </span>
        ) : (
          <span style={{ color: '#999' }}>vs</span>
        ),
    },
    {
      title: '客队',
      dataIndex: 'away_team',
      key: 'away_team',
      width: 120,
    },
    {
      title: '比赛时间',
      dataIndex: 'match_time',
      key: 'match_time',
      width: 160,
      render: (v: string) => v ? dayjs(v).format('MM-DD HH:mm') : '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (v: string) => {
        const map: Record<string, { color: string; text: string }> = {
          scheduled: { color: 'default', text: '未开始' },
          live: { color: 'red', text: '进行中' },
          finished: { color: 'green', text: '已结束' },
          postponed: { color: 'orange', text: '延期' },
        }
        const s = map[v] || { color: 'default', text: v }
        return <Tag color={s.color}>{s.text}</Tag>
      },
    },
    {
      title: '赔率 (主/平/客)',
      key: 'odds',
      width: 180,
      render: (_: unknown, r: CollectedMatch) => {
        const o = r.odds_summary
        if (!o || !o.home_win) return <span style={{ color: '#ccc' }}>暂无</span>
        return (
          <Tooltip title={o.handicap ? `让球: ${o.handicap}` : '无让球'}>
            <span style={{ fontFamily: 'monospace' }}>
              {o.home_win.toFixed(2)} / {o.draw.toFixed(2)} / {o.away_win.toFixed(2)}
            </span>
          </Tooltip>
        )
      },
    },
    {
      title: '数据',
      key: 'data_flags',
      width: 180,
      render: (_: unknown, r: CollectedMatch) => {
        const o = r.odds_summary
        return (
          <Space size={2} wrap>
            {o?.has_score_odds && <Tag color="purple" style={{ fontSize: 10 }}>比分</Tag>}
            {o?.has_total_goals && <Tag color="cyan" style={{ fontSize: 10 }}>进球</Tag>}
            {o?.has_half_full && <Tag color="geekblue" style={{ fontSize: 10 }}>半全</Tag>}
            {r.injury_count > 0
              ? <Tag color="red" style={{ fontSize: 10 }}>伤停{r.injury_count}人</Tag>
              : <Tag style={{ fontSize: 10, color: '#ccc' }}>无伤停</Tag>
            }
          </Space>
        )
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 80,
      render: (_: unknown, r: CollectedMatch) => (
        <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => navigate(`/match/${r.id}`)}>
          详情
        </Button>
      ),
    },
  ]

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>
        <CloudDownloadOutlined style={{ marginRight: 8 }} />
        竞彩数据采集
      </h2>

      {/* 顶部控制区 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={8}>
          <Card>
            <Space direction="vertical" style={{ width: '100%' }}>
              <div>
                <div style={{ marginBottom: 8, color: '#666' }}>选择采集日期</div>
                <DatePicker
                  value={selectedDate}
                  onChange={(d) => d && setSelectedDate(d)}
                  style={{ width: '100%' }}
                  allowClear={false}
                />
              </div>
              <Button
                type="primary"
                icon={<CloudDownloadOutlined />}
                loading={loading}
                onClick={handleCollect}
                block
                size="large"
              >
                {loading ? '采集中...' : '立即采集'}
              </Button>
            </Space>
          </Card>
        </Col>

        <Col xs={24} lg={8}>
          <Card>
            <div style={{ marginBottom: 12, color: '#666' }}>
              <ClockCircleOutlined style={{ marginRight: 4 }} />
              调度器状态
            </div>
            {schedulerInfo ? (
              <Descriptions size="small" column={1}>
                <Descriptions.Item label="运行状态">
                  <Badge
                    status={schedulerInfo.running ? 'success' : 'error'}
                    text={schedulerInfo.running ? '运行中' : '已停止'}
                  />
                </Descriptions.Item>
                <Descriptions.Item label="下次采集">
                  {schedulerInfo.jobs[0]?.next_run_time
                    ? dayjs(schedulerInfo.jobs[0].next_run_time).format('MM-DD HH:mm')
                    : '未设置'}
                </Descriptions.Item>
                <Descriptions.Item label="采集频率">
                  每日 {schedulerInfo.jobs[0]?.trigger || '08:00'}
                </Descriptions.Item>
              </Descriptions>
            ) : (
              <span style={{ color: '#999' }}>加载中...</span>
            )}
          </Card>
        </Col>

        <Col xs={24} lg={8}>
          <Card>
            <div style={{ marginBottom: 12, color: '#666' }}>
              <DatabaseOutlined style={{ marginRight: 4 }} />
              采集统计
            </div>
            <Row gutter={8}>
              <Col span={8}>
                <Statistic
                  title="已采集比赛"
                  value={matches.length}
                  valueStyle={{ color: '#1890ff' }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="有赔率"
                  value={matches.filter(m => m.odds_summary?.home_win).length}
                  valueStyle={{ color: '#52c41a' }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="已完成"
                  value={matches.filter(m => m.status === 'finished').length}
                  valueStyle={{ color: '#faad14' }}
                />
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>

      {/* 赛果采集定时设置 */}
      <Card
        title={<><SettingOutlined style={{ marginRight: 8 }} />赛果自动采集设置</>}
        style={{ marginTop: 16, background: '#f6ffed' }}
        extra={
          <Button type="primary" size="small" onClick={() => handleUpdateResultsSchedule(resultsEnabled, resultsTime)}>
            保存设置
          </Button>
        }
      >
        <Row gutter={16} align="middle">
          <Col span={4}>
            <Space>
              <span>启用定时采集：</span>
              <Switch checked={resultsEnabled} onChange={setResultsEnabled} />
            </Space>
          </Col>
          <Col span={6}>
            <Space>
              <span>采集时间：</span>
              <TimePicker
                value={resultsTime || dayjs().hour(9).minute(30)}
                onChange={(t) => setResultsTime(t)}
                format="HH:mm"
                disabled={!resultsEnabled}
              />
            </Space>
          </Col>
          <Col span={10}>
            <Space>
              <Button
                type="default"
                icon={<CloudDownloadOutlined />}
                loading={resultsLoading}
                onClick={handleCollectResults}
              >
                采集昨日赛果
              </Button>
              <Button
                type="primary"
                icon={<CloudDownloadOutlined />}
                loading={resultsLoading}
                onClick={handleCollectResultsToday}
              >
                采集今日赛果
              </Button>
            </Space>
          </Col>
          <Col span={6}>
            <Select
              placeholder="选择日期"
              style={{ width: 120 }}
              onChange={(v) => {
                if (v === 'today') {
                  handleCollectResultsToday()
                } else if (v === 'yesterday') {
                  handleCollectResults()
                } else {
                  api.post(`/fetch/results?target_date=${v}`).then(() => {
                    message.success('采集成功')
                    fetchSchedulerStatus()
                  })
                }
              }}
              options={[
                { label: '选择日期...', value: '' },
                { label: '今天 (' + dayjs().format('MM-DD') + ')', value: 'today' },
                { label: '昨天', value: 'yesterday' },
                { label: dayjs().subtract(2, 'day').format('MM-DD'), value: dayjs().subtract(2, 'day').format('YYYY-MM-DD') },
                { label: dayjs().subtract(3, 'day').format('MM-DD'), value: dayjs().subtract(3, 'day').format('YYYY-MM-DD') },
              ]}
            />
          </Col>
          <Col span={6}>
            <span style={{ color: '#888', fontSize: 12 }}>
              {resultsEnabled
                ? `将在每天 ${resultsTime?.format('HH:mm')} 自动采集前一天赛果`
                : '定时采集已禁用'}
            </span>
          </Col>
        </Row>
        {schedulerInfo?.results_history?.length ? (
          <div style={{ marginTop: 16 }}>
            <div style={{ color: '#666', marginBottom: 8 }}>最近赛果采集记录：</div>
            <Timeline
              items={schedulerInfo.results_history.slice(0, 2).map((h: CollectionRecord) => ({
                color: h.success ? 'green' : 'red',
                dot: h.success ? <CheckCircleOutlined /> : <CloseCircleOutlined />,
                children: (
                  <span style={{ color: h.success ? '#333' : '#ff4d4f' }}>
                    <Tag color={h.triggered_by === 'scheduler' ? 'blue' : 'orange'} style={{ marginRight: 8 }}>
                      {h.triggered_by === 'scheduler' ? '自动' : '手动'}
                    </Tag>
                    {h.message}
                  </span>
                ),
              }))}
            />
            {schedulerInfo.results_history.length > 2 && (
              <Collapse
                ghost
                items={[{
                  key: 'more-results',
                  label: <a style={{ color: '#888' }}>展开更多 ({schedulerInfo.results_history.length - 2}条)</a>,
                  children: (
                    <Timeline
                      items={schedulerInfo.results_history.slice(2).map((h: CollectionRecord) => ({
                        color: h.success ? 'green' : 'red',
                        dot: h.success ? <CheckCircleOutlined /> : <CloseCircleOutlined />,
                        children: (
                          <span style={{ color: h.success ? '#333' : '#ff4d4f' }}>
                            <Tag color={h.triggered_by === 'scheduler' ? 'blue' : 'orange'} style={{ marginRight: 8 }}>
                              {h.triggered_by === 'scheduler' ? '自动' : '手动'}
                            </Tag>
                            {h.message}
                          </span>
                        ),
                      }))}
                    />
                  )
                }]}
              />
            )}
          </div>
        ) : null}
      </Card>

      {/* 比赛数据采集历史 */}
      <Card
        title={<><HistoryOutlined style={{ marginRight: 8 }} />比赛数据采集记录</>}
        style={{ marginTop: 16 }}
        extra={
          <Button icon={<ReloadOutlined />} onClick={fetchSchedulerStatus} size="small">
            刷新
          </Button>
        }
      >
        {schedulerInfo?.fetch_history?.length ? (
          <>
            <Timeline
              items={schedulerInfo.fetch_history.slice(0, 3).map((h: CollectionRecord) => ({
                color: h.success ? 'green' : 'red',
                dot: h.success ? <CheckCircleOutlined /> : <CloseCircleOutlined />,
                children: (
                  <div>
                    <span style={{ marginRight: 8 }}>
                      <Tag color={h.triggered_by === 'scheduler' ? 'blue' : 'orange'}>
                        {h.triggered_by === 'scheduler' ? '自动' : '手动'}
                      </Tag>
                      {h.date}
                    </span>
                    <span style={{ color: h.success ? '#333' : '#ff4d4f' }}>
                      {h.message}
                    </span>
                    {h.elapsed_seconds && (
                      <span style={{ color: '#999', marginLeft: 8, fontSize: 12 }}>
                        ({h.elapsed_seconds}s)
                      </span>
                    )}
                  </div>
                ),
              }))}
            />
            {schedulerInfo.fetch_history.length > 3 && (
              <Collapse
                ghost
                items={[{
                  key: 'more-fetch',
                  label: <a style={{ color: '#888' }}>展开更多 ({schedulerInfo.fetch_history.length - 3}条)</a>,
                  children: (
                    <Timeline
                      items={schedulerInfo.fetch_history.slice(3).map((h: CollectionRecord) => ({
                        color: h.success ? 'green' : 'red',
                        dot: h.success ? <CheckCircleOutlined /> : <CloseCircleOutlined />,
                        children: (
                          <div>
                            <span style={{ marginRight: 8 }}>
                              <Tag color={h.triggered_by === 'scheduler' ? 'blue' : 'orange'}>
                                {h.triggered_by === 'scheduler' ? '自动' : '手动'}
                              </Tag>
                              {h.date}
                            </span>
                            <span style={{ color: h.success ? '#333' : '#ff4d4f' }}>
                              {h.message}
                            </span>
                            {h.elapsed_seconds && (
                              <span style={{ color: '#999', marginLeft: 8, fontSize: 12 }}>
                                ({h.elapsed_seconds}s)
                              </span>
                            )}
                          </div>
                        ),
                      }))}
                    />
                  )
                }]}
              />
            )}
          </>
        ) : (
          <div style={{ textAlign: 'center', color: '#999', padding: 20 }}>
            暂无采集记录，点击上方"立即采集"按钮开始
          </div>
        )}
      </Card>

      {/* 已采集比赛列表 - 按轮次分组展示 */}
      <Card
        title={<><SyncOutlined style={{ marginRight: 8 }} />已采集比赛</>}
        style={{ marginTop: 16 }}
        extra={
          <Space>
            <Select
              value={filterDate}
              onChange={setFilterDate}
              style={{ width: 180 }}
              options={[
                { label: '全部期次', value: 'all' },
                ...roundGroups.map(g => ({ 
                  label: `${g.period}期 ${g.round_name} (${g.count}场)`, 
                  value: g.period 
                }))
              ]}
            />
            <Button icon={<ReloadOutlined />} onClick={fetchCollectedMatches} size="small">
              刷新
            </Button>
          </Space>
        }
      >
        {filteredRounds.length === 0 ? (
          <div style={{ textAlign: 'center', color: '#999', padding: 40 }}>
            暂无数据
          </div>
        ) : (
          filteredRounds.map(group => (
            <div key={`${group.period}_${group.round_name}`} style={{ marginBottom: 24 }}>
              {/* 轮次分组头部 */}
              <div style={{ 
                background: 'linear-gradient(90deg, #1890ff 0%, #70b8ff 100%)',
                color: 'white',
                padding: '12px 16px',
                borderRadius: 8,
                marginBottom: 12,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                boxShadow: '0 2px 8px rgba(24,144,255,0.3)'
              }}>
                <span style={{ fontSize: 16, fontWeight: 600 }}>
                  {group.period}期 {group.round_name} 共{group.count}场比赛
                </span>
                <Tag style={{ background: 'rgba(255,255,255,0.2)', border: 'none', color: 'white' }}>
                  {group.round_name}
                </Tag>
              </div>
              {/* 该轮次下的比赛表格 */}
              <Table
                columns={matchColumns}
                dataSource={group.matches}
                rowKey="id"
                loading={matchesLoading}
                pagination={false}
                size="middle"
                style={{ marginBottom: 8 }}
              />
            </div>
          ))
        )}
      </Card>
    </div>
  )
}
