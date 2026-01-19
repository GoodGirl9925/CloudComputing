import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, List, Tag, Button, Space, Typography, Spin,
  message, Statistic, Progress, Empty, Modal, Tabs, Tooltip
} from 'antd'
import {
  CheckOutlined, CloseOutlined, BulbOutlined, SyncOutlined,
  DeleteOutlined, QuestionCircleOutlined, BarChartOutlined
} from '@ant-design/icons'
import { errorBookService, questionService } from '../services/knowledgeService'
import { useErrorBookStore } from '../store/appStore'

const { Title, Text, Paragraph } = Typography

const ErrorBookPage = () => {
  const { kbId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [selectedError, setSelectedError] = useState(null)
  const [analysis, setAnalysis] = useState(null)

  const { errors, setErrors, summary, setSummary, markReviewed, removeError } = useErrorBookStore()

  useEffect(() => {
    loadData()
  }, [kbId])

  const loadData = async () => {
    try {
      const [errorsRes, summaryRes] = await Promise.all([
        errorBookService.list(kbId, { limit: 50 }),
        errorBookService.getSummary(kbId)
      ])
      setErrors(errorsRes.data.errors)
      setSummary(summaryRes.data)
    } catch (error) {
      message.error('Failed to load error book')
    } finally {
      setLoading(false)
    }
  }

  const loadAnalysis = async () => {
    try {
      const response = await errorBookService.getWeaknessAnalysis(kbId)
      setAnalysis(response.data)
    } catch (error) {
      message.error('Failed to load analysis')
    }
  }

  const handleMarkReviewed = async (errorId, mastered = false) => {
    try {
      await errorBookService.markReviewed(errorId, mastered)
      markReviewed(errorId, mastered)
      message.success(mastered ? 'Marked as mastered' : 'Marked as reviewed')
    } catch (error) {
      message.error('Failed to update status')
    }
  }

  const handleDelete = async (errorId) => {
    try {
      await errorBookService.deleteError(errorId)
      removeError(errorId)
      message.success('Error record deleted')
    } catch (error) {
      message.error('Failed to delete')
    }
  }

  const handleGenerateReview = async () => {
    setGenerating(true)
    try {
      const response = await errorBookService.generateReviewQuestions(kbId, 5)
      navigate(`/questions/${kbId}`, {
        state: { questions: response.data.questions }
      })
    } catch (error) {
      message.error('Failed to generate review questions')
    } finally {
      setGenerating(false)
    }
  }

  const getErrorColor = (error) => {
    if (error.mastered) return '#52c41a'
    if (error.reviewed) return '#faad14'
    return '#ff4d4f'
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    )
  }

  return (
    <div>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 24
      }}>
        <Title level={3} style={{ margin: 0 }}>Error Book</Title>
        <Space>
          <Button
            icon={<BarChartOutlined />}
            onClick={loadAnalysis}
          >
            View Analysis
          </Button>
          <Button
            type="primary"
            icon={<SyncOutlined />}
            onClick={handleGenerateReview}
            loading={generating}
          >
            Generate Review
          </Button>
        </Space>
      </div>

      {/* Statistics */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Total Errors"
              value={summary?.total_errors || 0}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Reviewed"
              value={summary?.reviewed_errors || 0}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Mastered"
              value={summary?.mastered_errors || 0}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Progress"
              value={summary?.total_errors
                ? Math.round((summary.mastered_errors / summary.total_errors) * 100)
                : 0}
              suffix="%"
            />
          </Card>
        </Col>
      </Row>

      {/* Weak Points */}
      {summary?.top_weak_points?.length > 0 && (
        <Card title="Top Weak Points" style={{ marginBottom: 24 }}>
          <Space wrap>
            {summary.top_weak_points.map((wp, index) => (
              <Tag
                key={index}
                color="red"
                style={{ padding: '4px 12px', fontSize: 14 }}
              >
                {wp.name}: {wp.error_count} errors
              </Tag>
            ))}
          </Space>
        </Card>
      )}

      {/* Error List */}
      {errors.length === 0 ? (
        <Card>
          <Empty description="No errors recorded yet. Great job!" />
        </Card>
      ) : (
        <List
          itemLayout="vertical"
          dataSource={errors}
          renderItem={(error) => (
            <Card
              className={`error-item ${error.reviewed ? 'reviewed' : ''} ${error.mastered ? 'mastered' : ''}`}
              style={{
                marginBottom: 16,
                borderLeft: `4px solid ${getErrorColor(error)}`
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <Space>
                  <Tag color="blue">{error.question_type}</Tag>
                  <Tag>{error.difficulty}</Tag>
                  {error.mastered && <Tag color="green">Mastered</Tag>}
                  {error.reviewed && !error.mastered && <Tag color="orange">Reviewed</Tag>}
                </Space>
                <Text type="secondary">
                  Review count: {error.review_count || 0}
                </Text>
              </div>

              <Title level={5} style={{ marginTop: 16 }}>
                {error.question_content}
              </Title>

              <Row gutter={16} style={{ marginTop: 16 }}>
                <Col span={12}>
                  <Card size="small" title="Your Answer" style={{ backgroundColor: '#fff2f0' }}>
                    <Text>{error.user_answer}</Text>
                  </Card>
                </Col>
                <Col span={12}>
                  <Card size="small" title="Correct Answer" style={{ backgroundColor: '#f6ffed' }}>
                    <Text>{error.correct_answer}</Text>
                  </Card>
                </Col>
              </Row>

              {error.explanation && (
                <Card size="small" title="Explanation" style={{ marginTop: 16 }}>
                  <Paragraph>{error.explanation}</Paragraph>
                </Card>
              )}

              <Space style={{ marginTop: 16 }}>
                {!error.mastered && (
                  <>
                    <Button
                      icon={<CheckOutlined />}
                      onClick={() => handleMarkReviewed(error.id, false)}
                    >
                      Mark Reviewed
                    </Button>
                    <Button
                      type="primary"
                      icon={<CheckOutlined />}
                      onClick={() => handleMarkReviewed(error.id, true)}
                    >
                      Mark Mastered
                    </Button>
                  </>
                )}
                <Button
                  icon={<BulbOutlined />}
                  onClick={() => setSelectedError(error)}
                >
                  Detailed Analysis
                </Button>
                <Button
                  danger
                  icon={<DeleteOutlined />}
                  onClick={() => handleDelete(error.id)}
                />
              </Space>
            </Card>
          )}
        />
      )}

      {/* Analysis Modal */}
      <Modal
        title="Weakness Analysis"
        open={!!analysis}
        onCancel={() => setAnalysis(null)}
        footer={null}
        width={700}
      >
        {analysis && (
          <div>
            <Title level={5}>Priority Review Topics</Title>
            <Space wrap style={{ marginBottom: 16 }}>
              {analysis.improvement_plan?.priority_topics?.map((topic, i) => (
                <Tag key={i} color="red">{topic}</Tag>
              ))}
            </Space>

            <Title level={5}>Error Trend (Last 7 Days)</Title>
            {analysis.error_trend?.length > 0 ? (
              <div style={{ height: 100, display: 'flex', alignItems: 'flex-end', gap: 8 }}>
                {analysis.error_trend.map((day, i) => (
                  <Tooltip key={i} title={`${day.date}: ${day.count} errors`}>
                    <div
                      style={{
                        width: 30,
                        height: `${(day.count / Math.max(...analysis.error_trend.map(d => d.count))) * 100}%`,
                        backgroundColor: '#ff4d4f',
                        borderRadius: 4,
                        minHeight: 10
                      }}
                    />
                  </Tooltip>
                ))}
              </div>
            ) : (
              <Text type="secondary">No data available</Text>
            )}

            <div style={{ marginTop: 24 }}>
              <Title level={5}>Improvement Plan</Title>
              <Text>Recommended Questions: {analysis.improvement_plan?.recommended_questions || 0}</Text>
              <br />
              <Text>Estimated Time: {analysis.improvement_plan?.estimated_time_minutes || 0} minutes</Text>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default ErrorBookPage
