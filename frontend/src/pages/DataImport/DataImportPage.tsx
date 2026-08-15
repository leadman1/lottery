import React, { useState, useEffect } from 'react';
import { Card, Upload, Button, Table, Select, Input, message, Steps, Alert, Tag, Divider, Form } from 'antd';
import { UploadOutlined, PlayCircleOutlined, DeleteOutlined, CheckCircleOutlined } from '@ant-design/icons';
import axios from 'axios';
import type { UploadProps } from 'antd';

const { Option } = Select;
const { TextArea } = Input;

interface ColumnMapping {
  excel_column: string;
  db_field: string;
}

interface PreviewData {
  headers: string[];
  preview: Record<string, any>[];
  total_rows: number;
  detected_mappings: Record<string, string>;
}

const DataImportPage: React.FC = () => {
  const [step, setStep] = useState(0);
  const [file, setFile] = useState<File | null>(null);
  const [previewData, setPreviewData] = useState<PreviewData | null>(null);
  const [leagueCode, setLeagueCode] = useState('K1');
  const [leagueName, setLeagueName] = useState('韩K联');
  
  // 列映射状态 {标准字段: Excel列名}
  const [mappings, setMappings] = useState<Record<string, string>>({});
  
  // 导入状态
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<any>(null);
  const [calculating, setCalculating] = useState(false);
  
  // 联赛状态
  const [leagueStatus, setLeagueStatus] = useState<any>(null);
  
  // 标准字段列表
  const standardFields = [
    { key: '赛季', field: 'season', required: true },
    { key: '轮次', field: 'round_number', required: true },
    { key: '比赛日期', field: 'match_date', required: true },
    { key: '开赛时间', field: 'start_time', required: false },
    { key: '主队', field: 'home_team', required: true },
    { key: '客队', field: 'away_team', required: true },
    { key: '全场比分', field: 'full_score', required: false },
    { key: '半场比分', field: 'half_score', required: false },
    { key: '澳初_盘口', field: 'ah_initial_handicap', required: false },
    { key: '澳初_上盘水', field: 'ah_initial_home_odds', required: false },
    { key: '澳初_下盘水', field: 'ah_initial_away_odds', required: false },
    { key: '澳终_盘口', field: 'ah_final_handicap', required: false },
    { key: '澳终_上盘水', field: 'ah_final_home_odds', required: false },
    { key: '澳终_下盘水', field: 'ah_final_away_odds', required: false },
    { key: '欧赔_公司', field: 'euro_company', required: false },
    { key: '欧初_胜', field: 'euro_initial_home', required: false },
    { key: '欧初_平', field: 'euro_initial_draw', required: false },
    { key: '欧初_负', field: 'euro_initial_away', required: false },
    { key: '欧终_胜', field: 'euro_final_home', required: false },
    { key: '欧终_平', field: 'euro_final_draw', required: false },
    { key: '欧终_负', field: 'euro_final_away', required: false },
  ];

  // 上传props
  const uploadProps: UploadProps = {
    name: 'file',
    accept: '.xlsx,.xls',
    showUploadList: false,
    beforeUpload: async (file) => {
      setFile(file);
      
      // 解析Excel
      const formData = new FormData();
      formData.append('file', file);
      
      try {
        const res = await axios.post('/api/import/parse', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        
        if (res.data.code === 0) {
          setPreviewData(res.data.data);
          
          // 自动检测映射: detected_mappings格式是 {Excel列名: 数据库字段名}
          // 需要反向存储为 {标准字段: Excel列名}
          const detected = res.data.data.detected_mappings || {};
          const reverseMapping: Record<string, string> = {};
          Object.entries(detected).forEach(([excelCol, dbField]) => {
            // 找到对应的标准字段key
            const stdField = standardFields.find(f => f.key === excelCol);
            if (stdField) {
              reverseMapping[stdField.key] = excelCol;
            }
          });
          setMappings(reverseMapping);
          
          setStep(1);
          message.success(`成功解析Excel，共${res.data.data.total_rows}行数据`);
        }
      } catch (err: any) {
        message.error('解析Excel失败: ' + (err.message || '未知错误'));
      }
      
      return false;
    },
  };

  // 执行导入
  const handleImport = async () => {
    if (!file) {
      message.error('请先上传文件');
      return;
    }
    
    setImporting(true);
    
    const formData = new FormData();
    // 构建列名映射 {标准字段: Excel列名}
    const columnMapping: Record<string, string> = {};
    standardFields.forEach(field => {
      columnMapping[field.key] = mappings[field.key] || field.key;
    });
    
    formData.append('file', file);
    formData.append('league_code', leagueCode);
    formData.append('league_name', leagueName);
    formData.append('season_field', columnMapping['赛季']);
    formData.append('round_field', columnMapping['轮次']);
    formData.append('date_field', columnMapping['比赛日期']);
    formData.append('home_field', columnMapping['主队']);
    formData.append('away_field', columnMapping['客队']);
    formData.append('score_field', columnMapping['全场比分'] || '');
    formData.append('half_score_field', columnMapping['半场比分'] || '');
    formData.append('ah_initial_hc', columnMapping['澳初_盘口'] || '');
    formData.append('ah_initial_home', columnMapping['澳初_上盘水'] || '');
    formData.append('ah_initial_away', columnMapping['澳初_下盘水'] || '');
    formData.append('ah_final_hc', columnMapping['澳终_盘口'] || '');
    formData.append('ah_final_home', columnMapping['澳终_上盘水'] || '');
    formData.append('ah_final_away', columnMapping['澳终_下盘水'] || '');
    formData.append('euro_company', columnMapping['欧赔_公司'] || '');
    formData.append('euro_initial_home', columnMapping['欧初_胜'] || '');
    formData.append('euro_initial_draw', columnMapping['欧初_平'] || '');
    formData.append('euro_initial_away', columnMapping['欧初_负'] || '');
    formData.append('euro_final_home', columnMapping['欧终_胜'] || '');
    formData.append('euro_final_draw', columnMapping['欧终_平'] || '');
    formData.append('euro_final_away', columnMapping['欧终_负'] || '');
    
    try {
      const res = await axios.post('/api/import/execute', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      if (res.data.code === 0) {
        setImportResult(res.data.data);
        setStep(2);
        message.success(`成功导入${res.data.data.imported}条数据`);
      }
    } catch (err: any) {
      message.error('导入失败: ' + (err.response?.data?.detail || err.message));
    } finally {
      setImporting(false);
    }
  };

  // 计算ELO
  const handleCalculateElo = async () => {
    setCalculating(true);
    
    try {
      const res = await axios.post(`/api/import/calculate_elo/${leagueCode}`);
      
      if (res.data.code === 0) {
        message.success(`ELO计算完成，共处理${res.data.data.matches_processed}场比赛`);
        
        // 获取联赛状态
        const statusRes = await axios.get(`/api/import/status/${leagueCode}`);
        if (statusRes.data.code === 0) {
          setLeagueStatus(statusRes.data.data);
        }
      }
    } catch (err: any) {
      message.error('ELO计算失败: ' + (err.response?.data?.detail || err.message));
    } finally {
      setCalculating(false);
    }
  };

  // 清空数据
  const handleClear = async () => {
    try {
      const res = await axios.post(`/api/import/clear/${leagueCode}`);
      
      if (res.data.code === 0) {
        setStep(0);
        setFile(null);
        setPreviewData(null);
        setImportResult(null);
        setLeagueStatus(null);
        message.success('数据已清空');
      }
    } catch (err: any) {
      message.error('清空失败: ' + (err.response?.data?.detail || err.message));
    }
  };

  // 加载联赛状态
  useEffect(() => {
    const loadStatus = async () => {
      try {
        const res = await axios.get(`/api/import/status/${leagueCode}`);
        if (res.data.code === 0) {
          setLeagueStatus(res.data.data);
        }
      } catch (err) {
        // 联赛可能不存在
      }
    };
    loadStatus();
  }, [leagueCode]);

  return (
    <div style={{ padding: 24 }}>
      <Card title="联赛数据导入工具" style={{ maxWidth: 1200, margin: '0 auto' }}>
        <Steps current={step} items={[
          { title: '上传文件', description: '选择Excel文件' },
          { title: '配置映射', description: '设置列对应关系' },
          { title: '导入完成', description: '查看导入结果' },
        ]} />
        
        <Divider />
        
        {/* 联赛配置 */}
        <Form layout="inline" style={{ marginBottom: 16 }}>
          <Form.Item label="联赛代码">
            <Input 
              value={leagueCode} 
              onChange={e => setLeagueCode(e.target.value.toUpperCase())}
              style={{ width: 120 }}
              placeholder="如 K1, EPL"
            />
          </Form.Item>
          <Form.Item label="联赛名称">
            <Input 
              value={leagueName} 
              onChange={e => setLeagueName(e.target.value)}
              style={{ width: 200 }}
              placeholder="如 韩K联、英超"
            />
          </Form.Item>
        </Form>
        
        {leagueStatus && leagueStatus.match_count > 0 && (
          <Alert 
            message={`当前联赛已有 ${leagueStatus.match_count} 条比赛记录，`}
            description={
              <span>
                赛季: {leagueStatus.seasons?.join(', ')}，球队: {leagueStatus.team_count}支
              </span>
            }
            type="info" 
            showIcon 
            style={{ marginBottom: 16 }}
            action={
              <Button danger size="small" icon={<DeleteOutlined />} onClick={handleClear}>
                清空数据
              </Button>
            }
          />
        )}
        
        {/* 步骤1: 上传文件 */}
        {step === 0 && (
          <div style={{ textAlign: 'center', padding: 40 }}>
            <Upload {...uploadProps}>
              <Button type="primary" size="large" icon={<UploadOutlined />}>
                选择Excel文件
              </Button>
            </Upload>
            <div style={{ marginTop: 16, color: '#888' }}>
              支持 .xlsx 和 .xls 格式
            </div>
          </div>
        )}
        
        {/* 步骤2: 配置映射 */}
        {step === 1 && previewData && (
          <div>
            <Alert 
              message={`文件包含 ${previewData.total_rows} 行数据`}
              type="success" 
              showIcon 
              style={{ marginBottom: 16 }}
            />
            
            <Card title="列映射配置" size="small" style={{ marginBottom: 16 }}>
              <Form layout="vertical">
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                  {standardFields.map(field => (
                    <Form.Item 
                      key={field.key}
                      label={
                        <span>
                          {field.key}
                          {field.required && <Tag color="red" style={{ marginLeft: 4 }}>必填</Tag>}
                        </span>
                      }
                    >
                      <Select
                        value={mappings[field.key]}
                        onChange={val => setMappings(prev => ({ ...prev, [field.key]: val }))}
                        allowClear
                        placeholder={`选择对应列`}
                      >
                        {previewData.headers.map(h => (
                          <Option key={h} value={h}>{h}</Option>
                        ))}
                      </Select>
                    </Form.Item>
                  ))}
                </div>
              </Form>
            </Card>
            
            <Card title="数据预览（前5行）" size="small">
              <Table
                size="small"
                pagination={false}
                scroll={{ x: 'max-content' }}
                columns={
                  previewData.headers.slice(0, 10).map(h => ({
                    title: h,
                    dataIndex: h,
                    key: h,
                    width: 120,
                  }))
                }
                dataSource={previewData.preview.map((row, i) => ({ ...row, key: i }))}
              />
            </Card>
            
            <div style={{ marginTop: 16, textAlign: 'center' }}>
              <Button onClick={() => { setStep(0); setFile(null); setPreviewData(null); }}>
                重新上传
              </Button>
              <Button 
                type="primary" 
                icon={<PlayCircleOutlined />}
                loading={importing}
                onClick={handleImport}
                style={{ marginLeft: 8 }}
              >
                开始导入
              </Button>
            </div>
          </div>
        )}
        
        {/* 步骤3: 导入完成 */}
        {step === 2 && importResult && (
          <div>
            <Alert 
              message="导入完成"
              description={
                <div>
                  <p>成功导入 <strong>{importResult.imported}</strong> 条数据</p>
                  {importResult.errors?.length > 0 && (
                    <p style={{ color: '#faad14' }}>
                      有 {importResult.total_errors} 个错误（已显示前10个）:
                    </p>
                  )}
                  {importResult.errors?.slice(0, 5).map((err: string, i: number) => (
                    <div key={i} style={{ fontSize: 12, color: '#888' }}>{err}</div>
                  ))}
                </div>
              }
              type={importResult.imported > 0 ? 'success' : 'warning'}
              showIcon 
              icon={<CheckCircleOutlined />}
              style={{ marginBottom: 16 }}
            />
            
            <Card title="后续操作">
              <Button 
                type="primary" 
                icon={<PlayCircleOutlined />}
                loading={calculating}
                onClick={handleCalculateElo}
              >
                计算ELO和积分榜
              </Button>
              <span style={{ marginLeft: 16, color: '#888' }}>
                根据导入的比分数据计算各球队的ELO评分和赛季积分榜
              </span>
            </Card>
            
            {leagueStatus && (
              <Card title="当前联赛数据" style={{ marginTop: 16 }}>
                <p>比赛数量: <strong>{leagueStatus.match_count}</strong></p>
                <p>赛季: <strong>{leagueStatus.seasons?.join(', ')}</strong></p>
                <p>球队数量: <strong>{leagueStatus.team_count}</strong></p>
                <div style={{ marginTop: 8 }}>
                  球队列表:
                  <div style={{ marginTop: 4 }}>
                    {leagueStatus.teams?.map((t: string) => (
                      <Tag key={t}>{t}</Tag>
                    ))}
                  </div>
                </div>
              </Card>
            )}
            
            <div style={{ marginTop: 16, textAlign: 'center' }}>
              <Button onClick={() => setStep(1)}>
                返回修改映射
              </Button>
              <Button onClick={handleClear} danger style={{ marginLeft: 8 }}>
                清空数据
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
};

export default DataImportPage;
