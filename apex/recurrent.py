"""Tiny CPU sequence baselines. Trained with full gradients through each short window."""
import numpy as np
from scipy.special import expit


def windows(x, steps=8):
    if x.ndim != 2 or not len(x) or steps < 1 or not np.isfinite(x).all():
        raise ValueError("Invalid sequence")
    padded = np.pad(x, ((steps-1, 0), (0, 0)), mode="edge")
    return np.lib.stride_tricks.sliding_window_view(padded, steps, axis=0).swapaxes(1, 2)


def initialize(kind, inputs, units=8):
    rng = np.random.default_rng(42)
    count = {"gru": 3, "lstm": 4}[kind]
    n = units+inputs+1
    gates = rng.normal(0, 1/np.sqrt(n), (n, count*units))
    gates[-1] = 0
    if kind == "lstm":
        gates[-1, :units] = 1
    return gates, rng.normal(0, 0.1, (units+1, 2))


def forward(kind, params, seq):
    gates, head = params
    units = len(head)-1
    h = np.zeros((len(seq), units))
    cell = np.zeros_like(h)
    ones = np.ones((len(seq), 1))
    trace = []
    for x in seq.transpose(1, 0, 2):
        layer = np.hstack((x, h, ones))
        if kind == "lstm":
            f, i, o, g = np.split(layer @ gates, 4, axis=1)
            f, i, o, g = expit(f), expit(i), expit(o), np.tanh(g)
            old, cell = cell, f*cell+i*g
            act = np.tanh(cell)
            h = o*act
            trace.append((layer, old, act, f, i, o, g))
        elif kind == "gru":
            z, r = np.split(expit(layer @ gates[:, :2*units]), 2, axis=1)
            reset = np.hstack((x, r*h, ones))
            g = np.tanh(reset @ gates[:, 2*units:])
            trace.append((layer, reset, h, z, r, g))
            h = z*h+(1-z)*g
        else:
            raise ValueError("Unknown recurrent cell")
    output = np.hstack((h, ones))
    return output @ head, output, trace


def gradients(kind, params, seq, targets):
    raw, output, trace = forward(kind, params, seq)
    logits, ret = raw.T
    y, move = targets.T
    loss = np.mean(np.logaddexp(0, logits)-y*logits+0.5*(ret-move)**2)
    delta = np.column_stack((expit(logits)-y, ret-move))/len(y)
    gates, head = params
    dh = delta @ head[:-1].T
    dc = np.zeros_like(dh)
    grad = np.zeros_like(gates)
    hsize = dh.shape[1]
    hidden = slice(-hsize-1, -1)
    for frame in reversed(trace):
        if kind == "lstm":
            layer, old, act, f, i, o, g = frame
            dc += dh*o*(1-act**2)
            dz = np.hstack((dc*old*f*(1-f), dc*g*i*(1-i),
                            dh*act*o*(1-o), dc*i*(1-g**2)))
            grad += layer.T @ dz
            dh = dz @ gates[hidden].T
            dc = dc*f
        else:
            layer, reset, old, z, r, g = frame
            split = 2*hsize
            dnew = dh*(1-z)*(1-g**2)
            drh = dnew @ gates[hidden, split:].T
            dz = np.hstack((dh*(old-g)*z*(1-z), drh*old*r*(1-r)))
            grad[:, :split] += layer.T @ dz
            grad[:, split:] += reset.T @ dnew
            dh = z*dh+r*drh+dz @ gates[hidden, :split].T
    return loss, (grad, output.T @ delta)


def predict(kind, x, y, observations):
    if (len(x)!=len(y) or y.shape!=(len(x), 2) or not np.isfinite(y).all()
            or not np.isin(y[:, 0], [0, 1]).all()):
        raise ValueError("Invalid training labels")
    center, scale = x.mean(0), np.maximum(x.std(0), 1e-8)
    seq = windows(np.clip((x-center)/scale, -6, 6))
    targets = y.astype(float, copy=True)
    sigma = max(targets[:, 1].std(), 1e-8)
    targets[:, 1] /= sigma
    params = initialize(kind, x.shape[1])
    m, v = [[np.zeros_like(w) for w in params] for _ in range(2)]
    step = 0
    for _ in range(8):
        for start in range(0, len(seq), 128):
            step += 1
            ix = slice(start, start+128)
            loss, grad = gradients(kind, params, seq[ix], targets[ix])
            if not np.isfinite(loss):
                raise ValueError("Divergent training")
            for j, (w, g) in enumerate(zip(params, grad, strict=True)):
                m[j] = 0.9*m[j]+0.1*g
                v[j] = 0.999*v[j]+0.001*g*g
                w -= 0.003*(m[j]/(1-0.9**step))/(np.sqrt(v[j]/(1-0.999**step))+1e-8)
    eval_seq = windows(np.clip((observations-center)/scale, -6, 6))
    raw = np.vstack([forward(kind, params, eval_seq[i:i+256])[0]
                     for i in range(0, len(eval_seq), 256)])
    return np.column_stack((expit(raw[:, 0]), raw[:, 1]*sigma))
