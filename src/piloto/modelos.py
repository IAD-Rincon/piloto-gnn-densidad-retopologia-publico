"""Arquitecturas de la Etapa A: MLP (sin aristas), GCN, GraphSAGE y GAT, con la misma profundidad y ancho."""
from __future__ import annotations

import torch
from torch import nn
from torch_geometric.nn import GATConv, GCNConv, SAGEConv


class Red(nn.Module):
    def __init__(self, arquitectura: str, n_entrada: int, ancho: int, capas: int, cabezas: int = 4, dropout: float = 0.0):
        super().__init__()
        self.arquitectura = arquitectura
        dims = [n_entrada] + [ancho] * capas
        if arquitectura == "MLP":
            self.capas = nn.ModuleList(nn.Linear(a, b) for a, b in zip(dims[:-1], dims[1:]))
        elif arquitectura == "GCN":
            self.capas = nn.ModuleList(GCNConv(a, b) for a, b in zip(dims[:-1], dims[1:]))
        elif arquitectura == "SAGE":
            self.capas = nn.ModuleList(SAGEConv(a, b) for a, b in zip(dims[:-1], dims[1:]))
        elif arquitectura == "GAT":
            self.capas = nn.ModuleList(GATConv(a, b // cabezas, heads=cabezas) for a, b in zip(dims[:-1], dims[1:]))
        else:
            raise ValueError(arquitectura)
        self.salida = nn.Linear(ancho, 1)
        self.dropout = dropout

    def forward(self, x, edge_index):
        for capa in self.capas:
            x = capa(x) if self.arquitectura == "MLP" else capa(x, edge_index)
            x = torch.relu(x)
            if self.dropout:
                x = nn.functional.dropout(x, self.dropout, self.training)
        return self.salida(x).squeeze(-1)


def n_parametros(m: nn.Module) -> int:
    return sum(p.numel() for p in m.parameters())
