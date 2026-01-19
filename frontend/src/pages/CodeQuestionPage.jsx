import { useEffect, useState, useRef } from 'react'
import { useParams } from 'react-router-dom'
import {
  Card, Button, Form, Select, Input, Space, Row, Col,
  Typography, message, Spin, Tag, Divider, Result, List
} from 'antd'
import {
  PlayCircleOutlined, CheckOutlined, BugOutlined,
  ReloadOutlined, CodeOutlined
} from '@ant-design/icons'
import Editor from '@monaco-editor/react'
import { questionService, gradingService } from '../services/knowledgeService'

const { Title, Text, Paragraph } = Typography

const CodeQuestionPage = () => {
  const { kbId } = useParams()
  const [loading, setLoading] = useState(false)
  const [running, setRunning] = useState(false)
  const [question, setQuestion] = useState(null)
  const [code, setCode] = useState('')
  const [result, setResult] = useState(null)
  const [form] = Form.useForm()
  const editorRef = useRef(null)

  const handleGenerate = async (values) => {
    setLoading(true)
    try {
      const response = await questionService.generateCode({
        knowledge_base_id: kbId,
        topic: values.topic,
        programming_language: values.language,
        difficulty: values.difficulty
      })

      setQuestion(response.data)
      setCode(response.data.code_template || '')
      setResult(null)
    } catch (error) {
      message.error(error.response?.data?.detail || 'Failed to generate question')
    } finally {
      setLoading(false)
    }
  }

  const handleRun = async () => {
    if (!code.trim()) {
      message.warning('Please write some code first')
      return
    }

    setRunning(true)
    try {
      const response = await gradingService.runCode(question.id, code)
      setResult(response.data)

      if (response.data.passed) {
        message.success('All tests passed!')
      } else {
        message.warning(`Passed ${response.data.test_results.filter(t => t.passed).length}/${response.data.test_results.length} tests`)
      }
    } catch (error) {
      message.error(error.response?.data?.detail || 'Failed to run code')
    } finally {
      setRunning(false)
    }
  }

  const handleReset = () => {
    setCode(question?.code_template || '')
    setResult(null)
  }

  const handleEditorMount = (editor) => {
    editorRef.current = editor
  }

  const renderQuestionGenerator = () => (
    <Card>
      <Title level={4}>Generate Code Question</Title>
      <Form
        form={form}
        layout="vertical"
        onFinish={handleGenerate}
        initialValues={{
          language: 'python',
          difficulty: 'medium'
        }}
      >
        <Form.Item
          name="topic"
          label="Topic"
          rules={[{ required: true, message: 'Please enter a topic' }]}
        >
          <Input placeholder="e.g., Binary Search, Linked List, Sorting" />
        </Form.Item>

        <Form.Item name="language" label="Programming Language">
          <Select>
            <Select.Option value="python">Python</Select.Option>
            <Select.Option value="javascript" disabled>JavaScript (Coming Soon)</Select.Option>
            <Select.Option value="java" disabled>Java (Coming Soon)</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item name="difficulty" label="Difficulty">
          <Select>
            <Select.Option value="easy">Easy</Select.Option>
            <Select.Option value="medium">Medium</Select.Option>
            <Select.Option value="hard">Hard</Select.Option>
          </Select>
        </Form.Item>

        <Button
          type="primary"
          htmlType="submit"
          icon={<CodeOutlined />}
          loading={loading}
        >
          Generate Question
        </Button>
      </Form>
    </Card>
  )

  const renderCodeEditor = () => (
    <Row gutter={16}>
      {/* Left: Question Description */}
      <Col xs={24} lg={10}>
        <Card
          title={
            <Space>
              <span>Question</span>
              <Tag color="blue">{question.difficulty}</Tag>
            </Space>
          }
          style={{ height: '100%' }}
        >
          <div style={{ marginBottom: 16 }}>
            <Title level={5}>{question.content?.split('\n')[0]}</Title>
            <Paragraph>
              {question.content}
            </Paragraph>
          </div>

          <Divider />

          <Title level={5}>Test Cases</Title>
          <List
            size="small"
            dataSource={question.test_cases?.filter(t => !t.is_hidden) || []}
            renderItem={(testCase, index) => (
              <List.Item>
                <Space direction="vertical" style={{ width: '100%' }}>
                  <Text strong>Example {index + 1}</Text>
                  <Text code>Input: {testCase.input}</Text>
                  <Text code>Output: {testCase.expected_output}</Text>
                </Space>
              </List.Item>
            )}
          />

          {question.test_cases?.some(t => t.is_hidden) && (
            <Text type="secondary" style={{ marginTop: 8, display: 'block' }}>
              + {question.test_cases.filter(t => t.is_hidden).length} hidden test cases
            </Text>
          )}
        </Card>
      </Col>

      {/* Right: Code Editor */}
      <Col xs={24} lg={14}>
        <Card
          title="Code Editor"
          extra={
            <Space>
              <Button icon={<ReloadOutlined />} onClick={handleReset}>
                Reset
              </Button>
              <Button
                type="primary"
                icon={<PlayCircleOutlined />}
                onClick={handleRun}
                loading={running}
              >
                Run
              </Button>
            </Space>
          }
        >
          <div className="code-editor-container" style={{ height: 400 }}>
            <Editor
              height="100%"
              language={question.programming_language || 'python'}
              value={code}
              onChange={setCode}
              onMount={handleEditorMount}
              theme="vs-light"
              options={{
                minimap: { enabled: false },
                fontSize: 14,
                lineNumbers: 'on',
                scrollBeyondLastLine: false,
                automaticLayout: true
              }}
            />
          </div>

          {/* Results */}
          {result && (
            <div style={{ marginTop: 16 }}>
              <Divider />
              <Result
                status={result.passed ? 'success' : 'error'}
                title={result.passed ? 'All Tests Passed!' : 'Some Tests Failed'}
                subTitle={`Score: ${result.score?.toFixed(1)}%`}
              />

              <Title level={5}>Test Results</Title>
              <List
                size="small"
                dataSource={result.test_results || []}
                renderItem={(test, index) => (
                  <List.Item>
                    <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                      <span>Test {test.test_number}</span>
                      {test.passed ? (
                        <Tag color="green" icon={<CheckOutlined />}>Passed</Tag>
                      ) : (
                        <Tag color="red" icon={<BugOutlined />}>Failed</Tag>
                      )}
                    </Space>
                    {!test.passed && !test.is_hidden && (
                      <div style={{ marginTop: 8 }}>
                        <Text type="secondary">Expected: {test.expected}</Text>
                        <br />
                        <Text type="danger">Got: {test.actual || test.error}</Text>
                      </div>
                    )}
                  </List.Item>
                )}
              />

              {result.code_analysis && (
                <>
                  <Divider />
                  <Title level={5}>Code Analysis</Title>
                  <Paragraph>{result.code_analysis}</Paragraph>
                </>
              )}
            </div>
          )}
        </Card>
      </Col>
    </Row>
  )

  return (
    <div>
      <Title level={3}>Code Practice</Title>

      {!question && renderQuestionGenerator()}
      {question && renderCodeEditor()}

      {question && (
        <div style={{ marginTop: 16, textAlign: 'center' }}>
          <Button onClick={() => setQuestion(null)}>
            Generate New Question
          </Button>
        </div>
      )}
    </div>
  )
}

export default CodeQuestionPage
