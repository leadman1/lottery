/**
 * Elo趋势图表组件
 */
import React, { useEffect, useState } from 'react';
import ReactECharts from 'echarts-for-react';
import { Card, Empty, Checkbox, Space, Select, Spin } from 'antd';
import { getSeasonEloRounds, SeasonEloData } from '@/api/leagueData';

interface Props {
  leagueCode: string;
  teams?: string[];
  season?: string;
}

const EloTrendChart: React.FC<Props> = ({ leagueCode, teams = [], season = '2024' }) => {
  const [loading, setLoading] = useState(false);
  const [seasonData, setSeasonData] = useState<SeasonEloData | null>(null);
  const [selectedTeams, setSelectedTeams] = useState<string[]>([]);
  
  useEffect(() => {
    if (leagueCode && season) {
      loadSeasonEloData();
    }
  }, [leagueCode, season]);
  
  useEffect(() => {
    setSelectedTeams(teams.slice(0, 3));
  }, [teams]);
  
  const loadSeasonEloData = async () => {
    setLoading(true);
    try {
      const res = await getSeasonEloRounds(leagueCode, season);
      if (res.data?.data) {
        setSeasonData(res.data.data);
      }
    } catch (error) {
      console.error('加载赛季Elo数据失败:', error);
    } finally {
      setLoading(false);
    }
  };
  
  // 生成图表配置
  const getOption = () => {
    if (!seasonData) return {};
    
    const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de'];
    
    // 获取所有球队名称
    const allTeams = seasonData.rounds[0]?.teams.map(t => t.team_name) || [];
    const teamsToShow = selectedTeams.length > 0 ? selectedTeams : allTeams.slice(0, 5);
    
    const series = teamsToShow.map((team, index) => {
      // 获取该球队每轮的Elo
      const data = seasonData.rounds.map(round => {
        const teamData = round.teams.find(t => t.team_name === team);
        return [round.round_number, teamData?.elo || 0];
      });
      
      return {
        name: team,
        type: 'line' as const,
        smooth: true,
        lineStyle: {
          width: 2,
          color: colors[index % colors.length],
        },
        symbol: 'circle' as const,
        symbolSize: 6,
        itemStyle: {
          color: colors[index % colors.length],
        },
        data,
        emphasis: {
          focus: 'series' as const,
        },
      };
    });
    
    return {
      title: {
        text: `${season}赛季 Elo变化趋势（${seasonData.total_rounds}轮）`,
        left: 'center',
      },
      tooltip: {
        trigger: 'axis' as const,
        formatter: (params: any[]) => {
          const roundNum = params[0]?.axisValue;
          const round = seasonData.rounds.find(r => r.round_number === roundNum);
          let result = `第${roundNum}轮 (${round?.match_date || ''})<br/>`;
          params.forEach((p: any) => {
            result += `${p.marker} ${p.seriesName}: <strong>${p.value[1]?.toFixed(1)}</strong><br/>`;
          });
          return result;
        },
      },
      legend: {
        data: teamsToShow,
        top: 30,
        type: 'scroll' as const,
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        top: 80,
        containLabel: true,
      },
      xAxis: {
        type: 'value' as const,
        name: '轮次',
        boundaryGap: false,
        axisLabel: {
          formatter: '第{value}轮',
        },
        min: 1,
        max: seasonData.total_rounds,
      },
      yAxis: {
        type: 'value' as const,
        name: 'Elo评分',
        min: 1300,
        max: 1700,
      },
      dataZoom: [
        {
          type: 'inside' as const,
          start: 0,
          end: 100,
        },
        {
          type: 'slider' as const,
          start: 0,
          end: 100,
        },
      ],
      series,
    };
  };
  
  if (!seasonData) {
    return (
      <Card>
        <Spin spinning={loading}>
          <Empty description="加载中..." />
        </Spin>
      </Card>
    );
  }
  
  return (
    <Card>
      {/* 球队选择 */}
      <div style={{ marginBottom: 16 }}>
        <span style={{ marginRight: 8 }}>选择对比球队（最多5支）:</span>
        <Checkbox.Group 
          value={selectedTeams}
          onChange={(values) => setSelectedTeams(values as string[])}
        >
          <Space wrap>
            {teams.map(team => (
              <Checkbox key={team} value={team} disabled={!selectedTeams.includes(team) && selectedTeams.length >= 5}>
                {team}
              </Checkbox>
            ))}
          </Space>
        </Checkbox.Group>
      </div>
      
      {/* 图表 */}
      {selectedTeams.length > 0 ? (
        <ReactECharts
          option={getOption()}
          style={{ height: 400 }}
          opts={{ renderer: 'canvas' }}
        />
      ) : (
        <Empty description="请选择至少一支球队" />
      )}
    </Card>
  );
};

export default EloTrendChart;
