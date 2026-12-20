"""Paired full-batch fits using measured training conditions only."""

from copy import deepcopy
from time import perf_counter

import numpy as np
import torch
from scipy.spatial.distance import cdist
from torch import nn

DTYPE = torch.float64


def network(widths):
    layers = []
    inputs = 5
    for width in widths:
        layers.extend([nn.Linear(inputs, width, dtype=DTYPE), nn.Tanh()])
        inputs = width
    return nn.Sequential(*layers, nn.Linear(inputs, 4, dtype=DTYPE))


def decode(raw, scales):
    speed, frequency, mode = scales
    s, t, h, j = raw.unbind(1)
    return torch.stack([speed * s.exp(), frequency * t.exp(), mode * h, mode * j], 1)


def normalize(x, center, scale):
    return (x - center) / scale


def normalization(x):
    scale = np.ptp(x, axis=0) / 2
    return x.min(axis=0) + scale, np.where(scale > 0, scale, 1.)


def inverse_distance(x, labels, query):
    """Four nearest training points, inverse squared distance in feature space."""
    center, scale = normalization(x)
    distances = cdist(normalize(query, center, scale), normalize(x, center, scale))
    idx = distances.argsort(axis=1, kind="stable")[:, :4]
    d = np.take_along_axis(distances, idx, axis=1)
    weights = 1 / np.maximum(d, 1e-12)**2
    weights = np.where((d == 0).any(axis=1, keepdims=True), d == 0, weights)
    return (labels[idx] * weights[:, :, None]).sum(1) / weights.sum(1, keepdims=True)


def tensors(systems):
    return tuple(torch.tensor(np.stack([getattr(s, key) for s in systems]), dtype=DTYPE)
                 for key in ("M", "K", "C", "D", "G"))


def physics_loss(predictions, coefficients, chord):
    M, K, C, D, G = coefficients
    U, f, re, im = predictions.unbind(1)
    speed, omega = U[:, None, None], 2 * torch.pi * f[:, None, None]
    real = K + speed**2 * G - omega**2 * M
    imag = omega * (C + speed * D)
    qr = torch.stack([chord * re, torch.ones_like(re)], 1).unsqueeze(-1)
    qi = torch.stack([chord * im, torch.zeros_like(im)], 1).unsqueeze(-1)
    scales = K.diagonal(dim1=1, dim2=2) * K.new_tensor([chord, 1.])
    r = (real @ qr - imag @ qi).squeeze(-1) / scales
    i = (real @ qi + imag @ qr).squeeze(-1) / scales
    return (r.square() + i.square()).sum(1).mean()


@torch.no_grad()
def predict(path, x):
    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    net = network(ckpt["widths"])
    net.load_state_dict(ckpt["state"])
    inputs = normalize(torch.as_tensor(x, dtype=DTYPE), ckpt["center"], ckpt["scale"])
    return decode(net.eval()(inputs), ckpt["output_scales"]).numpy()


def paired_fits(folder, settings, chord, x, y, systems, val_x, val_y):
    """No test records, solver outputs or validation modes enter optimization."""
    center, scale = normalization(x)
    checkpoint = dict(center=torch.tensor(center), scale=torch.tensor(scale),
                      widths=settings["hidden_widths"], output_scales=settings["output_scales"])
    train_x = torch.tensor(normalize(x, center, scale), dtype=DTYPE)
    valid_x = torch.tensor(normalize(val_x, center, scale), dtype=DTYPE)
    target, valid_y = (torch.tensor(arr, dtype=DTYPE) for arr in (y, val_y))
    label_scales = target.new_tensor(settings["label_scales"])
    coeff = tensors(systems)
    histories, summaries = [], {}
    for seed in settings["training_seeds"]:
        torch.manual_seed(seed)
        initial = network(checkpoint["widths"])
        for method in ("labels", "pinn"):
            start = perf_counter()
            name = f"{method}_{seed}"
            net = deepcopy(initial)
            optimizer = torch.optim.Adam(net.parameters(), lr=settings["adam_learning_rate"])
            best = float("inf")
            for step in range(1, settings["updates"] + 1):
                optimizer.zero_grad()
                out = decode(net(train_x), checkpoint["output_scales"])
                label = ((out[:, :2] - target) / label_scales).square().sum(1).mean()
                loss = label
                if method == "pinn":
                    loss = loss + settings["physics_weight"] * physics_loss(out, coeff, chord)
                if not torch.isfinite(loss):
                    raise ValueError(f"Nonfinite loss for {name} at update {step}")
                loss.backward()
                optimizer.step()
                if step % settings["log_interval"] and step != settings["updates"]:
                    continue
                with torch.no_grad():
                    val = decode(net(valid_x), checkpoint["output_scales"])
                    mape = 100 * (val[:, :2] / valid_y - 1).abs().mean(0)
                    out = decode(net(train_x), checkpoint["output_scales"])
                    data_loss = ((out[:, :2] - target) / label_scales).square().sum(1).mean()
                    record = dict(model=name, step=step, label_loss=data_loss.item(),
                                  physics_loss=physics_loss(out, coeff, chord).item()
                                  if method == "pinn" else None,
                                  val_speed_pct=mape[0].item(), val_frequency_pct=mape[1].item())
                    histories.append(record)
                    if mape.mean().item() < best:
                        best = mape.mean().item()
                        selected = record
                        expected = val.numpy().copy()
                        best_state = deepcopy(net.state_dict())
            if not np.isfinite(best):
                raise ValueError(f"No finite checkpoint for {name}")
            path = folder / f"{name}.pt"
            torch.save(dict(checkpoint, state=best_state, step=selected["step"], seed=seed,
                            method=method), path)
            diff = float(np.max(np.abs(expected - predict(path, val_x))))
            if not diff < 1e-6:
                raise ValueError(f"Checkpoint reload failed for {name}")
            summaries[name] = dict(selected, reload_max_abs=diff, fit_seconds=perf_counter() - start)
    return histories, summaries


def ensemble(folder, seeds, x, method="pinn"):
    draws = np.stack([predict(folder / f"{method}_{seed}.pt", x) for seed in seeds])
    return draws.mean(0), draws.std(0, ddof=1), draws
