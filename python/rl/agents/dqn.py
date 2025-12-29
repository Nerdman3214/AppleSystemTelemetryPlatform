"""
Deep Q-Network (DQN) Agent

Apple-Grade Offline RL:
- Experience replay from logged data
- Target network for stability
- Deterministic training with seeds
- NO online learning
- NO autonomous deployment

Interview Answer:
"This is offline DQN. We train on historical logged transitions,
not live data. The agent never interacts with real systems during
training. This is safer and more reproducible."
"""

import random
from collections import deque
from typing import List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from loguru import logger

from rl.baselines import BasePolicy
from rl.environment import SystemAction, SystemState, Transition


class QNetwork(nn.Module):
    """
    Q-Network: State → Q-values for each action
    
    Apple-Style:
    - Small network (interpretable)
    - ReLU activations (stable)
    - NO fancy architectures
    
    Interview Answer:
    "We use a simple feedforward network. With only 5 state dimensions
    and 4 actions, we don't need ResNets or transformers. Simplicity
    is a feature, not a bug."
    """
    
    def __init__(
        self,
        state_dim: int = 5,
        action_dim: int = 4,
        hidden_dim: int = 64
    ):
        super(QNetwork, self).__init__()
        
        self.network = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim)
        )
        
        # Initialize weights (He initialization)
        for layer in self.network:
            if isinstance(layer, nn.Linear):
                nn.init.kaiming_normal_(layer.weight, nonlinearity='relu')
                nn.init.zeros_(layer.bias)
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """
        Forward pass
        
        Args:
            state: Batch of states [batch_size, state_dim]
        
        Returns:
            Q-values [batch_size, action_dim]
        """
        return self.network(state)


class ReplayBuffer:
    """
    Experience replay buffer
    
    Defensive:
    - Fixed capacity (prevents memory overflow)
    - Deterministic sampling with seed
    - Efficient deque implementation
    
    Interview Answer:
    "Replay buffer breaks temporal correlation in data. Without it,
    the network would overfit to recent experiences. We sample
    randomly to get i.i.d. batches."
    """
    
    def __init__(self, capacity: int = 10000, seed: Optional[int] = None):
        self.buffer = deque(maxlen=capacity)
        self.capacity = capacity
        
        if seed is not None:
            random.seed(seed)
            self.rng = random.Random(seed)
        else:
            self.rng = random.Random()
    
    def push(self, transition: Transition):
        """Add transition to buffer"""
        self.buffer.append(transition)
    
    def sample(self, batch_size: int) -> List[Transition]:
        """Sample batch of transitions"""
        return self.rng.sample(self.buffer, batch_size)
    
    def __len__(self) -> int:
        return len(self.buffer)


class DQNAgent(BasePolicy):
    """
    DQN Agent for Offline RL
    
    Apple-Grade Design:
    - Offline training only
    - Target network for stability
    - Epsilon-greedy exploration (training only)
    - Deterministic policy (inference)
    - Full reproducibility with seeds
    
    Interview Answer:
    "This DQN is trained offline on logged data. We don't do online
    learning - the agent never interacts with real systems. Training
    is deterministic with fixed seeds. This ensures reproducibility."
    """
    
    def __init__(
        self,
        state_dim: int = 5,
        action_dim: int = 4,
        learning_rate: float = 1e-3,
        gamma: float = 0.95,
        epsilon_start: float = 1.0,
        epsilon_end: float = 0.01,
        epsilon_decay: int = 1000,
        target_update_freq: int = 100,
        batch_size: int = 64,
        buffer_capacity: int = 10000,
        device: str = "cpu",
        seed: Optional[int] = 42
    ):
        """
        Initialize DQN agent
        
        Args:
            state_dim: State space dimension
            action_dim: Number of actions
            learning_rate: Adam learning rate
            gamma: Discount factor
            epsilon_start: Initial exploration rate
            epsilon_end: Final exploration rate
            epsilon_decay: Steps to decay epsilon
            target_update_freq: Steps between target network updates
            batch_size: Training batch size
            buffer_capacity: Replay buffer size
            device: "cpu" or "cuda"
            seed: Random seed
        """
        # Set seeds
        if seed is not None:
            torch.manual_seed(seed)
            np.random.seed(seed)
            random.seed(seed)
        
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.epsilon = epsilon_start
        self.epsilon_start = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        self.target_update_freq = target_update_freq
        self.batch_size = batch_size
        self.device = torch.device(device)
        
        # Q-networks
        self.q_network = QNetwork(state_dim, action_dim).to(self.device)
        self.target_network = QNetwork(state_dim, action_dim).to(self.device)
        self.target_network.load_state_dict(self.q_network.state_dict())
        self.target_network.eval()  # Target network is always in eval mode
        
        # Optimizer
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=learning_rate)
        
        # Replay buffer
        self.replay_buffer = ReplayBuffer(buffer_capacity, seed=seed)
        
        # Training stats
        self.steps = 0
        self.training_steps = 0
        self.total_loss = 0.0
        
        logger.info("DQNAgent initialized")
        logger.info(f"  State dim: {state_dim}")
        logger.info(f"  Action dim: {action_dim}")
        logger.info(f"  Learning rate: {learning_rate}")
        logger.info(f"  Gamma: {gamma}")
        logger.info(f"  Device: {device}")
        logger.info(f"  Seed: {seed}")
    
    def select_action(
        self,
        state: SystemState,
        deterministic: bool = True
    ) -> SystemAction:
        """
        Select action using epsilon-greedy policy
        
        Args:
            state: Current state
            deterministic: If True, always pick best action (no exploration)
        
        Returns:
            Selected action
        """
        # Exploration (only during training)
        if not deterministic and random.random() < self.epsilon:
            action_idx = random.randint(0, self.action_dim - 1)
        else:
            # Exploitation: choose best action
            with torch.no_grad():
                state_tensor = torch.FloatTensor(state.to_array()).unsqueeze(0).to(self.device)
                q_values = self.q_network(state_tensor)
                action_idx = q_values.argmax(dim=1).item()
        
        return SystemAction(action_idx)
    
    def add_transition(self, transition: Transition):
        """Add transition to replay buffer"""
        self.replay_buffer.push(transition)
    
    def train_step(self) -> Optional[float]:
        """
        Single training step
        
        Returns:
            Loss value, or None if not enough data
        """
        if len(self.replay_buffer) < self.batch_size:
            return None
        
        # Sample batch
        transitions = self.replay_buffer.sample(self.batch_size)
        
        # Convert to tensors
        states = torch.FloatTensor(
            np.array([t.state.to_array() for t in transitions])
        ).to(self.device)
        
        actions = torch.LongTensor(
            [int(t.action) for t in transitions]
        ).unsqueeze(1).to(self.device)
        
        rewards = torch.FloatTensor(
            [t.reward for t in transitions]
        ).unsqueeze(1).to(self.device)
        
        next_states = torch.FloatTensor(
            np.array([t.next_state.to_array() for t in transitions])
        ).to(self.device)
        
        dones = torch.FloatTensor(
            [float(t.done) for t in transitions]
        ).unsqueeze(1).to(self.device)
        
        # Compute current Q-values
        current_q_values = self.q_network(states).gather(1, actions)
        
        # Compute target Q-values
        with torch.no_grad():
            next_q_values = self.target_network(next_states).max(1, keepdim=True)[0]
            target_q_values = rewards + self.gamma * next_q_values * (1 - dones)
        
        # Compute loss (Huber loss for stability)
        loss = nn.SmoothL1Loss()(current_q_values, target_q_values)
        
        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        
        # Gradient clipping (defensive)
        torch.nn.utils.clip_grad_norm_(self.q_network.parameters(), max_norm=10.0)
        
        self.optimizer.step()
        
        # Update stats
        self.training_steps += 1
        self.total_loss += loss.item()
        
        # Update target network
        if self.training_steps % self.target_update_freq == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())
            logger.debug(f"Target network updated at step {self.training_steps}")
        
        # Decay epsilon
        self.epsilon = max(
            self.epsilon_end,
            self.epsilon_start - (self.epsilon_start - self.epsilon_end) * 
            (self.training_steps / self.epsilon_decay)
        )
        
        return loss.item()
    
    def save(self, path: str):
        """Save model checkpoint"""
        torch.save({
            'q_network': self.q_network.state_dict(),
            'target_network': self.target_network.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'steps': self.steps,
            'training_steps': self.training_steps,
            'epsilon': self.epsilon
        }, path)
        
        logger.info(f"Model saved: {path}")
    
    def load(self, path: str):
        """Load model checkpoint"""
        checkpoint = torch.load(path, map_location=self.device)
        
        self.q_network.load_state_dict(checkpoint['q_network'])
        self.target_network.load_state_dict(checkpoint['target_network'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.steps = checkpoint['steps']
        self.training_steps = checkpoint['training_steps']
        self.epsilon = checkpoint['epsilon']
        
        logger.info(f"Model loaded: {path}")
    
    def get_name(self) -> str:
        return "DQN"
    
    def get_statistics(self) -> dict:
        """Get training statistics"""
        return {
            "steps": self.steps,
            "training_steps": self.training_steps,
            "epsilon": self.epsilon,
            "avg_loss": self.total_loss / max(1, self.training_steps),
            "buffer_size": len(self.replay_buffer)
        }
