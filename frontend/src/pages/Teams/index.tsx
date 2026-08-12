import { useState, useEffect, useCallback } from 'react'
import { 
  Card, Table, Tag, Select, Space, Button, Row, Col, Statistic, 
  Modal, Timeline, message, Tooltip, Popconfirm 
} from 'antd'
import { 
  TeamOutlined, ReloadOutlined, TrophyOutlined, 
  CloudDownloadOutlined, HistoryOutlined, SyncOutlined 
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'

const api = axios.create({ baseURL: '/api' })

interface TeamItem {
  id: number
  name: string
  short_name: string | null
  league: string
  country: string | null
  elo_rating: number
  elo_season: string | null
  elo_updated_at: string | null
  elo_source: string | null
  attack_strength: number | null
  defense_strength: number | null
  home_advantage: number
}

interface EloHistory {
  id: number
  season: string
  elo_rating: number
  rank: number | null
  source: string
  collected_at: string | null
}



export default function Teams() {
  const [teams, setTeams] = useState<TeamItem[]>([])
  const [loading, setLoading] = useState(false)
  const [filterLeague, setFilterLeague] = useState<string | undefined>(undefined)
  const [leagues, setLeagues] = useState<string[]>([])
  
  // ELO采集相关状态
  const [fetchingElo, setFetchingElo] = useState(false)
  const [fetchTarget, setFetchTarget] = useState<string | null>(null)
  
  // 历史记录弹窗
  const [historyVisible, setHistoryVisible] = useState(false)
  const [historyTeam, setHistoryTeam] = useState<string | null>(null)
  const [eloHistory, setEloHistory] = useState<EloHistory[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)

  const fetchTeams = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/elo/teams', { 
        params: filterLeague ? { league: filterLeague } : {} 
      })
      setTeams(data.teams || [])
    } catch {
      // ignore
    } finally {
      setLoading(false)
    }
  }, [filterLeague])

  const fetchLeagues = useCallback(async () => {
    try {
      const { data } = await api.get('/elo/leagues')
      setLeagues(data.leagues || [])
    } catch {
      // ignore
    }
  }, [])

  useEffect(() => {
    fetchTeams()
    fetchLeagues()
  }, [fetchTeams, fetchLeagues])

  // 采集单个球队ELO
  const fetchTeamElo = async (teamId: number, teamName: string) => {
    setFetchingElo(true)
    setFetchTarget(teamName)
    try {
      const { data } = await api.post(`/elo/fetch/team/${teamId}?season=2024-2025`)
      if (data.skipped) {
        message.info(data.message || `${teamName} 数据未变化，无需更新`)
      } else {
        message.success(`成功更新 ${teamName} 的ELO评分: ${data.data?.elo}`)
      }
      fetchTeams()
    } catch {
      message.error(`获取 ${teamName} 的ELO数据失败`)
    } finally {
      setFetchingElo(false)
      setFetchTarget(null)
    }
  }

  // 采集联赛ELO
  const fetchLeagueElo = async (league: string) => {
    setFetchingElo(true)
    setFetchTarget(league)
    try {
      const { data } = await api.post(`/elo/fetch/league/${league}?season=2024-2025`)
      message.success(`成功更新 ${data.updated_teams?.length || 0} 个球队的ELO评分`)
      fetchTeams()
    } catch {
      message.error(`获取 ${league} 的ELO数据失败`)
    } finally {
      setFetchingElo(false)
      setFetchTarget(null)
    }
  }

  // 采集所有ELO
  const fetchAllElo = async () => {
    setFetchingElo(true)
    setFetchTarget('全部')
    try {
      const { data } = await api.post('/elo/fetch/all?season=2024-2025')
      message.success(data.message || `成功更新 ${data.total_updated || 0} 个球队的ELO评分`)
      fetchTeams()
    } catch {
      message.error('获取ELO数据失败')
    } finally {
      setFetchingElo(false)
      setFetchTarget(null)
    }
  }

  // 查看球队ELO历史
  const viewEloHistory = async (teamId: number, teamName: string) => {
    setHistoryTeam(teamName)
    setHistoryVisible(true)
    setHistoryLoading(true)
    try {
      const { data } = await api.get(`/elo/team/${teamId}/history`)
      setEloHistory(data.history || [])
    } catch {
      message.error('获取ELO历史失败')
    } finally {
      setHistoryLoading(false)
    }
  }

  const columns = [
    {
      title: '球队',
      dataIndex: 'name',
      key: 'name',
      width: 140,
      render: (v: string, r: TeamItem) => (
        <span style={{ fontWeight: 500 }}>
          {v}
          {r.short_name && <span style={{ color: '#999', fontSize: 12, marginLeft: 4 }}>({r.short_name})</span>}
        </span>
      ),
    },
    {
      title: '联赛',
      dataIndex: 'league',
      key: 'league',
      width: 80,
      render: (v: string) => <Tag color="blue">{v}</Tag>,
    },

    {
      title: 'ELO评分',
      dataIndex: 'elo_rating',
      key: 'elo_rating',
      width: 90,
      sorter: (a: TeamItem, b: TeamItem) => a.elo_rating - b.elo_rating,
      render: (v: number) => (
        <span style={{ fontWeight: 'bold', color: v >= 1600 ? '#52c41a' : v >= 1400 ? '#faad14' : '#999' }}>
          {v?.toFixed(0) || '1500'}
        </span>
      ),
    },
    {
      title: '赛季',
      dataIndex: 'elo_season',
      key: 'elo_season',
      width: 80,
      render: (v: string | null) => v ? <Tag>{v}</Tag> : <span style={{ color: '#ccc' }}>-</span>,
    },
    {
      title: '更新时间',
      dataIndex: 'elo_updated_at',
      key: 'elo_updated_at',
      width: 100,
      render: (v: string | null) => v ? (
        <Tooltip title={dayjs(v).format('YYYY-MM-DD HH:mm:ss')}>
          <span style={{ fontSize: 12 }}>{dayjs(v).format('MM-DD HH:mm')}</span>
        </Tooltip>
      ) : <span style={{ color: '#ccc' }}>-</span>,
    },
    {
      title: '操作',
      key: 'action',
      width: 140,
      render: (_: unknown, r: TeamItem) => (
        <Space size="small">
          <Button 
            type="link" 
            size="small" 
            icon={<CloudDownloadOutlined />}
            onClick={() => fetchTeamElo(r.id, r.name)}
            loading={fetchingElo && fetchTarget === r.name}
          >
            采集
          </Button>
          <Button 
            type="link" 
            size="small" 
            icon={<HistoryOutlined />}
            onClick={() => viewEloHistory(r.id, r.name)}
          >
            历史
          </Button>
        </Space>
      ),
    },
  ]

  const avgElo = teams.length 
    ? (teams.reduce((s, t) => s + (t.elo_rating || 1500), 0) / teams.length).toFixed(0)
    : 0

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <TeamOutlined style={{ marginRight: 8 }} />
          球队数据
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
          {filterLeague && (
            <Popconfirm
              title={`确定要采集 ${filterLeague} 的ELO数据吗？`}
              onConfirm={() => fetchLeagueElo(filterLeague)}
            >
              <Button 
                icon={<CloudDownloadOutlined />} 
                loading={fetchingElo && fetchTarget === filterLeague}
              >
                采集{filterLeague}ELO
              </Button>
            </Popconfirm>
          )}
          <Popconfirm
            title="确定要采集所有联赛的ELO数据吗？"
            onConfirm={fetchAllElo}
          >
            <Button 
              type="primary"
              icon={<SyncOutlined />} 
              loading={fetchingElo && fetchTarget === '全部'}
            >
              采集全部ELO
            </Button>
          </Popconfirm>
          <Button icon={<ReloadOutlined />} onClick={fetchTeams}>刷新</Button>
        </Space>
      </div>

      {/* 统计 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card size="small">
            <Statistic title="球队总数" value={teams.length} prefix={<TeamOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic title="覆盖联赛" value={leagues.length} prefix={<TrophyOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic title="平均ELO" value={avgElo} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card size="small">
            <Statistic 
              title="已更新ELO" 
              value={teams.filter(t => t.elo_updated_at).length} 
              suffix={`/ ${teams.length}`}
              valueStyle={{ color: '#faad14' }} 
            />
          </Card>
        </Col>
      </Row>

      <Card>
        <Table
          columns={columns}
          dataSource={teams}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 15, showSizeChanger: false, showTotal: (t) => `共 ${t} 支球队` }}
          size="middle"
        />
      </Card>

      {/* ELO历史记录弹窗 */}
      <Modal
        title={`ELO历史记录 - ${historyTeam}`}
        open={historyVisible}
        onCancel={() => setHistoryVisible(false)}
        footer={null}
        width={600}
      >
        <Timeline
          items={eloHistory.map(h => ({
            children: (
              <div>
                <div style={{ fontWeight: 500 }}>
                  {h.season} - ELO: {h.elo_rating.toFixed(0)}
                  {h.rank && <Tag style={{ marginLeft: 8 }}>排名: {h.rank}</Tag>}
                </div>
                <div style={{ color: '#666', fontSize: 12 }}>
                  来源: {h.source} | 采集时间: {h.collected_at ? dayjs(h.collected_at).format('YYYY-MM-DD HH:mm') : '-'}
                </div>
              </div>
            )
          }))}
        />
        {eloHistory.length === 0 && !historyLoading && (
          <div style={{ textAlign: 'center', color: '#999' }}>暂无历史记录</div>
        )}
      </Modal>
    </div>
  )
}
