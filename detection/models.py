"""
Classifiers for RQ3.

gcn  2-layer GCN, hidden 64, ReLU, dropout 0.2, global mean pooling, linear
     output: the detector used in the EVM-CFG-Plus papers.
mlp  the same two hidden layers applied to every block on its own, then
     mean-pooled. It never reads edge_index, so it measures what block
     features alone can predict (the no-edge baseline).
"""
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GCNConv, global_mean_pool


class GCN(nn.Module):
    def __init__(self, in_dim, hidden=64, dropout=0.2):
        super().__init__()
        self.c1 = GCNConv(in_dim, hidden)
        self.c2 = GCNConv(hidden, hidden)
        self.head = nn.Linear(hidden, 1)
        self.dropout = dropout

    def forward(self, d):
        h = F.relu(self.c1(d.x, d.edge_index))
        h = F.dropout(h, self.dropout, self.training)
        h = F.relu(self.c2(h, d.edge_index))
        h = F.dropout(h, self.dropout, self.training)
        return self.head(global_mean_pool(h, d.batch)).view(-1)


class MLP(nn.Module):
    def __init__(self, in_dim, hidden=64, dropout=0.2):
        super().__init__()
        self.l1 = nn.Linear(in_dim, hidden)
        self.l2 = nn.Linear(hidden, hidden)
        self.head = nn.Linear(hidden, 1)
        self.dropout = dropout

    def forward(self, d):
        h = F.relu(self.l1(d.x))
        h = F.dropout(h, self.dropout, self.training)
        h = F.relu(self.l2(h))
        h = F.dropout(h, self.dropout, self.training)
        return self.head(global_mean_pool(h, d.batch)).view(-1)


def make_model(name: str, in_dim: int, hidden: int = 64, dropout: float = 0.2) -> nn.Module:
    return {"gcn": GCN, "mlp": MLP}[name](in_dim, hidden=hidden, dropout=dropout)
