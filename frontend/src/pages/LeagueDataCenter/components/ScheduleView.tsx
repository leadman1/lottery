/**
 * 赛程赛果组件（带每轮积分榜）
 */
import React, { useState, useEffect } from 'react';
import { Table, Card, Select, Tag, Empty, Space, Switch, Tooltip, Divider, Row, Col } from 'antd';
import { CalendarOutlined } from '@ant-design/icons';

interface Match {
  match_id: string;
  round_number: number;
  round_name: string;
  home_team: string;
  away_team: string;
  home_score: number | null;
  away_score: number | null;
  match_date: string;
  status: string;
  result?: string;
  home_elo_before?: number;
  away_elo_before?: number;
}

interface StandingsRow {
  position: number;
  team_name: string;
  points: number;
  played: number;
  wins: number;
  draws: number;
  losses: number;
  goals_for: number;
  goals_against: number;
  goal_diff: number;
  elo_rating?: number;
}

interface Props {
  leagueCode: string;
  season: string;
}

const ScheduleView: React.FC<Props> = ({ leagueCode, season }) => {
  const [loading, setLoading] = useState(false);
  const [matches, setMatches] = useState<Match[]>([]);
  const [rounds, setRounds] = useState<{ round_number: number; round_name: string }[]>([]);
  const [selectedRound, setSelectedRound] = useState<number | null>(null);
  const [showElo, setShowElo] = useState(false);
  const [standings, setStandings] = useState<StandingsRow[]>([]);
  const [loadingStandings, setLoadingStandings] = useState(false);

  useEffect(() => {
    loadRounds();
    loadMatches();
  }, [leagueCode, season, showElo]);

  useEffect(() => {
    loadMatches();
    if (selectedRound) {
      loadStandings(selectedRound);
    } else {
      setStandings([]);
    }
  }, [selectedRound]);

  const loadRounds = async () => {
    try {
      const res = await fetch(`/api/league/${leagueCode}/${season}/rounds`);
      const data = await res.json();
      if (data.code === 0 && data.data?.rounds) {
        setRounds(data.data.rounds);
      }
    } catch (error) {
      console.error('加载轮次失败:', error);
    }
  };

  const loadMatches = async () => {
    setLoading(true);
    try {
      const url = `/api/league/${leagueCode}/${season}/schedule?limit=200&include_elo=${showElo}` + 
        (selectedRound ? `&round_num=${selectedRound}` : '');
      const res = await fetch(url);
      const data = await res.json();
      if (data.code === 0 && data.data?.matches) {
        setMatches(data.data.matches);
      }
    } catch (error) {
      console.error('加载赛程失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadStandings = async (round: number) => {
    setLoadingStandings(true);
    try {
      const res = await fetch(`/api/league/${leagueCode}/${season}/standings?round_num=${round}`);
      const data = await res.json();
      if (data.code === 0 && data.data?.standings) {
        setStandings(data.data.standings);
      }
    } catch (error) {
      console.error('加载积分榜失败:', error);
    } finally {
      setLoadingStandings(false);
    }
  };

  const getEloColor = (elo: number | undefined) => {
    if (elo === undefined || elo === null) return '#999';
    if (elo >= 1600) return '#f5222d';
    if (elo >= 1500) return '#52c41a';
    if (elo >= 1400) return '#faad14';
    return '#1890ff';
  };

  const getEloLabel = (elo: number | undefined) => {
    if (elo === undefined || elo === null) return '-';
    return elo.toFixed(0);
  };

  const columns = [
    {
      title: '日期',
      dataIndex: 'match_date',
      key: 'match_date',
      width: 110,
      render: (date: string) => {
        if (!date) return '-';
        const d = new Date(date);
        return `${d.getMonth() + 1}/${d.getDate()} ${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`;
      },
    },
    {
      title: '主队',
      key: 'home',
      width: 150,
      render: (_: any, record: Match) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontWeight: record.home_score !== null && record.result === 'home_win' ? 'bold' : undefined }}>
            {record.home_team}
          </span>
          {showElo && (
            <Tooltip title={`赛前Elo: ${getEloLabel(record.home_elo_before)}`}>
              <Tag color={getEloColor(record.home_elo_before)} style={{ marginLeft: 4, cursor: 'help' }}>
                {getEloLabel(record.home_elo_before)}
              </Tag>
            </Tooltip>
          )}
        </div>
      ),
    },
    {
      title: '比分',
      key: 'score',
      width: 100,
      render: (_: any, record: Match) => {
        if (record.home_score === null || record.away_score === null) {
          return (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Tag>未赛</Tag>
              {showElo && record.home_elo_before !== undefined && record.away_elo_before !== undefined && (
                <span style={{ fontSize: 11, color: '#999' }}>
                  {getEloLabel(record.home_elo_before)} vs {getEloLabel(record.away_elo_before)}
                </span>
              )}
            </div>
          );
        }
        const isHomeWin = record.home_score > record.away_score;
        const isDraw = record.home_score === record.away_score;
        return (
          <span style={{ fontWeight: 'bold' }}>
            <span style={{ color: isHomeWin ? '#52c41a' : isDraw ? '#faad14' : '#999' }}>
              {record.home_score}
            </span>
            <span style={{ margin: '0 8px', color: '#999' }}>-</span>
            <span style={{ color: !isHomeWin && !isDraw ? '#52c41a' : isDraw ? '#faad14' : '#999' }}>
              {record.away_score}
            </span>
          </span>
        );
      },
    },
    {
      title: '客队',
      key: 'away',
      width: 150,
      render: (_: any, record: Match) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {showElo && (
            <Tooltip title={`赛前Elo: ${getEloLabel(record.away_elo_before)}`}>
              <Tag color={getEloColor(record.away_elo_before)} style={{ marginRight: 4, cursor: 'help' }}>
                {getEloLabel(record.away_elo_before)}
              </Tag>
            </Tooltip>
          )}
          <span style={{ fontWeight: record.home_score !== null && record.result === 'away_win' ? 'bold' : undefined }}>
            {record.away_team}
          </span>
        </div>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (status: string) => {
        const statusMap: Record<string, { color: string; text: string }> = {
          scheduled: { color: 'default', text: '待赛' },
          playing: { color: 'processing', text: '进行中' },
          finished: { color: 'success', text: '已结束' },
          cancelled: { color: 'error', text: '取消' },
        };
        const s = statusMap[status] || { color: 'default', text: status };
        return <Tag color={s.color}>{s.text}</Tag>;
      },
    },
  ];

  // 积分榜列
  const standingsColumns = [
    {
      title: '排名',
      dataIndex: 'position',
      key: 'position',
      width: 60,
      render: (pos: number) => (
        <span style={{ 
          fontWeight: 'bold',
          color: pos <= 3 ? '#f5222d' : pos <= 6 ? '#1890ff' : undefined
        }}>
          {pos}
        </span>
      ),
    },
    {
      title: '球队',
      dataIndex: 'team_name',
      key: 'team_name',
    },
    {
      title: '赛',
      dataIndex: 'played',
      key: 'played',
      width: 50,
    },
    {
      title: '胜',
      dataIndex: 'wins',
      key: 'wins',
      width: 50,
    },
    {
      title: '平',
      dataIndex: 'draws',
      key: 'draws',
      width: 50,
    },
    {
      title: '负',
      dataIndex: 'losses',
      key: 'losses',
      width: 50,
    },
    {
      title: '进',
      dataIndex: 'goals_for',
      key: 'goals_for',
      width: 50,
    },
    {
      title: '失',
      dataIndex: 'goals_against',
      key: 'goals_against',
      width: 50,
    },
    {
      title: '净',
      dataIndex: 'goal_diff',
      key: 'goal_diff',
      width: 50,
      render: (diff: number) => (
        <span style={{ color: diff > 0 ? '#52c41a' : diff < 0 ? '#f5222d' : undefined }}>
          {diff > 0 ? `+${diff}` : diff}
        </span>
      ),
    },
    {
      title: '积分',
      dataIndex: 'points',
      key: 'points',
      width: 60,
      render: (pts: number) => <span style={{ fontWeight: 'bold', color: '#1890ff' }}>{pts}</span>,
    },
    {
      title: 'Elo',
      dataIndex: 'elo_rating',
      key: 'elo_rating',
      width: 80,
      render: (elo: number | undefined | null) => {
        if (elo === undefined || elo === null) return <span style={{ color: '#999' }}>-</span>;
        const color = elo >= 1600 ? '#f5222d' : elo >= 1500 ? '#52c41a' : elo >= 1400 ? '#faad14' : '#1890ff';
        return <span style={{ fontWeight: 'bold', color }}>{elo.toFixed(0)}</span>;
      },
    },
  ];

  // 获取当前选中的轮次名称
  const selectedRoundName = selectedRound 
    ? rounds.find(r => r.round_number === selectedRound)?.round_name || `第${selectedRound}轮`
    : null;

  return (
    <Card>
      <Space style={{ marginBottom: 16, width: '100%', justifyContent: 'space-between' }}>
        <Space>
          <CalendarOutlined />
          <span>赛程赛果</span>
          <Select
            placeholder="选择轮次查看积分榜"
            allowClear
            style={{ width: 200 }}
            value={selectedRound}
            onChange={(val) => setSelectedRound(val)}
          >
            {rounds.map(r => (
              <Select.Option key={r.round_number} value={r.round_number}>
                {r.round_name || `第${r.round_number}轮`}
              </Select.Option>
            ))}
          </Select>
          {selectedRoundName && (
            <Tag color="blue">{selectedRoundName}</Tag>
          )}
        </Space>
        <Space>
          <span>Elo展示:</span>
          <Switch checked={showElo} onChange={setShowElo} />
        </Space>
      </Space>

      {showElo && (
        <div style={{ marginBottom: 12, padding: '8px 12px', background: '#f5f5f5', borderRadius: 4, fontSize: 12 }}>
          <strong>Elo说明:</strong> 红色(&gt;=1600)=强队 | 绿色(1500-1600)=中上 | 黄色(1400-1500)=中游 | 蓝色(&lt;1400)=弱队 | 基准1500
        </div>
      )}

      {/* 比赛列表 */}
      {matches.length > 0 ? (
        <>
          <Table
            dataSource={matches.map((m, i) => ({ ...m, key: i }))}
            columns={columns}
            loading={loading}
            pagination={{ pageSize: 15, showSizeChanger: false }}
            size="middle"
            title={() => (
              <span style={{ fontWeight: 'bold' }}>
                {selectedRoundName ? `${selectedRoundName} 比赛` : '全部比赛'}
              </span>
            )}
          />

          {/* 该轮积分榜 */}
          {selectedRound && standings.length > 0 && (
            <>
              <Divider>
                <span style={{ fontWeight: 'bold', color: '#1890ff' }}>
                  {selectedRoundName} 积分榜
                </span>
              </Divider>
              <Table
                dataSource={standings.map((s, i) => ({ ...s, key: i }))}
                columns={standingsColumns}
                loading={loadingStandings}
                pagination={false}
                size="small"
                rowClassName={(_record: StandingsRow, index: number) => 
                  index < 3 ? 'top-three' : index >= standings.length - 2 ? 'bottom-two' : ''
                }
              />
              <div style={{ marginTop: 8, fontSize: 12, color: '#999' }}>
                <span style={{ color: '#f5222d' }}>■</span> 前3名(争冠区) &nbsp;
                <span style={{ color: '#1890ff' }}>■</span> 前6名(附加赛) &nbsp;
                <span style={{ color: '#f5222d' }}>■</span> 后2名(降级区)
              </div>
            </>
          )}
        </>
      ) : (
        <Empty description="暂无赛程数据" />
      )}
    </Card>
  );
};

export default ScheduleView;
