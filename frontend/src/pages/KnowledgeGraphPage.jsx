import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Button, Space, Typography, Spin, message,
  Modal, List, Tag, Tooltip, Empty
} from 'antd'
import {
  ZoomInOutlined, ZoomOutOutlined, ReloadOutlined,
  QuestionCircleOutlined, ExpandOutlined
} from '@ant-design/icons'
import * as d3 from 'd3'
import { knowledgeGraphService } from '../services/knowledgeService'

const { Title, Text, Paragraph } = Typography

const KnowledgeGraphPage = () => {
  const { kbId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [graphData, setGraphData] = useState(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const [nodeDetail, setNodeDetail] = useState(null)
  const svgRef = useRef(null)
  const containerRef = useRef(null)

  useEffect(() => {
    loadGraphData()
  }, [kbId])

  useEffect(() => {
    if (graphData && svgRef.current) {
      renderGraph()
    }
  }, [graphData])

  const loadGraphData = async () => {
    try {
      const response = await knowledgeGraphService.getGraph(kbId)
      setGraphData(response.data)
    } catch (error) {
      message.error('Failed to load knowledge graph')
    } finally {
      setLoading(false)
    }
  }

  const loadNodeDetail = async (nodeId) => {
    try {
      const response = await knowledgeGraphService.getPointDetail(nodeId)
      setNodeDetail(response.data)
    } catch (error) {
      message.error('Failed to load node details')
    }
  }

  const renderGraph = () => {
    const svg = d3.select(svgRef.current)
    svg.selectAll('*').remove()

    const container = containerRef.current
    const width = container.clientWidth
    const height = 600

    svg.attr('width', width).attr('height', height)

    const { nodes, edges } = graphData

    if (nodes.length === 0) {
      return
    }

    // Create zoom behavior
    const zoom = d3.zoom()
      .scaleExtent([0.1, 4])
      .on('zoom', (event) => {
        g.attr('transform', event.transform)
      })

    svg.call(zoom)

    const g = svg.append('g')

    // Create simulation
    const simulation = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(edges)
        .id(d => d.id)
        .distance(150))
      .force('charge', d3.forceManyBody().strength(-400))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide().radius(50))

    // Create edges
    const link = g.append('g')
      .selectAll('line')
      .data(edges)
      .join('line')
      .attr('class', 'knowledge-edge')
      .attr('stroke', '#999')
      .attr('stroke-opacity', 0.6)
      .attr('stroke-width', 2)

    // Create nodes group
    const node = g.append('g')
      .selectAll('g')
      .data(nodes)
      .join('g')
      .attr('class', 'knowledge-node')
      .call(d3.drag()
        .on('start', dragstarted)
        .on('drag', dragged)
        .on('end', dragended))
      .on('click', (event, d) => {
        setSelectedNode(d)
        loadNodeDetail(d.id)
      })

    // Node circles
    node.append('circle')
      .attr('r', d => d.size || 20)
      .attr('fill', d => d.color || '#1890ff')
      .attr('stroke', '#fff')
      .attr('stroke-width', 2)
      .style('cursor', 'pointer')

    // Node labels
    node.append('text')
      .attr('class', 'knowledge-node-label')
      .attr('dy', d => (d.size || 20) + 15)
      .attr('text-anchor', 'middle')
      .text(d => d.name.length > 10 ? d.name.substring(0, 10) + '...' : d.name)
      .style('font-size', '12px')
      .style('fill', '#333')

    // Error count badge
    node.filter(d => d.error_count > 0)
      .append('circle')
      .attr('r', 10)
      .attr('cx', d => (d.size || 20) - 5)
      .attr('cy', d => -(d.size || 20) + 5)
      .attr('fill', d => d.error_count >= 5 ? '#ff4d4f' : '#faad14')

    node.filter(d => d.error_count > 0)
      .append('text')
      .attr('x', d => (d.size || 20) - 5)
      .attr('y', d => -(d.size || 20) + 9)
      .attr('text-anchor', 'middle')
      .attr('fill', 'white')
      .style('font-size', '10px')
      .text(d => d.error_count)

    // Tooltip
    node.append('title')
      .text(d => `${d.name}\nErrors: ${d.error_count || 0}\nMastery: ${((d.mastery_level || 0) * 100).toFixed(0)}%`)

    // Update positions on tick
    simulation.on('tick', () => {
      link
        .attr('x1', d => d.source.x)
        .attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x)
        .attr('y2', d => d.target.y)

      node.attr('transform', d => `translate(${d.x},${d.y})`)
    })

    function dragstarted(event, d) {
      if (!event.active) simulation.alphaTarget(0.3).restart()
      d.fx = d.x
      d.fy = d.y
    }

    function dragged(event, d) {
      d.fx = event.x
      d.fy = event.y
    }

    function dragended(event, d) {
      if (!event.active) simulation.alphaTarget(0)
      d.fx = null
      d.fy = null
    }
  }

  const handleZoomIn = () => {
    const svg = d3.select(svgRef.current)
    svg.transition().call(
      d3.zoom().scaleBy,
      1.3
    )
  }

  const handleZoomOut = () => {
    const svg = d3.select(svgRef.current)
    svg.transition().call(
      d3.zoom().scaleBy,
      0.7
    )
  }

  const handleReset = () => {
    loadGraphData()
  }

  const handlePracticeNode = () => {
    if (selectedNode) {
      navigate(`/questions/${kbId}`, {
        state: { focusTopics: [selectedNode.name] }
      })
    }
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
        <Title level={3} style={{ margin: 0 }}>Knowledge Graph</Title>
        <Space>
          <Button icon={<ZoomInOutlined />} onClick={handleZoomIn}>Zoom In</Button>
          <Button icon={<ZoomOutOutlined />} onClick={handleZoomOut}>Zoom Out</Button>
          <Button icon={<ReloadOutlined />} onClick={handleReset}>Reset</Button>
        </Space>
      </div>

      <Row gutter={24}>
        <Col xs={24} lg={selectedNode ? 16 : 24}>
          <Card>
            {graphData?.nodes?.length === 0 ? (
              <Empty description="No knowledge points yet. Upload documents to generate knowledge graph." />
            ) : (
              <div
                ref={containerRef}
                className="knowledge-graph-container"
                style={{ width: '100%', height: 600, overflow: 'hidden' }}
              >
                <svg ref={svgRef} style={{ width: '100%', height: '100%' }} />
              </div>
            )}

            {/* Legend */}
            <div style={{ marginTop: 16, display: 'flex', gap: 24 }}>
              <Space>
                <div style={{ width: 16, height: 16, borderRadius: '50%', backgroundColor: '#52c41a' }} />
                <Text>Mastered</Text>
              </Space>
              <Space>
                <div style={{ width: 16, height: 16, borderRadius: '50%', backgroundColor: '#2196f3' }} />
                <Text>Learning</Text>
              </Space>
              <Space>
                <div style={{ width: 16, height: 16, borderRadius: '50%', backgroundColor: '#ff9800' }} />
                <Text>Some Errors</Text>
              </Space>
              <Space>
                <div style={{ width: 16, height: 16, borderRadius: '50%', backgroundColor: '#f44336' }} />
                <Text>Weak Point</Text>
              </Space>
            </div>
          </Card>
        </Col>

        {/* Node Detail Panel */}
        {selectedNode && (
          <Col xs={24} lg={8}>
            <Card
              title={selectedNode.name}
              extra={
                <Button type="text" onClick={() => setSelectedNode(null)}>
                  Close
                </Button>
              }
            >
              <Space direction="vertical" style={{ width: '100%' }} size="middle">
                <div>
                  <Text type="secondary">Description</Text>
                  <Paragraph>{nodeDetail?.description || selectedNode.description || 'No description'}</Paragraph>
                </div>

                <Row gutter={16}>
                  <Col span={8}>
                    <Card size="small" style={{ textAlign: 'center' }}>
                      <Text type="danger" style={{ fontSize: 24 }}>{selectedNode.error_count || 0}</Text>
                      <br />
                      <Text type="secondary">Errors</Text>
                    </Card>
                  </Col>
                  <Col span={8}>
                    <Card size="small" style={{ textAlign: 'center' }}>
                      <Text type="success" style={{ fontSize: 24 }}>{selectedNode.correct_count || 0}</Text>
                      <br />
                      <Text type="secondary">Correct</Text>
                    </Card>
                  </Col>
                  <Col span={8}>
                    <Card size="small" style={{ textAlign: 'center' }}>
                      <Text style={{ fontSize: 24 }}>
                        {((selectedNode.mastery_level || 0) * 100).toFixed(0)}%
                      </Text>
                      <br />
                      <Text type="secondary">Mastery</Text>
                    </Card>
                  </Col>
                </Row>

                {nodeDetail?.recent_errors?.length > 0 && (
                  <div>
                    <Text strong>Recent Errors</Text>
                    <List
                      size="small"
                      dataSource={nodeDetail.recent_errors.slice(0, 3)}
                      renderItem={(error) => (
                        <List.Item>
                          <Text ellipsis style={{ maxWidth: 200 }}>
                            {error.question_content}
                          </Text>
                        </List.Item>
                      )}
                    />
                  </div>
                )}

                {nodeDetail?.related?.length > 0 && (
                  <div>
                    <Text strong>Related Topics</Text>
                    <div style={{ marginTop: 8 }}>
                      {nodeDetail.related.map((r, i) => (
                        <Tag key={i} color="blue">{r.name}</Tag>
                      ))}
                    </div>
                  </div>
                )}

                <Button
                  type="primary"
                  icon={<QuestionCircleOutlined />}
                  onClick={handlePracticeNode}
                  block
                >
                  Practice This Topic
                </Button>
              </Space>
            </Card>
          </Col>
        )}
      </Row>

      {/* Weak Points Summary */}
      {graphData?.weak_points?.length > 0 && (
        <Card title="Weak Points Summary" style={{ marginTop: 24 }}>
          <Space wrap>
            {graphData.nodes
              .filter(n => graphData.weak_points.includes(n.id))
              .map((node) => (
                <Tag
                  key={node.id}
                  color="red"
                  style={{ padding: '8px 16px', fontSize: 14, cursor: 'pointer' }}
                  onClick={() => {
                    setSelectedNode(node)
                    loadNodeDetail(node.id)
                  }}
                >
                  {node.name}: {node.error_count} errors
                </Tag>
              ))}
          </Space>
        </Card>
      )}
    </div>
  )
}

export default KnowledgeGraphPage
