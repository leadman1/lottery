import { useState, useEffect, useCallback, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Table, Tag, Space, Button, Select, Row, Col, Statistic, Tooltip, message, Popconfirm, DatePicker, Modal, InputNumber, Form,
} from 'antd'
import {
  EyeOutlined, ReloadOutlined, TrophyOutlined,
  ThunderboltOutlined, MedicineBoxOutlined, SyncOutlined, EditOutlined,
  CheckCircleOutlined, ClockCircleOutlined, ShoppingCartOutlined,
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'
import BetSlipPanel from '../../components/BetSlip'
import { useBetSlip } from '../../contexts/BetSlipContext'

const api = axios.create({ baseURL: '/api' })

interface MatchItem {
  id: number
  league: string
  round: string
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
    handicap_away: number | null
    has_score_odds: boolean
    has_total_goals: boolean
    has_half_full: boolean
  }
}

// 轮次分组
interface RoundGroup {
  period: string
  round_name: string  // 如 周二
  count: number
  matches: MatchItem[]
}

export default function Matches() {
  const navigate = useNavigate()
  const { refresh: refreshBetSlip } = useBetSlip()
  const [matches, setMatches] = useState<MatchItem[]>([])
  const [loading, setLoading] = useState(false)
  const [leagues, setLeagues] = useState<string[]>([])
  const [filterLeague, setFilterLeague] = useState<string | undefined>(undefined)
  const [filterPeriod, setFilterPeriod] = useState<string>('latest')  // 期次筛选，默认最近一个
  const [availablePeriods, setAvailablePeriods] = useState<string[]>([])  // 可选期次列表
  const [sortScheduled, setSortScheduled] = useState<string>('time_asc')  // 未开始比赛排序
  const [fetchingResults, setFetchingResults] = useState(false)
  const [resultDate, setResultDate] = useState<dayjs.Dayjs | null>(dayjs().subtract(1, 'day')) // 默认昨天
  
  // 编辑比分相关状态
  const [editModalVisible, setEditModalVisible] = useState(false)
  const [editingMatch, setEditingMatch] = useState<MatchItem | null>(null)
  const [editForm] = Form.useForm()

  const fetchMatches = useCallback(async () => {
    setLoading(true)
    try {
      const params: Record<string, string> = { limit: '200' }
      if (filterLeague) params.league = filterLeague
      const { data } = await api.get('/matches', { params })
      const allMatches: MatchItem[] = data || []
      
      // 提取所有可用的期次列表（按期次降序）
      const periods = [...new Set(allMatches.map((m: MatchItem) => m.period).filter(Boolean) as string[])].sort((a: string, b: string) => b.localeCompare(a))
      setAvailablePeriods(periods)
      
      setMatches(allMatches)
    } catch {
      // ignore
    } finally {
      setLoading(false)
    }
  }, [filterLeague])

  // 对比赛列表进行排序
  const sortMatches = (matchList: MatchItem[], sortType: string): MatchItem[] => {
    return [...matchList].sort((a, b) => {
      if (sortType === 'time_asc') {
        return new Date(a.match_time).getTime() - new Date(b.match_time).getTime()
      } else if (sortType === 'time_desc') {
        return new Date(b.match_time).getTime() - new Date(a.match_time).getTime()
      } else if (sortType === 'round_asc') {
        const aRound = a.round || 'zzz'
        const bRound = b.round || 'zzz'
        return aRound.localeCompare(bRound)
      } else if (sortType === 'round_desc') {
        const aRound = a.round || 'zzz'
        const bRound = b.round || 'zzz'
        return bRound.localeCompare(aRound)
      }
      return 0
    })
  }

  const fetchLeagues = useCallback(async () => {
    try {
      const { data } = await api.get('/fetch/leagues')
      setLeagues(data.leagues || [])
    } catch {
      // ignore
    }
  }, [])

  // 采集赛果
  const fetchResults = async () => {
    setFetchingResults(true)
    try {
      const params: Record<string, string> = {}
      if (resultDate) params.target_date = resultDate.format('YYYY-MM-DD')
      const { data } = await api.post('/fetch/results', null, { params })
      message.success(data.message || '赛果采集完成')
      fetchMatches() // 刷新比赛列表
    } catch {
      message.error('赛果采集失败')
    } finally {
      setFetchingResults(false)
    }
  }

  // 打开编辑比分弹窗
  const openEditScore = (match: MatchItem) => {
    setEditingMatch(match)
    setEditModalVisible(true)
    editForm.setFieldsValue({
      home_score: match.home_score ?? 0,
      away_score: match.away_score ?? 0,
    })
  }

  // 保存比分
  const saveScore = async () => {
    try {
      const values = await editForm.validateFields()
      const { data } = await api.put(`/fetch/match/${editingMatch?.id}/score`, null, {
        params: { home_score: values.home_score, away_score: values.away_score }
      })
      message.success(data.message || '比分更新成功')
      setEditModalVisible(false)
      fetchMatches()
    } catch {
      message.error('比分更新失败')
    }
  }

  useEffect(() => {
    fetchMatches()
    fetchLeagues()
  }, [fetchMatches, fetchLeagues])

  // 期次变化时强制刷新 finishedGroups
  useEffect(() => {
    // 当 filterPeriod 变化时，检查是否需要重新加载数据
    if (filterPeriod !== 'latest' && filterPeriod && !availablePeriods.includes(filterPeriod)) {
      // 如果选择的期次不在列表中，重新加载数据
      fetchMatches()
    }
  }, [filterPeriod, availablePeriods, fetchMatches])

  const columns = [
    {
      title: '编号',
      dataIndex: 'round',
      key: 'round',
      width: 90,
      render: (v: string) => <span style={{ color: '#666', fontSize: 12 }}>{v}</span>,
    },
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
      render: (v: string) => <span style={{ fontWeight: 500 }}>{v}</span>,
    },
    {
      title: '比分',
      key: 'score',
      width: 70,
      align: 'center' as const,
      render: (_: unknown, r: MatchItem) =>
        r.home_score != null ? (
          <span style={{ fontWeight: 'bold', color: '#1890ff', fontSize: 16 }}>
            {r.home_score} - {r.away_score}
          </span>
        ) : (
          <span style={{ color: '#ccc' }}>vs</span>
        ),
    },
    {
      title: '客队',
      dataIndex: 'away_team',
      key: 'away_team',
      width: 120,
      render: (v: string) => <span style={{ fontWeight: 500 }}>{v}</span>,
    },
    {
      title: '比赛时间',
      dataIndex: 'match_time',
      key: 'match_time',
      width: 140,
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
      title: '胜平负',
      key: 'odds_win',
      width: 100,
      render: (_: unknown, r: MatchItem) => {
        const o = r.odds_summary
        if (!o || !o.home_win) return <span style={{ color: '#ccc' }}>-</span>
        return (
          <Space>
            <Tooltip title={`主胜 ${o.home_win} → 添加到选单`}>
              <Tag
                color="red"
                style={{ cursor: 'pointer', margin: 0 }}
                onClick={() => addToSlip(r.id, 'home_win')}
              >
                胜 {o.home_win.toFixed(2)}
              </Tag>
            </Tooltip>
            <Tooltip title={`平局 ${o.draw} → 添加到选单`}>
              <Tag
                color="orange"
                style={{ cursor: 'pointer', margin: 0 }}
                onClick={() => addToSlip(r.id, 'draw')}
              >
                平 {o.draw.toFixed(2)}
              </Tag>
            </Tooltip>
            <Tooltip title={`客胜 ${o.away_win} → 添加到选单`}>
              <Tag
                color="blue"
                style={{ cursor: 'pointer', margin: 0 }}
                onClick={() => addToSlip(r.id, 'away_win')}
              >
                负 {o.away_win.toFixed(2)}
              </Tag>
            </Tooltip>
          </Space>
        )
      },
    },
    {
      title: '让球',
      key: 'odds_handicap',
      width: 100,
      render: (_: unknown, r: MatchItem) => {
        const o = r.odds_summary
        if (!o || !o.handicap) return <span style={{ color: '#ccc' }}>-</span>
        return (
          <Space>
            <Tooltip title={`让球主胜 ${o.handicap_home} (${o.handicap > 0 ? '+' : ''}${o.handicap}) → 添加到选单`}>
              <Tag
                color="red"
                style={{ cursor: 'pointer', margin: 0, fontSize: 11 }}
                onClick={() => addToSlip(r.id, 'handicap_home_win')}
              >
                让胜 {o.handicap_home?.toFixed(2) || '-'}
              </Tag>
            </Tooltip>
            <Tooltip title={`让球客胜 ${o.handicap_away} (${o.handicap > 0 ? '+' : ''}${o.handicap}) → 添加到选单`}>
              <Tag
                color="blue"
                style={{ cursor: 'pointer', margin: 0, fontSize: 11 }}
                onClick={() => addToSlip(r.id, 'handicap_away_win')}
              >
                让负 {o.handicap_away?.toFixed(2) || '-'}
              </Tag>
            </Tooltip>
          </Space>
        )
      },
    },
    {
      title: '数据',
      key: 'flags',
      width: 160,
      render: (_: unknown, r: MatchItem) => {
        const o = r.odds_summary
        return (
          <Space size={2} wrap>
            {o?.has_score_odds && <Tag color="purple" style={{ fontSize: 10 }}>比分</Tag>}
            {o?.has_total_goals && <Tag color="cyan" style={{ fontSize: 10 }}>进球</Tag>}
            {o?.has_half_full && <Tag color="geekblue" style={{ fontSize: 10 }}>半全</Tag>}
            {r.injury_count > 0
              ? <Tag color="red" style={{ fontSize: 10 }}>伤停{r.injury_count}</Tag>
              : null
            }
          </Space>
        )
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 140,
      render: (_: unknown, r: MatchItem) => (
        <Space>
          <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => navigate(`/match/${r.id}`)}>
            详情
          </Button>
          {r.status === 'finished' && (
            <Button type="link" size="small" icon={<EditOutlined />} onClick={() => openEditScore(r)}>
              比分
            </Button>
          )}
        </Space>
      ),
    },
  ]

  const scheduled = matches.filter(m => m.status === 'scheduled').length
  const finished = matches.filter(m => m.status === 'finished').length
  const withOdds = matches.filter(m => m.odds_summary?.home_win).length

  // 按轮次分组 - 从 match_num 中提取"周X"前缀
  const roundGroups: RoundGroup[] = useMemo(() => {
    const groups: Record<string, RoundGroup> = {}
    
    for (const m of matches) {
      // 从 match_num 提取轮次名称 如 "周二001" -> "周二"
      const matchNum = m.match_num || m.round || ''
      const roundMatch = matchNum.match(/^([周日月火水木金土]+)/)
      const roundName = roundMatch ? roundMatch[1] : '未知'
      const period = m.period || 'unknown'
      
      // 轮次 key = 期次+轮次名 如 "260811_周二"
      const key = `${period}_${roundName}`
      
      if (!groups[key]) {
        groups[key] = {
          period: period,
          round_name: roundName,
          count: 0,
          matches: []
        }
      }
      groups[key].matches.push(m)
      groups[key].count++
    }
    
    // 1. 每个轮次内按时间排序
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

  // 已结束比赛 - 根据期次筛选
  const finishedGroups = useMemo(() => {
    // 确定要显示的期次
    let targetPeriod = filterPeriod
    if (targetPeriod === 'latest') {
      targetPeriod = availablePeriods[0] || ''
    }
    
    if (!targetPeriod) return []
    
    // 筛选指定期次的已结束比赛并分组
    const filteredMatches = matches.filter(m => 
      m.status === 'finished' && m.period === targetPeriod
    )
    
    const groups: Record<string, RoundGroup> = {}
    for (const m of filteredMatches) {
      const matchNum = m.match_num || m.round || ''
      const roundMatch = matchNum.match(/^([周日月火水木金土]+)/)
      const roundName = roundMatch ? roundMatch[1] : '未知'
      const period = m.period || 'unknown'
      const key = `${period}_${roundName}`
      
      if (!groups[key]) {
        groups[key] = { period, round_name: roundName, count: 0, matches: [] }
      }
      groups[key].matches.push(m)
      groups[key].count++
    }
    
    // 每个轮次内按时间排序
    for (const key in groups) {
      groups[key].matches.sort((a, b) => (a.match_time || '').localeCompare(b.match_time || ''))
    }
    
    // 按轮次排序
    return Object.values(groups).sort((a, b) => {
      const order = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
      return order.indexOf(a.round_name) - order.indexOf(b.round_name)
    })
  }, [matches, filterPeriod, availablePeriods])

  // 确保期次选择变化时 UI 更新
  const currentPeriod = filterPeriod === 'latest' ? (availablePeriods[0] || '暂无数据') : filterPeriod

  // 添加到投注单
  const addToSlip = async (matchId: number, betType: string) => {
    try {
      const response = await api.post('/bet-slips/quick-add', null, {
        params: { match_id: matchId, bet_type: betType }
      })
      if (response.status === 200) {
        message.success('已添加到投注选单')
        refreshBetSlip()  // 刷新投注单显示
      }
    } catch (e: any) {
      message.error(e.response?.data?.detail || '添加失败')
    }
  }

  return (
    <div>
      {/* 投注选单面板 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={16}>
          <BetSlipPanel />
        </Col>
        <Col span={8}>
          <Card size="small" title={<Space><ShoppingCartOutlined /><span>使用说明</span></Space>}>
            <ul style={{ margin: 0, paddingLeft: 20, fontSize: 13 }}>
              <li>点击比赛赔率中的 胜/平/负 添加到投注选单</li>
              <li>设置投注金额，系统自动计算预期收益</li>
              <li>选择多场比赛自动组成串关</li>
              <li>确认投注后选单清空，可继续下一轮</li>
            </ul>
          </Card>
        </Col>
      </Row>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <TrophyOutlined style={{ marginRight: 8 }} />
          比赛管理
        </h2>
        <Space>
          <Select
            placeholder="筛选联赛"
            allowClear
            style={{ width: 120 }}
            value={filterLeague}
            onChange={setFilterLeague}
            options={leagues.map(l => ({ label: l, value: l }))}
          />
          <Select
            value={filterPeriod}
            onChange={setFilterPeriod}
            style={{ width: 130 }}
            options={[
              { label: '最近一期', value: 'latest' },
              ...availablePeriods.map(p => ({ label: `${p}期`, value: p }))
            ]}
          />
          <Select
            value={sortScheduled}
            onChange={setSortScheduled}
            options={[
              { label: '时间 最新', value: 'time_desc' },
              { label: '时间 最早', value: 'time_asc' },
            ]}
            style={{ width: 100 }}
          />
          <DatePicker
            value={resultDate}
            onChange={setResultDate}
            placeholder="选择赛果日期"
            format="YYYY-MM-DD"
            style={{ width: 140 }}
            allowClear={false}
          />
          <Popconfirm
            title={resultDate ? `确定要采集 ${resultDate.format('YYYY-MM-DD')} 的赛果吗？` : '确定要采集今日赛果吗？'}
            onConfirm={fetchResults}
          >
            <Button 
              icon={<SyncOutlined />} 
              loading={fetchingResults}
            >
              采集赛果
            </Button>
          </Popconfirm>
          <Button icon={<ReloadOutlined />} onClick={fetchMatches}>刷新</Button>
        </Space>
      </div>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card size="small">
            <Statistic title="总比赛" value={matches.length} prefix={<TrophyOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic title="未开始" value={scheduled} prefix={<ThunderboltOutlined />} valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic title="已结束" value={finished} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic title="有赔率" value={withOdds} prefix={<MedicineBoxOutlined />} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
      </Row>

      {/* 未开始比赛 - 按时间排序 */}
      {scheduled > 0 && (
        <Card title={<span style={{ color: '#faad14' }}><ClockCircleOutlined /> 未开始 ({scheduled})</span>} style={{ marginBottom: 16 }}>
          <Table
            columns={columns}
            dataSource={matches.filter(m => m.status !== 'finished').sort((a, b) => (a.match_time || '').localeCompare(b.match_time || ''))}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10, showSizeChanger: false }}
            size="small"
          />
        </Card>
      )}

      {/* 已结束比赛 - 按轮次分组 */}
      {finishedGroups.length > 0 && (
        <Card title={<span style={{ color: '#52c41a' }}><CheckCircleOutlined /> 已结束 ({finishedGroups.reduce((sum, g) => sum + g.matches.length, 0)})</span>}>
          {finishedGroups.map(group => (
            <div key={`finished_${group.period}_${group.round_name}`} style={{ marginBottom: 16 }}>
              {/* 轮次分组头部 */}
              <div style={{ 
                background: 'linear-gradient(90deg, #52c41a 0%, #95de64 100%)',
                color: 'white',
                padding: '8px 12px',
                borderRadius: 6,
                marginBottom: 8,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
              }}>
                <span style={{ fontSize: 14, fontWeight: 600 }}>
                  {group.period}期 {group.round_name} 共{group.matches.length}场比赛
                </span>
              </div>
              <Table
                columns={columns}
                dataSource={group.matches}
                rowKey="id"
                loading={loading}
                pagination={false}
                size="small"
              />
            </div>
          ))}
        </Card>
      )}

      {/* 编辑比分弹窗 */}
      <Modal
        title={`编辑比分 - ${editingMatch?.home_team} vs ${editingMatch?.away_team}`}
        open={editModalVisible}
        onOk={saveScore}
        onCancel={() => setEditModalVisible(false)}
        okText="保存"
        cancelText="取消"
      >
        <Form form={editForm} layout="inline" style={{ justifyContent: 'center', gap: 16 }}>
          <Form.Item label={editingMatch?.home_team} name="home_score">
            <InputNumber min={0} max={20} style={{ width: 80 }} />
          </Form.Item>
          <span style={{ fontSize: 24, fontWeight: 'bold', lineHeight: '32px' }}>-</span>
          <Form.Item label={editingMatch?.away_team} name="away_score">
            <InputNumber min={0} max={20} style={{ width: 80 }} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
