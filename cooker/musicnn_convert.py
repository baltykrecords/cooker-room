"""Build ONNX models from the musicnn checkpoints (ISC licence, Jordi Pons / MTG-UPF), without TensorFlow.

Network layout follows musicnn/models.py (build_musicnn with 64 mid-end filters and 200 back-end units).
Input: (batch, 187, 96) log-mel patches. Output: (batch, 50) tag probabilities.
"""
from pathlib import Path

import numpy as np

from .spleeter_convert import read_checkpoint


def build(tensors):
    from onnx import TensorProto, helper, numpy_helper
    nodes, inits = [], []

    def const(name, array):
        inits.append(numpy_helper.from_array(np.ascontiguousarray(array), name))
        return name

    def node(op, inputs, out, **attrs):
        nodes.append(helper.make_node(op, inputs, [out], name=out, **attrs))
        return out

    def get(name):
        return tensors.get(name, tensors.get("model/" + name))

    def layer(base, i):
        return base if i == 0 else f"{base}_{i}"

    def bn(x, i, out):
        base = layer("batch_normalization", i)
        keys = [const(f"{out}_{s}", get(f"{base}/{t}")) for s, t in (("g", "gamma"), ("b", "beta"), ("m", "moving_mean"), ("v", "moving_variance"))]
        return node("BatchNormalization", [x, *keys], out, epsilon=1e-3)

    def conv(x, i, out, pads):
        kernel = get(layer("conv2d", i) + "/kernel").transpose(3, 2, 0, 1)
        bias = get(layer("conv2d", i) + "/bias")
        c = node("Conv", [x, const(out + "_w", kernel), const(out + "_bias", bias)], out, pads=pads)
        return node("Relu", [c], out + "_relu"), kernel.shape

    ints = lambda name, values: const(name, np.array(values, np.int64))
    # input (B, T, F) -> (B, 1, T, F)
    x = node("Unsqueeze", ["x", ints("ax1", [1])], "x4")
    x = bn(x, 0, "bn_in")
    features = []
    # timbral filters: 7 frames x part of the frequency axis, then max over what is left of frequency
    for i in range(2):
        y, shape = conv(x, i, f"t{i}", [3, 0, 3, 0])
        y = bn(y, i + 1, f"t{i}_bn")
        features.append(node("ReduceMax", [y], f"t{i}_pool", axes=[3], keepdims=0))
    # temporal filters: long in time, one band high, 'same' padding as TensorFlow does it
    for j, i in enumerate(range(2, 5)):
        k = get(f"conv2d_{i}/kernel").shape[0]
        before = (k - 1) // 2
        y, _ = conv(x, i, f"s{j}", [before, 0, k - 1 - before, 0])
        y = bn(y, i + 1, f"s{j}_bn")
        features.append(node("ReduceMax", [y], f"s{j}_pool", axes=[3], keepdims=0))
    front = node("Concat", features, "front", axis=1)                       # (B, 561, T)

    def mid(features_2d, i, out):
        # (B, C, T) seen as a (B, 1, T, C) image so the kernel covers 7 frames and every channel
        image = node("Unsqueeze", [node("Transpose", [features_2d], out + "_t", perm=[0, 2, 1]), ints(out + "_ax", [1])], out + "_img")
        y, _ = conv(image, i, out + "_c", [3, 0, 3, 0])                     # (B, 64, T, 1)
        y = bn(y, i + 1, out + "_bn")
        return node("Squeeze", [y, ints(out + "_sq", [3])], out + "_out")    # (B, 64, T)

    m1 = mid(front, 5, "m1")
    m2 = node("Add", [mid(m1, 6, "m2"), m1], "res2")
    m3 = node("Add", [mid(m2, 7, "m3"), m2], "res3")
    everything = node("Concat", [front, m1, m2, m3], "all", axis=1)          # (B, 753, T)
    mx = node("ReduceMax", [everything], "maxpool", axes=[2], keepdims=1)
    mean = node("ReduceMean", [everything], "meanpool", axes=[2], keepdims=1)
    pooled = node("Concat", [mx, mean], "pooled", axis=2)                    # (B, 753, 2), flattened as TensorFlow does
    flat = node("Flatten", [pooled], "flat", axis=1)
    flat = bn(flat, 9, "bn_flat")

    def dense(x, name, out):
        return node("Gemm", [x, const(out + "_w", get(name + "/kernel")), const(out + "_bias", get(name + "/bias"))], out)

    hidden = node("Relu", [dense(flat, "dense", "d0")], "d0_relu")
    hidden = bn(hidden, 10, "bn_dense")
    node("Sigmoid", [dense(hidden, "dense_1", "logits")], "y")
    graph = helper.make_graph(nodes, "musicnn", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [None, 187, 96])],
                              [helper.make_tensor_value_info("y", TensorProto.FLOAT, [None, 50])], inits)
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 9
    return model


def convert(checkpoint_dir, out_path):
    """checkpoint_dir holds model.index and model.data-00000-of-00001."""
    import onnx
    model = build(read_checkpoint(checkpoint_dir))
    onnx.checker.check_model(model)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    onnx.save(model, out_path)
    return out_path
