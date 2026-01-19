import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Button, Form, Select, InputNumber, Input, Space,
  Typography, message, Spin, Steps, Progress, Result, Tag, Divider
} from 'antd'
import {
  PlayCircleOutlined, CheckOutlined, ClockCircleOutlined
} from '@ant-design/icons'
import { questionService, gradingService } from '../services/knowledgeService'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input

const QuizPage = () => {
  const { kbId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [quiz, setQuiz] = useState(null)
  const [currentIndex, setCurrentIndex] = useState(0)
  const [answers, setAnswers] = useState({})
  const [timeSpent, setTimeSpent] = useState(0)
  const [quizResult, setQuizResult] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [form] = Form.useForm()

  useEffect(() => {
    let timer
    if (quiz && !quizResult) {
      timer = setInterval(() => {
        setTimeSpent(prev => prev + 1)
      }, 1000)
    }
    return () => clearInterval(timer)
  }, [quiz, quizResult])

  const handleCreateQuiz = async (values) => {
    setLoading(true)
    try {
      const response = await questionService.createQuiz({
        knowledge_base_id: kbId,
        title: values.title,
        count: values.count,
        difficulty: values.difficulty,
        question_types: values.types
      })

      setQuiz(response.data)
      setCurrentIndex(0)
      setAnswers({})
      setTimeSpent(0)
      setQuizResult(null)
    } catch (error) {
      message.error(error.response?.data?.detail || 'Failed to create quiz')
    } finally {
      setLoading(false)
    }
  }

  const setAnswer = (questionId, answer) => {
    setAnswers(prev => ({ ...prev, [questionId]: answer }))
  }

  const handleSubmitQuiz = async () => {
    const answerList = quiz.questions.map(q => ({
      question_id: q.id,
      user_answer: answers[q.id] || '',
      time_spent: Math.floor(timeSpent / quiz.questions.length)
    }))

    setSubmitting(true)
    try {
      const response = await gradingService.submitQuiz(quiz.quiz_id, answerList)
      setQuizResult(response.data)
    } catch (error) {
      message.error('Failed to submit quiz')
    } finally {
      setSubmitting(false)
    }
  }

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  const renderQuizForm = () => (
    <Card>
      <Title level={4}>Create New Quiz</Title>
      <Form
        form={form}
        layout="vertical"
        onFinish={handleCreateQuiz}
        initialValues={{
          title: 'Practice Quiz',
          count: 10,
          difficulty: 'medium',
          types: ['single_choice', 'short_answer']
        }}
      >
        <Form.Item
          name="title"
          label="Quiz Title"
          rules={[{ required: true }]}
        >
          <Input placeholder="Enter quiz title" />
        </Form.Item>

        <Form.Item name="count" label="Number of Questions">
          <InputNumber min={5} max={30} style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="difficulty" label="Difficulty">
          <Select>
            <Select.Option value="easy">Easy</Select.Option>
            <Select.Option value="medium">Medium</Select.Option>
            <Select.Option value="hard">Hard</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item name="types" label="Question Types">
          <Select mode="multiple">
            <Select.Option value="single_choice">Single Choice</Select.Option>
            <Select.Option value="multiple_choice">Multiple Choice</Select.Option>
            <Select.Option value="short_answer">Short Answer</Select.Option>
          </Select>
        </Form.Item>

        <Button
          type="primary"
          htmlType="submit"
          icon={<PlayCircleOutlined />}
          loading={loading}
          size="large"
        >
          Start Quiz
        </Button>
      </Form>
    </Card>
  )

  const renderQuizResult = () => (
    <Card>
      <Result
        status={quizResult.summary.passed ? 'success' : 'warning'}
        title={quizResult.summary.passed ? 'Quiz Passed!' : 'Quiz Completed'}
        subTitle={
          <Space direction="vertical">
            <Text>Score: {quizResult.summary.average_score.toFixed(1)}%</Text>
            <Text>
              Correct: {quizResult.summary.correct_answers}/{quizResult.summary.total_questions}
            </Text>
            <Text>Time: {formatTime(timeSpent)}</Text>
          </Space>
        }
        extra={[
          <Button
            key="review"
            type="primary"
            onClick={() => navigate(`/errorbook/${kbId}`)}
          >
            Review Mistakes
          </Button>,
          <Button key="new" onClick={() => setQuiz(null)}>
            New Quiz
          </Button>
        ]}
      />

      <Divider>Question Results</Divider>

      {quizResult.results.map((result, index) => (
        <Card
          key={index}
          size="small"
          style={{ marginBottom: 16 }}
          title={
            <Space>
              <span>Question {index + 1}</span>
              {result.is_correct ? (
                <Tag color="green">Correct</Tag>
              ) : (
                <Tag color="red">Incorrect</Tag>
              )}
            </Space>
          }
        >
          <Paragraph>{quiz.questions[index]?.content}</Paragraph>
          <Text type="secondary">Your answer: {result.user_answer}</Text>
          {!result.is_correct && (
            <div style={{ marginTop: 8 }}>
              <Text type="success">Correct answer: {result.correct_answer}</Text>
            </div>
          )}
        </Card>
      ))}
    </Card>
  )

  const renderQuizQuestion = () => {
    const question = quiz.questions[currentIndex]

    return (
      <Card>
        {/* Header with timer and progress */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 24
        }}>
          <Title level={4} style={{ margin: 0 }}>{quiz.title}</Title>
          <Space>
            <Tag icon={<ClockCircleOutlined />}>{formatTime(timeSpent)}</Tag>
            <Text>{currentIndex + 1}/{quiz.questions.length}</Text>
          </Space>
        </div>

        <Progress
          percent={((currentIndex + 1) / quiz.questions.length) * 100}
          showInfo={false}
          style={{ marginBottom: 24 }}
        />

        {/* Question */}
        <div style={{ marginBottom: 24 }}>
          <Tag color="blue">{question.question_type}</Tag>
          <Tag>{question.difficulty}</Tag>
        </div>

        <Title level={4}>{question.content}</Title>

        {/* Answer options based on question type */}
        {question.question_type === 'single_choice' && question.options && (
          <Space direction="vertical" style={{ width: '100%', marginTop: 16 }}>
            {question.options.map(opt => (
              <div
                key={opt.key}
                onClick={() => setAnswer(question.id, opt.key)}
                style={{
                  padding: 16,
                  border: answers[question.id] === opt.key
                    ? '2px solid #1890ff'
                    : '1px solid #d9d9d9',
                  borderRadius: 8,
                  cursor: 'pointer',
                  backgroundColor: answers[question.id] === opt.key ? '#e6f7ff' : 'white'
                }}
              >
                <Text strong>{opt.key}. </Text>{opt.content}
              </div>
            ))}
          </Space>
        )}

        {question.question_type === 'short_answer' && (
          <TextArea
            rows={4}
            value={answers[question.id] || ''}
            onChange={e => setAnswer(question.id, e.target.value)}
            placeholder="Enter your answer..."
            style={{ marginTop: 16 }}
          />
        )}

        <Divider />

        {/* Navigation */}
        <Space>
          <Button
            disabled={currentIndex === 0}
            onClick={() => setCurrentIndex(currentIndex - 1)}
          >
            Previous
          </Button>

          {currentIndex < quiz.questions.length - 1 ? (
            <Button
              type="primary"
              onClick={() => setCurrentIndex(currentIndex + 1)}
            >
              Next
            </Button>
          ) : (
            <Button
              type="primary"
              icon={<CheckOutlined />}
              onClick={handleSubmitQuiz}
              loading={submitting}
            >
              Submit Quiz
            </Button>
          )}
        </Space>
      </Card>
    )
  }

  return (
    <div>
      <Title level={3}>Quiz Mode</Title>

      {!quiz && renderQuizForm()}
      {quiz && !quizResult && renderQuizQuestion()}
      {quizResult && renderQuizResult()}
    </div>
  )
}

export default QuizPage
