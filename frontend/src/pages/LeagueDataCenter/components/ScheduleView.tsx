/**
 * 赛程赛果组件（带每轮积分榜）
 */
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Table, Card, Select, Tag, Empty, Space, Switch, Tooltip, Divider, Row, Col, Collapse, Alert, Button } from 'antd';
import { CalendarOutlined, InfoCircleOutlined, EyeOutlined } from '@ant-design/icons';

// ELO详细计算规则
const ELO_RULES = [
  { key: '1', label: '期望得分公式', content: 
    <div style={{ fontFamily: 'monospace', background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
      <div style={{ marginBottom: 8 }}>期望得分 = 1 / (1 + 10<sup>((对手Elo - 我方Elo - 主场优势) / 400)</sup>)</div>
      <div style={{ fontSize: 12, color: '#666' }}>
        例如: 主队Elo=1550, 客队Elo=1450, 主场优势=50<br/>
        期望 = 1 / (1 + 10<sup>((1450-1550-50)/400)</sup>) = 1 / (1 + 10<sup>-0.375</sup>) ≈ 0.70<br/>
        即主队获胜概率约70%
      </div>
    </div>
  },
  { key: '2', label: 'Elo变化计算', content: 
    <div style={{ fontFamily: 'monospace', background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
      <div style={{ marginBottom: 8 }}>Elo变化 = K因子 × (实际得分 - 期望得分)</div>
      <div style={{ marginBottom: 8 }}>K因子 = 32 (学习率)</div>
      <div style={{ fontSize: 12, color: '#666' }}>
        例如: 主队获胜(实际=1.0, 期望=0.70)<br/>
        变化 = 32 × (1.0 - 0.70) = +9.6<br/>
        主队Elo: 1550 → 1560 (+9.6)<br/>
        客队Elo: 1450 → 1440 (-9.6)
      </div>
    </div>
  },
  { key: '3', label: '主场优势', content: 
    <div style={{ fontFamily: 'monospace', background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
      <div>主场优势 = +50 Elo</div>
      <div style={{ fontSize: 12, color: '#666', marginTop: 8 }}>
        相当于让主队在计算期望时多50 Elo优势
      </div>
    </div>
  },
  { key: '4', label: '赛季回归', content: 
    <div style={{ fontFamily: 'monospace', background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
      <div style={{ marginBottom: 8 }}>新赛季Elo = 1500 × 0.1 + 上赛季末Elo × 0.9</div>
      <div style={{ fontSize: 12, color: '#666' }}>
        每个赛季结束后，Elo向1500回归10%<br/>
        例如: 上赛季末Elo=1650<br/>
        新赛季初Elo = 1500×0.1 + 1650×0.9 = 150 + 1485 = 1635
      </div>
    </div>
  },
  { key: '5', label: 'Elo等级划分', content: 
    <div style={{ fontFamily: 'monospace', background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
      <div style={{ marginBottom: 4 }}><span style={{ color: '#f5222d' }}>■</span> ≥1600: 强队 (冠军级别)</div>
      <div style={{ marginBottom: 4 }}><span style={{ color: '#52c41a' }}>■</span> 1500-1600: 中上 (欧战区)</div>
      <div style={{ marginBottom: 4 }}><span style={{ color: '#faad14' }}>■</span> 1400-1500: 中游 (无欲无求)</div>
      <div style={{ marginBottom: 4 }}><span style={{ color: '#1890ff' }}>■</span> &lt;1400: 弱队 (降级热门)</div>
      <div style={{ fontSize: 12, color: '#666', marginTop: 8 }}>
        基准值: 1500 (联赛平均水平)
      </div>
    </div>
  },
];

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
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [matches, setMatches] = useState<Match[]>([]);
  const [rounds, setRounds] = useState<{ round_number: number; round_name: string }[]>([]);
  const [selectedRound, setSelectedRound] = useState<number | null>(null);
  const [showElo, setShowElo] = useState(false);
  const [standings, setStandings] = useState<StandingsRow[]>([]);
  const [loadingStandings, setLoadingStandings] = useState(false);
  const [showEloRules, setShowEloRules] = useState(false);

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
        const roundsData = data.data.rounds;
        setRounds(roundsData);
        
        // 自动选择最新一个有比赛结果的轮次来显示积分榜
        // 优先选择最后一轮（已完成比赛的那轮）
        if (roundsData.length > 0) {
          // 从最后一轮往前找，找到有比赛结果的轮次
          for (let i = roundsData.length - 1; i >= 0; i--) {
            const roundNum = roundsData[i].round_number;
            // 检查该轮是否有已结束的比赛
            const checkRes = await fetch(`/api/league/${leagueCode}/${season}/schedule?round_num=${roundNum}&limit=10&status=finished`);
            const checkData = await checkRes.json();
            if (checkData.code === 0 && checkData.data?.matches?.length > 0) {
              setSelectedRound(roundNum);
              break;
            }
          }
          // 如果没找到已完成的轮次，选择最新一轮
          if (!selectedRound) {
            setSelectedRound(roundsData[roundsData.length - 1].round_number);
          }
        }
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
    {
      title: '操作',
      key: 'action',
      width: 80,
      render: (_: any, record: Match) => (
        <Button 
          type="link" 
          size="small" 
          icon={<EyeOutlined />} 
          onClick={() => navigate(`/match/${record.match_id}`)}
        >
          详情
        </Button>
      ),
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
          <Tooltip title="Elo计算规则">
            <Tag 
              color={showEloRules ? 'blue' : 'default'}
              onClick={() => setShowEloRules(!showEloRules)}
              style={{ cursor: 'pointer' }}
            >
              <InfoCircleOutlined /> 计算规则
            </Tag>
          </Tooltip>
        </Space>
      </Space>

      {showEloRules && (
        <Collapse 
          defaultActiveKey={['1', '2']}
          style={{ marginBottom: 16 }}
          items={ELO_RULES.map(rule => ({
            key: rule.key,
            label: rule.label,
            children: rule.content,
          }))}
        />
      )}

      {showElo && !showEloRules && (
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
