/**
 * Elo排行榜组件
 */
import React from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Table, Tag, Button, Tooltip } from 'antd';
import { EloRanking } from '@/api/leagueData';

interface Props {
  data: EloRanking[];
  loading: boolean;
}

const EloRankingTable: React.FC<Props> = ({ data, loading }) => {
  const navigate = useNavigate();
  const params = useParams();
  const leagueCode = params.leagueCode || 'K1';
  const season = params.season || '2026';
  
  const handleViewDetail = (teamName: string) => {
    navigate(`/league/${leagueCode}/${season}/team/${encodeURIComponent(teamName)}`);
  };
  const columns = [
    {
      title: '排名',
      dataIndex: 'rank',
      key: 'rank',
      width: 70,
      render: (rank: number) => {
        let color = '#999';
        if (rank <= 3) color = '#faad14';
        else if (rank <= 10) color = '#52c41a';
        return <Tag color={color}>{rank}</Tag>;
      },
    },
    {
      title: '球队',
      dataIndex: 'team_name',
      key: 'team_name',
      render: (name: string) => <span style={{ fontWeight: 500 }}>{name}</span>,
    },
    {
      title: 'Elo评分',
      dataIndex: 'elo_rating',
      key: 'elo_rating',
      width: 120,
      sorter: (a: EloRanking, b: EloRanking) => b.elo_rating - a.elo_rating,
      render: (elo: number) => (
        <span style={{ 
          color: elo >= 1600 ? '#52c41a' : elo >= 1500 ? '#1890ff' : '#ff4d4f',
          fontWeight: 'bold',
          fontSize: '16px'
        }}>
          {elo.toFixed(1)}
        </span>
      ),
    },
    {
      title: 'Elo等级',
      dataIndex: 'elo_rating',
      key: 'elo_level',
      width: 100,
      render: (elo: number) => {
        let level = '';
        let color = '';
        if (elo >= 1700) { level = '顶级'; color = 'gold'; }
        else if (elo >= 1600) { level = '强队'; color = 'green'; }
        else if (elo >= 1500) { level = '中等'; color = 'blue'; }
        else if (elo >= 1400) { level = '偏弱'; color = 'orange'; }
        else { level = '弱旅'; color = 'red'; }
        return <Tag color={color}>{level}</Tag>;
      },
    },
    {
      title: '比赛场次',
      dataIndex: 'match_count',
      key: 'match_count',
      width: 100,
      sorter: (a: EloRanking, b: EloRanking) => b.match_count - a.match_count,
    },
    {
      title: '胜率',
      dataIndex: 'win_rate',
      key: 'win_rate',
      width: 100,
      sorter: (a: EloRanking, b: EloRanking) => (b.win_rate || 0) - (a.win_rate || 0),
      render: (rate: number) => (
        <span style={{ 
          color: rate >= 50 ? '#52c41a' : rate >= 35 ? '#faad14' : '#ff4d4f'
        }}>
          {rate?.toFixed(1)}%
        </span>
      ),
    },
    {
      title: '实力指数',
      dataIndex: 'elo_rating',
      key: 'power',
      width: 100,
      render: (elo: number) => {
        const baseElo = 1500;
        const diff = elo - baseElo;
        const power = Math.round(50 + (diff / 10));
        const color = power >= 60 ? '#52c41a' : power >= 40 ? '#faad14' : '#ff4d4f';
        return (
          <Tooltip title={`相比基准Elo ${baseElo} 的实力指数`}>
            <span style={{ color, fontWeight: 'bold' }}>
              {Math.min(100, Math.max(0, power))}
            </span>
          </Tooltip>
        );
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 100,
      render: (_: any, record: EloRanking) => (
        <Button 
          type="link" 
          size="small"
          onClick={() => handleViewDetail(record.team_name)}
        >
          查看详情
        </Button>
      ),
    },
  ];

  return (
    <Table
      dataSource={data.map((d, i) => ({ ...d, key: i }))}
      columns={columns}
      loading={loading}
      pagination={false}
      size="middle"
      rowClassName={(_record: EloRanking, index: number) => index < 3 ? 'top-ranked' : ''}
    />
  );
};

export default EloRankingTable;
