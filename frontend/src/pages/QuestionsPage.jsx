import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Button, Form, Select, InputNumber, Switch, Space,
  Typography, message, Spin, List, Tag, Radio, Input, Divider, Result
} from 'antd'
import {
  PlayCircleOutlined, CheckOutlined, CloseOutlined,
  BulbOutlined, ArrowRightOutlined
} from '@ant-design/icons'
import { questionService, gradingService, chatService } from '../services/knowledgeService'
import { useQuestionStore } from '../store/appStore'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input

const QuestionsPage = () => {
  const { kbId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [currentIndex, setCurrentIndex] = useState(0)
  const [showResult, setShowResult] = useState(false)
  const [form] = Form.useForm()

  const {
    questions, setQuestions, answers, setAnswer,
    gradingResults, addGradingResult, clearAnswers
  } = useQuestionStore()

  useEffect(() => {
    clearAnswers()
    setQuestions([])
  }, [kbId])

  const handleGenerate = async (values) => {
    setGenerating(true)
    try {
      const response = await questionService.generate({
        knowledge_base_id: kbId,
        count: values.count,
        question_types: values.types,
        difficulty: values.difficulty,
        focus_on_weak_points: values.focusWeakPoints
      })

      setQuestions(response.data.questions)
      setCurrentIndex(0)
      setShowResult(false)
      clearAnswers()
      message.success(`Generated ${response.data.count} questions`)
    } catch (error) {
      message.error(error.response?.data?.detail || 'Failed to generate questions')
    } finally {
      setGenerating(false)
    }
  }

  const handleSubmitAnswer = async () => {
    const question = questions[currentIndex]
    const answer = answers[question.id]

    if (!answer) {
      message.warning('Please provide an answer')
      return
    }

    setSubmitting(true)
    try {
      const response = await gradingService.submit({
        question_id: question.id,
        user_answer: answer
      })

      addGradingResult(response.data)
      setShowResult(true)
    } catch (error) {
      message.error('Failed to submit answer')
    } finally {
      setSubmitting(false)
    }
  }

  const handleNext = () => {
    if (currentIndex < questions.length - 1) {
      setCurrentIndex(currentIndex + 1)
      setShowResult(false)
    }
  }

  const handleAnalyze = async () => {
    const question = questions[currentIndex]
    const result = gradingResults.find(r => r.question_id === question.id)

    if (!result) return

    try {
      const response = await chatService.analyzeAnswer({
        knowledge_base_id: kbId,
        question_content: question.content,
        user_answer: result.user_answer,
        correct_answer: result.correct_answer,
        grading_result: result
      })

      navigate(`/chat/${kbId}`, {
        state: { conversationId: response.data.conversation_id }
      })
    } catch (error) {
      message.error('Failed to analyze answer')
    }
  }

  const currentQuestion = questions[currentIndex]
  const currentResult = currentQuestion
    ? gradingResults.find(r => r.question_id === currentQuestion.id)
    : null

  const renderQuestion = () => {
    if (!currentQuestion) return null

    const { question_type, content, options } = currentQuestion

    return (
      <Card>
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          <div>
            <Tag color="blue">{question_type}</Tag>
            <Tag>{currentQuestion.difficulty}</Tag>
            <Text type="secondary" style={{ float: 'right' }}>
              {currentIndex + 1} / {questions.length}
            </Text>
          </div>

          <Title level={4}>{content}</Title>

          {question_type === 'single_choice' && options && (
            <Radio.Group
              value={answers[currentQuestion.id]}
              onChange={(e) => setAnswer(currentQuestion.id, e.target.value)}
              disabled={showResult}
              style={{ width: '100%' }}
            >
              <Space direction="vertical" style={{ width: '100%' }}>
                {options.map((opt) => (
                  <Radio
                    key={opt.key}
                    value={opt.key}
                    style={{
                      display: 'block',
                      padding: '12px',
                      border: '1px solid #d9d9d9',
                      borderRadius: 8,
                      marginBottom: 8,
                      backgroundColor: showResult && opt.is_correct ? '#f6ffed' :
                        showResult && answers[currentQuestion.id] === opt.key && !opt.is_correct ? '#fff2f0' : 'white'
                    }}
                  >
                    <Text strong>{opt.key}. </Text>
                    {opt.content}
                    {showResult && opt.is_correct && (
                      <CheckOutlined style={{ color: '#52c41a', marginLeft: 8 }} />
                    )}
                  </Radio>
                ))}
              </Space>
            </Radio.Group>
          )}

          {question_type === 'multiple_choice' && options && (
            <Space direction="vertical" style={{ width: '100%' }}>
              {options.map((opt) => (
                <div
                  key={opt.key}
                  style={{
                    padding: '12px',
                    border: '1px solid #d9d9d9',
                    borderRadius: 8,
                    cursor: showResult ? 'default' : 'pointer',
                    backgroundColor: showResult && opt.is_correct ? '#f6ffed' : 'white'
                  }}
                  onClick={() => {
                    if (showResult) return
                    const current = answers[currentQuestion.id] || ''
                    const keys = current.split(',').filter(Boolean)
                    const idx = keys.indexOf(opt.key)
                    if (idx > -1) {
                      keys.splice(idx, 1)
                    } else {
                      keys.push(opt.key)
                    }
                    setAnswer(currentQuestion.id, keys.sort().join(','))
                  }}
                >
                  <Text strong>{opt.key}. </Text>
                  {opt.content}
                </div>
              ))}
            </Space>
          )}

          {question_type === 'short_answer' && (
            <TextArea
              rows={4}
              value={answers[currentQuestion.id] || ''}
              onChange={(e) => setAnswer(currentQuestion.id, e.target.value)}
              placeholder="Enter your answer..."
              disabled={showResult}
            />
          )}

          <Divider />

          {!showResult ? (
            <Button
              type="primary"
              icon={<CheckOutlined />}
              onClick={handleSubmitAnswer}
              loading={submitting}
            >
              Submit Answer
            </Button>
          ) : (
            <Space direction="vertical" style={{ width: '100%' }}>
              <Result
                status={currentResult?.is_correct ? 'success' : 'error'}
                title={currentResult?.is_correct ? 'Correct!' : 'Incorrect'}
                subTitle={`Score: ${currentResult?.score || 0}`}
              />

              <Card size="small" title="Explanation">
                <Paragraph>{currentResult?.explanation || currentQuestion.explanation}</Paragraph>
              </Card>

              {currentResult?.improvement_suggestions?.length > 0 && (
                <Card size="small" title="Suggestions">
                  <ul>
                    {currentResult.improvement_suggestions.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </Card>
              )}

              <Space>
                <Button
                  icon={<BulbOutlined />}
                  onClick={handleAnalyze}
                >
                  Detailed Analysis
                </Button>
                {currentIndex < questions.length - 1 && (
                  <Button
                    type="primary"
                    icon={<ArrowRightOutlined />}
                    onClick={handleNext}
                  >
                    Next Question
                  </Button>
                )}
              </Space>
            </Space>
          )}
        </Space>
      </Card>
    )
  }

  return (
    <div>
      <Title level={3}>Practice Questions</Title>

      {questions.length === 0 ? (
        <Card>
          <Title level={4}>Generate Questions</Title>
          <Form
            form={form}
            layout="vertical"
            onFinish={handleGenerate}
            initialValues={{
              count: 5,
              types: ['single_choice', 'short_answer'],
              difficulty: 'medium',
              focusWeakPoints: true
            }}
          >
            <Form.Item name="count" label="Number of Questions">
              <InputNumber min={1} max={20} style={{ width: '100%' }} />
            </Form.Item>

            <Form.Item name="types" label="Question Types">
              <Select mode="multiple">
                <Select.Option value="single_choice">Single Choice</Select.Option>
                <Select.Option value="multiple_choice">Multiple Choice</Select.Option>
                <Select.Option value="short_answer">Short Answer</Select.Option>
              </Select>
            </Form.Item>

            <Form.Item name="difficulty" label="Difficulty">
              <Select>
                <Select.Option value="easy">Easy</Select.Option>
                <Select.Option value="medium">Medium</Select.Option>
                <Select.Option value="hard">Hard</Select.Option>
              </Select>
            </Form.Item>

            <Form.Item name="focusWeakPoints" valuePropName="checked">
              <Switch /> Focus on Weak Points
            </Form.Item>

            <Button
              type="primary"
              htmlType="submit"
              icon={<PlayCircleOutlined />}
              loading={generating}
            >
              Generate Questions
            </Button>
          </Form>
        </Card>
      ) : (
        renderQuestion()
      )}
    </div>
  )
}

export default QuestionsPage
