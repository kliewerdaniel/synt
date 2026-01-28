"""
Model Context Protocol (MCP) Integration

This module implements MCP for standardized communication between system components.
It enables advanced agent coordination and task delegation with message routing,
load balancing, and performance monitoring.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime
from collections import defaultdict, deque
import threading
from concurrent.futures import ThreadPoolExecutor, Future
import uuid


class MessageType(Enum):
    """Message types for MCP communication."""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"
    HEARTBEAT = "heartbeat"


class TaskPriority(Enum):
    """Task priority levels."""
    LOW = 1
    MEDIUM = 5
    HIGH = 10
    CRITICAL = 20


@dataclass
class MCPMessage:
    """MCP Message structure for standardized communication."""
    message_id: str
    message_type: MessageType
    sender_id: str
    receiver_id: str
    timestamp: str
    content: Dict[str, Any]
    priority: TaskPriority = TaskPriority.MEDIUM
    correlation_id: Optional[str] = None
    timeout: Optional[float] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class AgentInfo:
    """Agent registration and capability information."""
    agent_id: str
    agent_type: str
    capabilities: List[str]
    status: str  # 'active', 'busy', 'offline'
    last_seen: str
    load_level: float = 0.0
    performance_metrics: Dict[str, float] = None

    def __post_init__(self):
        if self.performance_metrics is None:
            self.performance_metrics = {}


class MCPIntegration:
    """
    Model Context Protocol integration for advanced agent coordination.
    
    Features:
    - Agent discovery and registration
    - Message routing and load balancing
    - Task dependency management
    - Error handling and retry mechanisms
    - Performance monitoring and logging
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize MCP integration.

        Args:
            config: Configuration dictionary for MCP settings.
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Agent registry
        self.agents: Dict[str, AgentInfo] = {}
        self.agent_lock = threading.Lock()
        
        # Message queues
        self.message_queues: Dict[str, deque] = defaultdict(deque)
        self.message_locks: Dict[str, threading.Lock] = defaultdict(threading.Lock)
        
        # Task management
        self.active_tasks: Dict[str, Dict[str, Any]] = {}
        self.task_lock = threading.Lock()
        
        # Performance monitoring
        self.performance_stats: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.monitoring_window = config.get('monitoring_window', 100)
        
        # Message handlers
        self.message_handlers: Dict[str, Callable] = {}
        
        # Thread pool for async operations
        self.executor = ThreadPoolExecutor(max_workers=config.get('max_workers', 10))
        
        # Start background tasks
        self._start_background_tasks()
        
        self.logger.info("MCP Integration initialized")

    def register_agent(self, agent_id: str, agent_type: str, capabilities: List[str]) -> bool:
        """
        Register an agent with the MCP system.

        Args:
            agent_id: Unique identifier for the agent.
            agent_type: Type/category of the agent.
            capabilities: List of capabilities the agent provides.

        Returns:
            bool: True if registration successful, False otherwise.
        """
        try:
            with self.agent_lock:
                agent_info = AgentInfo(
                    agent_id=agent_id,
                    agent_type=agent_type,
                    capabilities=capabilities,
                    status='active',
                    last_seen=datetime.utcnow().isoformat() + 'Z',
                    load_level=0.0
                )
                
                self.agents[agent_id] = agent_info
                
                # Notify other agents of new registration
                self._broadcast_agent_discovery(agent_info)
                
                self.logger.info(f"Registered agent {agent_id} of type {agent_type}")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent_id}: {e}")
            return False

    def unregister_agent(self, agent_id: str) -> bool:
        """
        Unregister an agent from the MCP system.

        Args:
            agent_id: ID of the agent to unregister.

        Returns:
            bool: True if unregistration successful, False otherwise.
        """
        try:
            with self.agent_lock:
                if agent_id in self.agents:
                    del self.agents[agent_id]
                    
                    # Clear message queue for this agent
                    if agent_id in self.message_queues:
                        self.message_queues[agent_id].clear()
                    
                    self.logger.info(f"Unregistered agent {agent_id}")
                    return True
                else:
                    self.logger.warning(f"Agent {agent_id} not found for unregistration")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Failed to unregister agent {agent_id}: {e}")
            return False

    def send_message(self, message: MCPMessage) -> Future:
        """
        Send a message to a specific agent.

        Args:
            message: The MCP message to send.

        Returns:
            Future: Async result of the send operation.
        """
        return self.executor.submit(self._send_message_sync, message)

    def _send_message_sync(self, message: MCPMessage) -> bool:
        """Synchronous implementation of message sending."""
        try:
            # Validate message
            if not self._validate_message(message):
                self.logger.error(f"Invalid message: {message.message_id}")
                return False

            # Check if receiver exists
            if message.receiver_id not in self.agents:
                self.logger.warning(f"Receiver agent {message.receiver_id} not found")
                return False

            # Update agent load
            self._update_agent_load(message.receiver_id, 1)

            # Route message
            with self.message_locks[message.receiver_id]:
                self.message_queues[message.receiver_id].append(message)

            self.logger.debug(f"Message {message.message_id} sent to {message.receiver_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send message {message.message_id}: {e}")
            return False

    def receive_message(self, agent_id: str, timeout: float = 1.0) -> Optional[MCPMessage]:
        """
        Receive a message for a specific agent.

        Args:
            agent_id: ID of the receiving agent.
            timeout: Timeout in seconds.

        Returns:
            Optional[MCPMessage]: Received message or None if timeout.
        """
        try:
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                with self.message_locks[agent_id]:
                    if self.message_queues[agent_id]:
                        message = self.message_queues[agent_id].popleft()
                        
                        # Update agent load
                        self._update_agent_load(agent_id, -1)
                        
                        return message
                
                time.sleep(0.1)  # Small delay to prevent busy waiting
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to receive message for agent {agent_id}: {e}")
            return None

    def coordinate_agents(self, task_description: str, agent_list: List[str]) -> Dict[str, Any]:
        """
        Coordinate multiple agents for a complex task.

        Args:
            task_description: Description of the task to coordinate.
            agent_list: List of agent IDs to coordinate.

        Returns:
            Dict: Coordination results and status.
        """
        try:
            # Validate agents
            valid_agents = [aid for aid in agent_list if aid in self.agents]
            if not valid_agents:
                return {'error': 'No valid agents found', 'task_id': None}

            # Create coordination task
            task_id = str(uuid.uuid4())
            coordination_task = {
                'task_id': task_id,
                'task_description': task_description,
                'agents': valid_agents,
                'status': 'coordinating',
                'start_time': datetime.utcnow().isoformat() + 'Z',
                'results': {}
            }

            with self.task_lock:
                self.active_tasks[task_id] = coordination_task

            # Send coordination messages
            for agent_id in valid_agents:
                message = MCPMessage(
                    message_id=str(uuid.uuid4()),
                    message_type=MessageType.REQUEST,
                    sender_id='mcp_coordinator',
                    receiver_id=agent_id,
                    timestamp=datetime.utcnow().isoformat() + 'Z',
                    content={
                        'task_id': task_id,
                        'task_description': task_description,
                        'agent_role': self._determine_agent_role(agent_id, task_description)
                    },
                    priority=TaskPriority.HIGH,
                    correlation_id=task_id
                )
                
                self.send_message(message)

            self.logger.info(f"Coordinated task {task_id} among {len(valid_agents)} agents")
            return {'task_id': task_id, 'coordinated_agents': len(valid_agents)}

        except Exception as e:
            self.logger.error(f"Failed to coordinate agents: {e}")
            return {'error': str(e), 'task_id': None}

    def delegate_task(self, agent_id: str, task: Dict[str, Any], priority: TaskPriority = TaskPriority.MEDIUM) -> str:
        """
        Delegate a task to a specific agent.

        Args:
            agent_id: ID of the agent to delegate to.
            task: Task description and parameters.
            priority: Task priority level.

        Returns:
            str: Task ID for tracking.
        """
        try:
            if agent_id not in self.agents:
                raise ValueError(f"Agent {agent_id} not found")

            task_id = str(uuid.uuid4())
            
            message = MCPMessage(
                message_id=str(uuid.uuid4()),
                message_type=MessageType.REQUEST,
                sender_id='mcp_delegator',
                receiver_id=agent_id,
                timestamp=datetime.utcnow().isoformat() + 'Z',
                content={
                    'task_id': task_id,
                    'task': task,
                    'delegation_time': datetime.utcnow().isoformat() + 'Z'
                },
                priority=priority,
                correlation_id=task_id
            )

            self.send_message(message)
            
            # Track task
            with self.task_lock:
                self.active_tasks[task_id] = {
                    'task_id': task_id,
                    'agent_id': agent_id,
                    'task': task,
                    'status': 'delegated',
                    'priority': priority.value,
                    'delegation_time': datetime.utcnow().isoformat() + 'Z'
                }

            self.logger.info(f"Delegated task {task_id} to agent {agent_id}")
            return task_id

        except Exception as e:
            self.logger.error(f"Failed to delegate task to agent {agent_id}: {e}")
            return ""

    def sync_state(self, agent_id: str, state_data: Dict[str, Any]) -> bool:
        """
        Synchronize state between agents.

        Args:
            agent_id: ID of the agent to sync with.
            state_data: State data to synchronize.

        Returns:
            bool: True if sync successful, False otherwise.
        """
        try:
            if agent_id not in self.agents:
                raise ValueError(f"Agent {agent_id} not found")

            message = MCPMessage(
                message_id=str(uuid.uuid4()),
                message_type=MessageType.NOTIFICATION,
                sender_id='mcp_sync',
                receiver_id=agent_id,
                timestamp=datetime.utcnow().isoformat() + 'Z',
                content={
                    'sync_type': 'state_sync',
                    'state_data': state_data,
                    'sync_time': datetime.utcnow().isoformat() + 'Z'
                },
                priority=TaskPriority.LOW
            )

            self.send_message(message)
            self.logger.info(f"State sync initiated for agent {agent_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to sync state for agent {agent_id}: {e}")
            return False

    def get_agent_status(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get status information for a specific agent."""
        with self.agent_lock:
            if agent_id in self.agents:
                agent = self.agents[agent_id]
                return {
                    'agent_id': agent.agent_id,
                    'agent_type': agent.agent_type,
                    'status': agent.status,
                    'capabilities': agent.capabilities,
                    'load_level': agent.load_level,
                    'last_seen': agent.last_seen,
                    'performance_metrics': agent.performance_metrics
                }
        return None

    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status and statistics."""
        with self.agent_lock:
            active_agents = len([a for a in self.agents.values() if a.status == 'active'])
            busy_agents = len([a for a in self.agents.values() if a.load_level > 0.7])
            
        with self.task_lock:
            active_tasks_count = len(self.active_tasks)

        return {
            'total_agents': len(self.agents),
            'active_agents': active_agents,
            'busy_agents': busy_agents,
            'active_tasks': active_tasks_count,
            'message_queues': {aid: len(queue) for aid, queue in self.message_queues.items()},
            'performance_stats': dict(self.performance_stats)
        }

    def add_message_handler(self, message_type: str, handler: Callable) -> None:
        """Add a handler for specific message types."""
        self.message_handlers[message_type] = handler

    def _validate_message(self, message: MCPMessage) -> bool:
        """Validate message structure and content."""
        required_fields = ['message_id', 'message_type', 'sender_id', 'receiver_id', 'timestamp', 'content']
        
        for field in required_fields:
            if not hasattr(message, field) or getattr(message, field) is None:
                return False
        
        return True

    def _update_agent_load(self, agent_id: str, delta: float) -> None:
        """Update agent load level."""
        with self.agent_lock:
            if agent_id in self.agents:
                agent = self.agents[agent_id]
                agent.load_level = max(0.0, min(1.0, agent.load_level + delta))
                agent.last_seen = datetime.utcnow().isoformat() + 'Z'

    def _broadcast_agent_discovery(self, agent_info: AgentInfo) -> None:
        """Broadcast agent discovery to all other agents."""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.NOTIFICATION,
            sender_id='mcp_discovery',
            receiver_id='broadcast',
            timestamp=datetime.utcnow().isoformat() + 'Z',
            content={
                'discovery_type': 'agent_registered',
                'agent_info': asdict(agent_info)
            }
        )
        
        # Send to all active agents
        for agent_id in self.agents:
            if agent_id != agent_info.agent_id:
                message.receiver_id = agent_id
                self.send_message(message)

    def _determine_agent_role(self, agent_id: str, task_description: str) -> str:
        """Determine the role of an agent for a specific task."""
        agent = self.agents[agent_id]
        
        # Simple role determination based on capabilities
        if 'analysis' in agent.capabilities and 'analysis' in task_description.lower():
            return 'analyst'
        elif 'generation' in agent.capabilities and 'generation' in task_description.lower():
            return 'generator'
        elif 'evaluation' in agent.capabilities and 'evaluation' in task_description.lower():
            return 'evaluator'
        else:
            return 'general'

    def _start_background_tasks(self) -> None:
        """Start background monitoring and maintenance tasks."""
        # Start heartbeat monitoring
        self.heartbeat_task = threading.Thread(target=self._heartbeat_monitor, daemon=True)
        self.heartbeat_task.start()
        
        # Start performance monitoring
        self.performance_task = threading.Thread(target=self._performance_monitor, daemon=True)
        self.performance_task.start()

    def _heartbeat_monitor(self) -> None:
        """Monitor agent heartbeats and update status."""
        while True:
            try:
                current_time = datetime.utcnow()
                
                with self.agent_lock:
                    for agent_id, agent in self.agents.items():
                        last_seen = datetime.fromisoformat(agent.last_seen.replace('Z', '+00:00'))
                        if (current_time - last_seen).seconds > self.config.get('heartbeat_timeout', 30):
                            agent.status = 'offline'
                            self.logger.warning(f"Agent {agent_id} marked as offline")
                
                time.sleep(self.config.get('heartbeat_interval', 10))
                
            except Exception as e:
                self.logger.error(f"Heartbeat monitor error: {e}")
                time.sleep(5)

    def _performance_monitor(self) -> None:
        """Monitor and record performance metrics."""
        while True:
            try:
                current_time = datetime.utcnow().isoformat() + 'Z'
                
                # Record system-wide metrics
                system_metrics = {
                    'timestamp': current_time,
                    'total_agents': len(self.agents),
                    'active_agents': len([a for a in self.agents.values() if a.status == 'active']),
                    'message_queue_size': sum(len(queue) for queue in self.message_queues.values()),
                    'active_tasks': len(self.active_tasks)
                }
                
                # Record per-agent metrics
                for agent_id, agent in self.agents.items():
                    agent_metrics = {
                        'timestamp': current_time,
                        'load_level': agent.load_level,
                        'status': agent.status,
                        'message_queue_size': len(self.message_queues[agent_id])
                    }
                    
                    # Maintain sliding window
                    self.performance_stats[agent_id].append(agent_metrics)
                    if len(self.performance_stats[agent_id]) > self.monitoring_window:
                        self.performance_stats[agent_id].pop(0)
                
                time.sleep(self.config.get('monitoring_interval', 30))
                
            except Exception as e:
                self.logger.error(f"Performance monitor error: {e}")
                time.sleep(10)

    def shutdown(self) -> None:
        """Shutdown MCP integration and cleanup resources."""
        self.logger.info("Shutting down MCP Integration")
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        
        # Clear all data
        with self.agent_lock:
            self.agents.clear()
        
        with self.task_lock:
            self.active_tasks.clear()
        
        for queue in self.message_queues.values():
            queue.clear()
        
        self.performance_stats.clear()
        
        self.logger.info("MCP Integration shutdown complete")


class MCPClient:
    """
    Client interface for MCP integration.
    
    Provides simplified methods for common MCP operations.
    """

    def __init__(self, mcp_integration: MCPIntegration, agent_id: str):
        """
        Initialize MCP client.

        Args:
            mcp_integration: MCP integration instance.
            agent_id: Client agent ID.
        """
        self.mcp = mcp_integration
        self.agent_id = agent_id
        self.logger = logging.getLogger(__name__)

    def send_request(self, receiver_id: str, request_data: Dict[str, Any], 
                    priority: TaskPriority = TaskPriority.MEDIUM) -> Future:
        """Send a request message."""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.REQUEST,
            sender_id=self.agent_id,
            receiver_id=receiver_id,
            timestamp=datetime.utcnow().isoformat() + 'Z',
            content=request_data,
            priority=priority
        )
        return self.mcp.send_message(message)

    def send_response(self, receiver_id: str, correlation_id: str, 
                     response_data: Dict[str, Any]) -> Future:
        """Send a response message."""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.RESPONSE,
            sender_id=self.agent_id,
            receiver_id=receiver_id,
            timestamp=datetime.utcnow().isoformat() + 'Z',
            content=response_data,
            correlation_id=correlation_id
        )
        return self.mcp.send_message(message)

    def send_notification(self, receiver_id: str, notification_data: Dict[str, Any]) -> Future:
        """Send a notification message."""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.NOTIFICATION,
            sender_id=self.agent_id,
            receiver_id=receiver_id,
            timestamp=datetime.utcnow().isoformat() + 'Z',
            content=notification_data
        )
        return self.mcp.send_message(message)

    def receive_messages(self, timeout: float = 1.0) -> List[MCPMessage]:
        """Receive multiple messages."""
        messages = []
        while True:
            message = self.mcp.receive_message(self.agent_id, timeout=0.1)
            if message:
                messages.append(message)
            else:
                break
        return messages

    def process_messages(self) -> None:
        """Process all available messages."""
        messages = self.receive_messages()
        for message in messages:
            self._handle_message(message)

    def _handle_message(self, message: MCPMessage) -> None:
        """Handle incoming message."""
        handler = self.mcp.message_handlers.get(message.message_type.value)
        if handler:
            try:
                handler(message)
            except Exception as e:
                self.logger.error(f"Error handling message {message.message_id}: {e}")
        else:
            self.logger.warning(f"No handler for message type {message.message_type}")