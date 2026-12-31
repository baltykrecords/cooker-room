"""Build ONNX models from Deezer's Spleeter 4-stem TensorFlow checkpoint, without TensorFlow.

The network layout follows spleeter/model/functions/unet.py (MIT, Deezer SA). Only numpy and onnx are needed.
"""
import struct
from pathlib import Path

import numpy as np

STEMS = ("vocals", "drums", "bass", "other")
STEMS5 = ("vocals", "piano", "drums", "bass", "other")


def _varint(buf, pos):
    value = shift = 0
    while True:
        byte = buf[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, pos
        shift += 7


def _block(buf, offset, size):
    data = buf[offset:offset + size]
    if buf[offset + size] != 0:
        raise ValueError("compressed checkpoint index is not supported")
    restarts = struct.unpack("<I", data[-4:])[0]
    end, pos, key, out = len(data) - 4 * (restarts + 1), 0, b"", []
    while pos < end:
        shared, pos = _varint(data, pos)
        unshared, pos = _varint(data, pos)
        length, pos = _varint(data, pos)
        key = key[:shared] + data[pos:pos + unshared]
        pos += unshared
        out.append((key, data[pos:pos + length]))
        pos += length
    return out


def _fields(buf):
    pos = 0
    while pos < len(buf):
        tag, pos = _varint(buf, pos)
        number, wire = tag >> 3, tag & 7
        if wire == 0:
            value, pos = _varint(buf, pos)
        elif wire == 2:
            length, pos = _varint(buf, pos)
            value, pos = buf[pos:pos + length], pos + length
        elif wire == 5:
            value, pos = buf[pos:pos + 4], pos + 4
        else:
            value, pos = buf[pos:pos + 8], pos + 8
        yield number, value


def read_checkpoint(folder):
    """Return {variable name: float32 array} from a TensorFlow V2 checkpoint."""
    folder = Path(folder)
    index = (folder / "model.index").read_bytes()
    data = (folder / "model.data-00000-of-00001").read_bytes()
    footer, pos = index[-48:], 0
    _, pos = _varint(footer, pos)
    _, pos = _varint(footer, pos)
    offset, pos = _varint(footer, pos)
    size, pos = _varint(footer, pos)
    tensors = {}
    for _, handle in _block(index, offset, size):
        off, p = _varint(handle, 0)
        length, p = _varint(handle, p)
        for key, value in _block(index, off, length):
            if not key:
                continue
            dtype, shape, start, count = 0, [], 0, 0
            for number, field in _fields(value):
                if number == 1:
                    dtype = field
                elif number == 2:
                    for n2, dim in _fields(field):
                        if n2 == 2:
                            shape.append(next((v for n3, v in _fields(dim) if n3 == 1), 0))
                elif number == 4:
                    start = field
                elif number == 5:
                    count = field
            if dtype == 1:
                tensors[key.decode()] = np.frombuffer(data[start:start + count], "<f4").reshape(shape)
    return tensors


def build(tensors, stem_index, logits=False):
    """logits=True is Spleeter's softmax U-Net (5 stems): the stems are normalised against each other afterwards."""
    from onnx import TensorProto, helper, numpy_helper
    nodes, inits = [], []

    def name(prefix, i):
        return prefix if i == 0 else f"{prefix}_{i}"

    def const(key, array):
        inits.append(numpy_helper.from_array(np.ascontiguousarray(array, dtype=np.float32), key))
        return key

    def node(op, inputs, out, **attrs):
        nodes.append(helper.make_node(op, inputs, [out], **attrs))
        return out

    conv_base, deconv_base, bn_base = stem_index * 7, stem_index * 6, stem_index * 12

    def conv(x, i, out):
        k = tensors[name("conv2d", conv_base + i) + "/kernel"].transpose(3, 2, 0, 1)
        b = tensors[name("conv2d", conv_base + i) + "/bias"]
        return node("Conv", [x, const(out + "w", k), const(out + "b", b)], out, strides=[2, 2], pads=[1, 1, 2, 2])

    def bn(x, i, out):
        base = name("batch_normalization", bn_base + i)
        keys = [const(out + s, tensors[f"{base}/{t}"]) for s, t in
                (("g", "gamma"), ("be", "beta"), ("m", "moving_mean"), ("v", "moving_variance"))]
        return node("BatchNormalization", [x, *keys], out, epsilon=1e-3)

    x, skips = "x", []
    for i in range(6):
        c = conv(x, i, f"c{i}")
        skips.append(c)
        if i < 5:
            x = node("Elu", [bn(c, i, f"cb{i}")], f"ce{i}")
    y = skips[5]
    for i in range(6):
        base = name("conv2d_transpose", deconv_base + i)
        k = tensors[base + "/kernel"].transpose(3, 2, 0, 1)
        b = tensors[base + "/bias"]
        up = node("ConvTranspose", [y, const(f"d{i}w", k), const(f"d{i}b", b)], f"d{i}", strides=[2, 2], pads=[1, 1, 2, 2])
        act = node("Elu", [up], f"de{i}")
        y = bn(act, 6 + i, f"db{i}")
        if i < 5:
            y = node("Concat", [skips[4 - i], y], f"m{i}", axis=1)
    k = tensors[name("conv2d", conv_base + 6) + "/kernel"].transpose(3, 2, 0, 1)
    b = tensors[name("conv2d", conv_base + 6) + "/bias"]
    last = node("Conv", [y, const("lw", k), const("lb", b)], "logit", dilations=[2, 2], pads=[3, 3, 3, 3])
    if logits:
        node("Identity", [last], "y")
    else:
        node("Mul", [node("Sigmoid", [last], "mask"), "x"], "y")
    shape = [None, 2, 512, 1024]
    graph = helper.make_graph(nodes, "spleeter", [helper.make_tensor_value_info("x", TensorProto.FLOAT, shape)],
                              [helper.make_tensor_value_info("y", TensorProto.FLOAT, shape)], inits)
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 9
    return model


def convert(checkpoint_dir, out_dir, five=False):
    import onnx
    tensors = read_checkpoint(checkpoint_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, stem in enumerate(STEMS5 if five else STEMS):
        model = build(tensors, i, logits=five)
        onnx.checker.check_model(model)
        onnx.save(model, out_dir / f"{stem}.onnx")
        paths.append(out_dir / f"{stem}.onnx")
    return paths
